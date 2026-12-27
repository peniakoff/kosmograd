"""Detailed textures for the launch pad and the rocket: colour, relief, shine and night glow.

Tiles are computed pixel by pixel. Skins wrap once around a hull and are drawn
in metres, so a mark at height 20.5 on the hull is at 20.5 here as well.
ImageMagick does the drawing and the DDS encoding.

    <name>.dds    colour
    <name>_n.dds  relief (normal map)
    <name>_s.dds  shine, vehicles only
    <name>_e.dds  glow at night, buildings only
"""

from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path
from typing import Callable

RGB = tuple[float, float, float]
Pixel = tuple[RGB, float]  # colour, relief height

# Tile name -> (pixels, metres covered by one tile, relief strength).
TILES: dict[str, tuple[int, float, float]] = {
    "pad_concrete": (512, 8.0, 2.0),
    "burnt": (512, 14.0, 2.5),
    "truss": (256, 2.0, 1.5),
    "truss_red": (256, 2.0, 1.5),
    "grating": (256, 1.6, 3.0),
    "lagging": (128, 1.0, 2.5),
    "lamp": (64, 0.7, 1.0),
    "window": (256, 4.0, 2.0),
}
# Skin name -> (width, height, circumference in metres, length in metres, relief strength).
SKINS: dict[str, tuple[int, int, float, float, float]] = {
    "zarya_core": (1024, 2048, 9.4, 33.0, 3.0),
    "zarya_booster": (512, 1024, 8.4, 20.2, 3.0),
    "tank_skin": (512, 512, 7.8, 6.4, 3.0),
}
GLOWING = ("lamp", "window")
SHINY = ("zarya_core", "zarya_booster")
NAMES = (*TILES, *SKINS)


def noise(seed: int, cells: int, size: int) -> Callable[[int, int], float]:
    """Tileable value noise in 0..1."""
    rng = random.Random(seed)
    grid = [[rng.random() for _ in range(cells)] for _ in range(cells)]
    steps = []
    for p in range(size):
        f = p * cells / size
        i = int(f)
        t = f - i
        steps.append((i % cells, (i + 1) % cells, t * t * (3 - 2 * t)))

    def sample(x: int, y: int) -> float:
        x0, x1, tx = steps[x % size]
        y0, y1, ty = steps[y % size]
        top = grid[y0][x0] + (grid[y0][x1] - grid[y0][x0]) * tx
        low = grid[y1][x0] + (grid[y1][x1] - grid[y1][x0]) * tx
        return top + (low - top) * ty

    return sample


def _mix(a: RGB, b: RGB, t: float) -> RGB:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _scale(a: RGB, f: float) -> RGB:
    return (a[0] * f, a[1] * f, a[2] * f)


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _tile(name: str) -> Callable[[int, int], Pixel]:
    size = TILES[name][0]
    seed = sum(map(ord, name)) * 7
    broad, medium, fine = noise(seed, 4, size), noise(seed + 1, 13, size), noise(seed + 2, size // 4, size)
    streak = noise(seed + 3, 48, size)

    def paint(x: int, y: int) -> Pixel:
        b, m, f = broad(x, y), medium(x, y), fine(x, y)
        g = 0.45 * b + 0.35 * m + 0.2 * f
        if name in ("pad_concrete", "burnt"):
            half = size // 2
            gap = min(x % half, half - x % half, y % half, half - y % half)
            slab = random.Random((x // half) * 5 + (y // half) * 11 + 3).random()
            relief = 0.55 + 0.25 * f + 0.2 * m - (0.6 if gap < 2 else 0.0)
            colour = _scale((170, 166, 154), (0.84 + 0.1 * slab + 0.24 * (g - 0.5)) * (0.62 if gap < 2 else 1))
            if name == "burnt":
                soot = _clamp(0.5 + 1.3 * (b - 0.4) + 0.5 * (m - 0.5))
                return _mix(_scale(colour, 0.62), (38, 35, 33), 0.35 + 0.6 * soot), relief
            stain = _clamp((m * 0.6 + b * 0.4 - 0.62) * 5)
            return _mix(colour, (92, 88, 80), 0.55 * stain), relief
        if name in ("truss", "truss_red"):
            paint_colour = (112, 124, 118) if name == "truss" else (158, 50, 38)
            rust = _clamp((0.5 * m + 0.3 * f + 0.2 * b - 0.64) * 7)
            colour = _scale(paint_colour, 0.86 + 0.28 * g)
            rivet = x % 32 in (7, 8, 9) and y % 32 in (15, 16, 17)
            edge = 0.8 if rivet else 1.0
            return _mix(_scale(colour, edge), (104, 62, 38), 0.6 * rust), 0.5 + 0.1 * f - 0.25 * rust + (0.3 if rivet else 0)
        if name == "grating":
            cx, cy = x % 32, y % 16
            row = (y // 16) % 2
            cx = (cx + 16 * row) % 32
            bar = abs(cx - 16) / 13 + abs(cy - 8) / 5 < 1
            return _scale((104, 106, 106) if bar else (66, 68, 69), 0.8 + 0.4 * g), 0.8 if bar else 0.3
        if name == "lagging":
            ring = y % 32
            band = ring < 4
            return _scale((186, 178, 150) if band else (176, 180, 182), 0.8 + 0.4 * g), 0.3 if band else 0.6 + 0.2 * f
        if name == "lamp":
            frame = min(x, y, size - 1 - x, size - 1 - y) < 5
            cell = x % 16 < 2 or y % 16 < 2
            return ((52, 54, 56), 0.8) if frame else ((196, 196, 180) if cell else (240, 238, 220), 0.4)
        if name == "window":
            px, py = x % 64, y % 128
            if px < 5 or py < 6:
                return _scale((150, 152, 146), 0.85 + 0.3 * g), 0.8
            pane = random.Random((x // 64) * 31 + (y // 128) * 7 + 5).random()
            return _scale((60, 82, 94), (0.75 + 0.5 * pane) * (1.2 - 0.4 * py / 128)), 0.3
        raise KeyError(name)

    return paint


def _glow(name: str, x: int, y: int) -> RGB:
    """What a tile gives off at night."""
    size = TILES[name][0]
    if name == "lamp":
        return (0, 0, 0) if min(x, y, size - 1 - x, size - 1 - y) < 5 else (255, 244, 208)
    lit = random.Random((x // 64) * 13 + (y // 128) * 5 + 2).random() < 0.6
    if x % 64 < 5 or y % 128 < 6 or not lit:
        return (0, 0, 0)
    return (232, 196, 120)


# --------------------------------------------------------------------------
# Skins, drawn as ImageMagick vector graphics in metres from the bottom left.

# Stencil letters as strokes in a unit box, y down.
LETTERS = {
    "З": [[(0, 0.15), (0.2, 0), (0.8, 0), (1, 0.15), (1, 0.36), (0.8, 0.49), (0.35, 0.49)],
          [(0.8, 0.49), (1, 0.62), (1, 0.85), (0.8, 1), (0.2, 1), (0, 0.85)]],
    "А": [[(0, 1), (0, 0.25), (0.25, 0), (0.75, 0), (1, 0.25), (1, 1)], [(0, 0.6), (1, 0.6)]],
    "Р": [[(0, 1), (0, 0), (0.78, 0), (1, 0.16), (1, 0.42), (0.78, 0.57), (0, 0.57)]],
    "Я": [[(1, 1), (1, 0), (0.22, 0), (0, 0.16), (0, 0.4), (0.22, 0.55), (1, 0.55)], [(0.5, 0.55), (0, 1)]],
    "С": [[(1, 0.2), (0.8, 0), (0.2, 0), (0, 0.2), (0, 0.8), (0.2, 1), (0.8, 1), (1, 0.8)]],
}


class Sheet:
    """Drawing commands for one skin: colour, relief and shine side by side."""

    def __init__(self, name: str) -> None:
        self.width, self.height, self.around, self.length, _ = SKINS[name]
        self.colour: list[str] = []
        self.relief: list[str] = []
        self.shine: list[str] = []

    def at(self, a: float, h: float) -> str:
        return f"{a / self.around * self.width:.2f},{(1 - h / self.length) * self.height:.2f}"

    def _box(self, a0: float, a1: float, h0: float, h1: float) -> str:
        return f"rectangle {self.at(a0, h1)} {self.at(a1, h0)}"

    def band(self, h0: float, h1: float, rgb: tuple[int, int, int], shine: int | None = None) -> None:
        self.patch(0, self.around, h0, h1, rgb)
        if shine is not None:
            self.shine += [f"fill gray({shine})", self._box(0, self.around, h0, h1)]

    def patch(self, a0: float, a1: float, h0: float, h1: float, rgb: tuple[int, int, int]) -> None:
        self.colour += ["fill rgb(%d,%d,%d)" % rgb, self._box(a0, a1, h0, h1)]

    def plate(self, a0: float, a1: float, h0: float, h1: float, rgb: tuple[int, int, int], level: int) -> None:
        """Hatch or strip that stands out from (level > 128) or sits in the hull."""
        self.patch(a0, a1, h0, h1, rgb)
        self.relief += [f"fill gray({level})", self._box(a0, a1, h0, h1)]

    def seam(self, h: float, wide: float = 0.035) -> None:
        self.colour += ["fill rgba(40,38,34,0.42)", self._box(0, self.around, h - wide / 2, h + wide / 2)]
        self.relief += ["fill gray(40)", self._box(0, self.around, h - wide / 2, h + wide / 2)]

    def seams_along(self, h0: float, h1: float, count: int, wide: float = 0.025) -> None:
        for i in range(count):
            a = (i + 0.5) * self.around / count
            self.colour += ["fill rgba(40,38,34,0.3)", self._box(a - wide / 2, a + wide / 2, h0, h1)]
            self.relief += ["fill gray(60)", self._box(a - wide / 2, a + wide / 2, h0, h1)]

    def ribs(self, h0: float, h1: float, count: int) -> None:
        step = self.around / count
        for i in range(count):
            a = i * step
            self.colour += ["fill rgba(30,30,28,0.28)", self._box(a, a + step * 0.4, h0, h1)]
            self.relief += ["fill gray(215)", self._box(a + step * 0.45, a + step * 0.95, h0, h1)]

    def rivets(self, h: float, count: int) -> None:
        for i in range(count):
            a = (i + 0.5) * self.around / count
            self.colour += ["fill rgba(50,48,44,0.45)", self._box(a - 0.02, a + 0.02, h - 0.02, h + 0.02)]
            self.relief += ["fill gray(230)", self._box(a - 0.02, a + 0.02, h - 0.02, h + 0.02)]

    def text(self, word: str, a: float, h: float, wide: float, high: float, *, down: float = 0.0,
             rgb: str = "rgb(166,30,24)") -> None:
        """Letters centred on ``a``; ``down`` is the step between stacked letters."""
        step = 0.0 if down else wide * 1.4
        left = a - (step * (len(word) - 1) + wide) / 2
        pixels = 0.17 * min(wide / self.around * self.width, high / self.length * self.height)
        self.colour += ["push graphic-context", "fill none", f"stroke {rgb}", f"stroke-width {pixels:.2f}",
                        "stroke-linejoin miter"]
        for i, letter in enumerate(word):
            x0, y0 = left + i * step, h - i * down
            for stroke in LETTERS[letter]:
                self.colour.append("polyline " + " ".join(self.at(x0 + x * wide, y0 - y * high) for x, y in stroke))
        self.colour.append("pop graphic-context")

    def star(self, a: float, h: float, radius: float) -> None:
        points = []
        for i in range(10):
            r = radius if i % 2 == 0 else radius * 0.4
            angle = math.pi / 2 + i * math.pi / 5
            points.append(self.at(a + r * math.cos(angle), h + r * math.sin(angle)))
        self.colour += ["fill rgb(172,30,24)", "polygon " + " ".join(points)]

    def soot(self, top: float, steps: int = 24) -> None:
        """Darkens the hull toward the nozzles."""
        for i in range(steps):
            self.colour += ["fill rgba(26,24,22,0.045)", self._box(0, self.around, 0, top * (1 - i / steps))]


CREAM, WHITE, GREY = (206, 203, 192), (222, 221, 214), (150, 154, 150)
OLIVE, DARK, RED = (112, 120, 106), (66, 66, 66), (170, 32, 26)


def _draw_core(s: Sheet) -> None:
    side = s.around / 4
    s.band(0.0, 33.0, CREAM, 60)
    s.band(0.0, 1.6, DARK, 30)
    s.band(1.6, 4.0, OLIVE, 35)
    s.ribs(1.7, 3.9, 48)
    for low, high in ((10.2, 11.6), (18.9, 20.4)):
        s.band(low, high, GREY, 45)
        s.ribs(low + 0.08, high - 0.08, 64)
    s.band(20.4, 21.8, DARK, 20)
    s.band(21.8, 22.5, RED, 70)
    s.band(24.0, 25.0, GREY, 45)
    s.band(25.0, 28.6, WHITE, 70)
    s.band(28.6, 33.0, WHITE, 75)
    s.band(28.55, 28.85, RED, 70)
    s.band(31.9, 33.0, RED, 75)
    for h in (1.6, 4.0, 5.5, 7.0, 8.6, 10.2, 11.6, 13.4, 15.2, 17.0, 18.9, 20.4, 21.8, 22.5, 24.0, 25.0, 28.55,
              28.85, 30.4, 31.9):
        s.seam(h)
    for h in (4.15, 10.05, 11.75, 18.75, 22.65, 23.85, 25.15, 28.4):
        s.rivets(h, 72)
    s.seams_along(4.0, 10.2, 8)
    s.seams_along(11.6, 18.9, 8)
    s.seams_along(22.5, 24.0, 12)
    s.seams_along(28.85, 31.9, 2, 0.05)  # the fairing splits in two
    for k in range(4):
        middle = (k + 0.5) * side
        s.plate(middle - 1.0, middle - 0.55, 22.75, 23.55, GREY, 80)
        s.plate(middle + 0.7, middle + 1.0, 8.9, 9.5, GREY, 90)
        if k % 2 == 0:
            s.text("ЗАРЯ", middle, 18.4, 0.95, 1.2, down=1.62)
            s.text("СССР", middle, 27.5, 0.4, 1.1)
        else:
            s.star(middle, 26.8, 0.95)
            s.star(middle, 15.2, 0.75)
    s.soot(5.5)


def _draw_booster(s: Sheet) -> None:
    s.band(0.0, 20.2, CREAM, 60)
    s.band(0.0, 1.6, DARK, 30)
    s.band(1.6, 4.0, OLIVE, 35)
    s.ribs(1.7, 3.9, 40)
    s.band(8.4, 9.6, GREY, 45)
    s.ribs(8.48, 9.52, 48)
    s.band(16.2, 16.6, RED, 70)
    s.band(18.6, 20.2, RED, 75)
    for h in (1.6, 4.0, 5.5, 7.0, 8.4, 9.6, 11.2, 12.8, 14.5, 16.2, 16.6, 18.6):
        s.seam(h, 0.045)
    for h in (4.15, 8.25, 9.75):
        s.rivets(h, 56)
    s.seams_along(4.0, 8.4, 6, 0.035)
    s.seams_along(9.6, 16.2, 6, 0.035)
    for k in range(3):
        a = (k + 0.5) * s.around / 3
        s.plate(a - 0.25, a + 0.25, 5.8, 6.6, GREY, 90)
    s.soot(5.0)


def _draw_tank(s: Sheet) -> None:
    s.band(0.0, 6.4, WHITE)
    s.band(0.9, 1.35, (44, 92, 140))
    s.band(5.05, 5.5, (44, 92, 140))
    for h in (0.6, 2.2, 3.2, 4.2, 5.8):
        s.seam(h, 0.05)
    for h in (0.75, 5.65):
        s.rivets(h, 48)
    s.seams_along(0.6, 5.8, 3, 0.04)


DRAW = {"zarya_core": _draw_core, "zarya_booster": _draw_booster, "tank_skin": _draw_tank}


# --------------------------------------------------------------------------
# Files


def _ppm(path: Path, width: int, height: int, data: bytes | bytearray) -> Path:
    path.write_bytes(b"P6 %d %d 255\n" % (width, height) + bytes(data))
    return path


def _normals(height: bytes | list[float], width: int, tall: int, strength: float) -> bytearray:
    """Relief to normal map. Red points along +U, green up the surface."""
    out = bytearray(width * tall * 3)
    at = 0
    for y in range(tall):
        row, up, down = y * width, ((y - 1) % tall) * width, ((y + 1) % tall) * width
        for x in range(width):
            dx = (height[row + (x + 1) % width] - height[row + x - 1 if x else row + width - 1]) * strength
            dy = (height[down + x] - height[up + x]) * strength
            scale = 127 / math.sqrt(dx * dx + dy * dy + 1)
            out[at] = int(128 - dx * scale)
            out[at + 1] = int(128 + dy * scale)
            out[at + 2] = int(128 + scale)
            at += 3
    return out


def _dds(magick: str, source: list[str], target: Path, size: int) -> None:
    subprocess.run([magick, *source, "-depth", "8", "-alpha", "off", "-define", "dds:compression=dxt1",
                    "-define", f"dds:mipmaps={int(math.log2(size))}", str(target)], check=True)


def write(name: str, folder: Path, magick: str) -> None:
    """Create every map of one texture, and <name>.png for previews."""
    if name in TILES:
        size, _, strength = TILES[name]
        paint = _tile(name)
        colour, relief = bytearray(), []
        for y in range(size):
            for x in range(size):
                rgb, level = paint(x, y)
                colour += bytes(max(0, min(255, round(c))) for c in rgb)
                relief.append(level)
        source = _ppm(folder / f"{name}.ppm", size, size, colour)
        _dds(magick, [str(source)], folder / f"{name}.dds", size)
        bump = _ppm(folder / f"{name}_n.ppm", size, size, _normals(relief, size, size, strength))
        _dds(magick, [str(bump)], folder / f"{name}_n.dds", size)
        if name in GLOWING:
            data = bytearray()
            for y in range(size):
                for x in range(size):
                    data += bytes(_glow(name, x, y))
            _dds(magick, [str(_ppm(folder / f"{name}_e.ppm", size, size, data))], folder / f"{name}_e.dds", size)
        subprocess.run([magick, str(source), str(folder / f"{name}.png")], check=True)
        return

    width, tall, _, _, strength = SKINS[name]
    sheet = Sheet(name)
    DRAW[name](sheet)
    dirt = noise(len(name), 5, 256), noise(len(name) + 1, 24, 256), noise(len(name) + 2, 90, 256)
    grime = bytearray()
    for y in range(256):
        for x in range(256):
            value = 0.35 * dirt[0](x, y) + 0.25 * dirt[1](x, y) + 0.4 * dirt[2](x, 0)
            level = round(255 * (0.8 + 0.2 * _clamp(1.4 - 1.1 * value)))
            grime += bytes((level, level, level))
    dirt_file = _ppm(folder / f"{name}_grime.ppm", 256, 256, grime)

    def canvas(kind: str, base: str, commands: list[str]) -> list[str]:
        script = folder / f"{name}_{kind}.mvg"
        script.write_text("stroke none\n" + "\n".join(commands) + "\n", encoding="utf-8")
        return ["-size", f"{width}x{tall}", f"xc:{base}", "-draw", f"@{script.as_posix()}"]

    picture = folder / f"{name}.png"
    subprocess.run([magick, *canvas("c", "white", sheet.colour), "(", str(dirt_file), "-resize",
                    f"{width}x{tall}!", ")", "-compose", "multiply", "-composite", "-depth", "8",
                    f"PNG24:{picture}"], check=True)
    _dds(magick, [str(picture)], folder / f"{name}.dds", max(width, tall))
    half = (width // 2, tall // 2)
    raw = subprocess.run([magick, *canvas("h", "gray(128)", sheet.relief), "-resize", f"{half[0]}x{half[1]}!",
                          "-colorspace", "gray", "-depth", "8", "gray:-"], check=True, capture_output=True).stdout
    bump = _ppm(folder / f"{name}_n.ppm", *half, _normals([v / 255 for v in raw], *half, strength))
    _dds(magick, [str(bump)], folder / f"{name}_n.dds", max(half))
    if name in SHINY:
        small = (width // 4, tall // 4)
        _dds(magick, [*canvas("s", "gray(40)", sheet.shine), "-resize", f"{small[0]}x{small[1]}!"],
             folder / f"{name}_s.dds", max(small))
