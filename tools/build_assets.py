#!/usr/bin/env python3
"""Build every Kosmograd release mesh, material and texture.

The geometry is procedural and this file is its source. ``model.nmf``,
``main.nmf``, ``material.mtl`` and the DDS files under ``workshop/`` are its
output. ImageMagick (``magick``) encodes the textures.

    python tools/build_assets.py                 # write into workshop/
    python tools/build_assets.py --preview DIR   # also OBJ + PNG for Blender
"""

from __future__ import annotations

import argparse
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.meshkit import Model, Vec  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKSHOP = ROOT / "workshop"

# Material -> metres covered by one tile.
TILES = {
    "concrete": 6.0,
    "asphalt": 8.0,
    "scorch": 12.0,
    "granite": 4.0,
    "brick": 4.0,
    "cladding": 6.0,
    "roof": 8.0,
    "glass": 4.0,
    "gate": 6.0,
    "steel": 4.0,
    "steel_red": 4.0,
    "hazard": 2.0,
    "dark": 4.0,
    "hull": 4.0,
    "red": 4.0,
    "nozzle": 2.0,
}
RAIL_TOP = 0.2

# --------------------------------------------------------------------------
# Zarya-K1. Same outline as the source model in blender/assets/vehicles/.
# (height above the nozzle plane, radius)
CORE = [(1.0, 0.0), (1.0, 1.0), (1.6, 1.25), (4.0, 1.3), (19.0, 1.5), (20.5, 1.5), (21.7, 1.5),
        (22.0, 1.5), (23.8, 1.45), (24.0, 1.1), (24.8, 1.1), (25.0, 1.3), (28.5, 1.3),
        (28.6, 1.35), (31.5, 0.9), (32.6, 0.45), (33.0, 0.0)]
BOOSTER = [(1.0, 0.0), (1.0, 1.2), (1.6, 1.3), (4.0, 1.35), (9.0, 1.25), (19.5, 0.35), (20.2, 0.0)]
ROCKET_LENGTH = 33.0
AXIS_HEIGHT = 5.0  # rocket axis above the rail while lying down
BODY_AXIS = 3.6  # the loose body rests on its fins
DECK = 1.3  # deck of the road carrier

Place = Callable[[float, float, float], Vec]


def standing(x: float, y: float, z: float) -> Place:
    return lambda a, b, h: (x + a, y + h, z + b)


def lying(y: float, z: float) -> Place:
    return lambda a, b, h: (a, y - b, z + h)


def along_x(x: float, y: float, z: float) -> Place:
    """Axis along +X. Swapping two axes alone would mirror the solid, hence the minus."""
    return lambda a, b, h: (x + h, y + a, z - b)


def rocket(m: Model, place: Place, *, core: int, booster: int, nozzle: int) -> None:
    def core_paint(h: float) -> str:
        return "red" if 20.5 <= h <= 21.7 else "hull"

    def offset(h: float) -> float:
        return 2.65 if h <= 4.0 else 2.65 - 1.05 * (h - 4.0) / 16.2

    def cluster(a: float, b: float, spread: float) -> None:
        for sa, sb in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            ca, cb = a + sa * spread, b + sb * spread
            m.lathe([(0.35, 0.0), (0.0, 0.32), (0.6, 0.24), (1.05, 0.2)], nozzle,
                    lambda p, q, h, ca=ca, cb=cb: place(ca + p, cb + q, h), "nozzle")

    m.lathe(CORE, core, place, core_paint)
    cluster(0.0, 0.0, 0.42)
    # Boosters sit on the diagonals, which keeps the lying rocket 7.2 m wide.
    for k in range(4):
        ua, ub = math.cos(math.pi / 4 + k * math.pi / 2), math.sin(math.pi / 4 + k * math.pi / 2)
        m.lathe(BOOSTER, booster,
                lambda p, q, h, ua=ua, ub=ub: place(ua * offset(h) + p, ub * offset(h) + q, h),
                lambda h: "red" if h > 19.5 else "hull")
        cluster(ua * 2.65, ub * 2.65, 0.4)
        outline = [(3.85, 1.0), (5.05, 1.0), (4.85, 2.2), (3.85, 3.6)]
        sides = [[place(ua * d - ub * t, ub * d + ua * t, h) for d, h in outline] for t in (-0.07, 0.07)]
        for i in range(4):
            j = (i + 1) % 4
            m.poly("hull", [sides[0][i], sides[0][j], sides[1][j], sides[1][i]], two_sided=True)
        for side in sides:
            m.poly("hull", side, two_sided=True)


def cradle(m: Model) -> None:
    """Flat rail bed under the lying rocket."""
    m.use("Cradle")
    m.box("steel", (-1.4, 1.4), (1.0, 1.35), (-15.5, 15.5))
    for z in (-15.5, 15.5):
        m.box("hazard", (-1.45, 1.45), (0.95, 1.4), (z - 0.1, z + 0.1))
    for z, half in ((-13.0, 2.3), (-6.0, 2.2), (2.0, 1.6), (9.0, 1.1)):
        # Each saddle ends just inside the hull above it.
        top = {-13.0: 2.0, -6.0: 2.2, 2.0: 3.2, 9.0: 3.75}[z]
        m.box("steel_red", (-half, half), (1.35, top), (z - 0.25, z + 0.25))
    for centre in (-12.0, 12.0):
        m.box("dark", (-1.1, 1.1), (0.55, 1.0), (centre - 1.9, centre + 1.9))
        for axle in (-1.15, 1.15):
            for x in (-0.78, 0.78):
                m.lathe([(0.0, 0.0), (0.0, 0.45), (0.14, 0.45), (0.14, 0.0)], 10,
                        along_x(x - 0.07, 0.65, centre + axle), "dark")


def wheel(m: Model, x: float, y: float, z: float, radius: float, width: float) -> None:
    """Closed wheel with its axle along X, centred on the given point."""
    m.lathe([(0.0, 0.0), (0.0, radius), (width, radius), (width, 0.0)], 12,
            along_x(x - width / 2, y, z), "dark")


def body_carrier() -> Model:
    """Low heavy truck for the rocket body. The front is +Z, the body lies above the cab.

    The smallest base game depot takes vehicles up to about 17 m, so the body
    hangs over both ends. script.ini draws it 2 m forward of the truck.
    """
    m = Model(TILES)
    m.use("Chassis")
    m.box("steel", (-1.5, 1.5), (0.95, DECK), (-8.4, 4.6))
    for x in (-1.0, 1.0):
        m.box("dark", (x - 0.2, x + 0.2), (0.6, 0.95), (-8.4, 8.0))
    m.box("hazard", (-1.55, 1.55), (0.85, 1.35), (-8.5, -8.4))
    # Saddles end just inside the hull above them.
    for z, half, top in ((-7.6, 2.1, 1.95), (-2.0, 1.8, 2.35), (2.2, 0.9, 3.45)):
        m.box("steel_red", (-half, half), (DECK, top), (z - 0.25, z + 0.25))
    m.use("Cab")
    m.box("steel_red", (-1.45, 1.45), (0.7, 1.9), (5.0, 8.2))
    m.box("glass", (-1.35, 1.35), (1.9, 2.75), (5.8, 8.1))
    m.box("steel_red", (-1.4, 1.4), (2.75, 2.9), (5.7, 8.15))
    m.box("dark", (-1.4, 1.4), (1.9, 2.6), (5.0, 5.6))
    m.box("hazard", (-1.45, 1.45), (0.55, 0.95), (8.2, 8.35))
    m.use("Wheels")
    for z in (-7.6, -6.3, -5.0, -3.7, 0.6, 1.9, 3.9, 7.0):
        for x in (-1.25, 1.25):
            wheel(m, x, 0.5, z, 0.5, 0.45)
    return m


def rocket_vehicle(*, on_wagon: bool) -> Model:
    m = Model(TILES)
    m.use("Rocket")
    axis = AXIS_HEIGHT if on_wagon else BODY_AXIS
    rocket(m, lying(axis, -ROCKET_LENGTH / 2), core=28, booster=18, nozzle=10)
    if on_wagon:
        cradle(m)
    return m


# --------------------------------------------------------------------------
# Building parts


def slab(m: Model, x: tuple[float, float], z: tuple[float, float], material: str = "concrete") -> None:
    m.box(material, x, (-0.6, 0.06), z, skip=("y-",))


def rails(m: Model, x: float, z0: float, z1: float) -> None:
    m.box("asphalt", (x - 1.5, x + 1.5), (0.0, 0.1), (z0, z1), skip=("y-", "z-", "z+"))
    for side in (-0.76, 0.76):
        m.box("dark", (x + side - 0.05, x + side + 0.05), (0.1, RAIL_TOP), (z0, z1), skip=("y-",))


def gable_wall(m: Model, material: str, z: float, inward: int, width: float, top: float, gate: tuple[float, float]) -> None:
    """End wall with a rail opening, visible from both sides."""
    half, height = gate
    t = 0.4 * inward
    z_pair = (min(z, z + t), max(z, z + t))
    m.box(material, (-width, -half), (0.0, top), z_pair)
    m.box(material, (half, width), (0.0, top), z_pair)
    m.box(material, (-half, half), (height, top), z_pair)
    front = (z - 0.12, z) if inward > 0 else (z, z + 0.12)
    m.box("hazard", (-half - 0.35, -half), (0.0, height + 0.35), front)
    m.box("hazard", (half, half + 0.35), (0.0, height + 0.35), front)
    m.box("hazard", (-half, half), (height, height + 0.35), front)
    # Open sliding leaves.
    leaf = (z - 0.45, z - 0.15) if inward > 0 else (z + 0.15, z + 0.45)
    reach = min(width, half + 5.0)
    m.box("gate", (half + 0.4, reach), (0.1, height), leaf)
    m.box("gate", (-reach, -half - 0.4), (0.1, height), leaf)


def star(m: Model, centre: Vec, radius: float, side: int, material: str = "red") -> None:
    """Relief star facing +Z (side 1) or -Z (side -1)."""
    x, y, z = centre
    points = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * 0.42
        angle = math.pi / 2 + i * math.pi / 5
        points.append((x + side * r * math.cos(angle), y + r * math.sin(angle), z))
    tip = (x, y, z + side * radius * 0.22)
    for i in range(10):
        m.poly(material, [tip, points[i], points[(i + 1) % 10]])


def doorway(m: Model, x: float, z: float, width: float = 1.6) -> None:
    """Personnel or truck door on a wall facing +X."""
    height = 2.4 if width < 3 else 4.2
    m.box("gate", (x, x + 0.12), (0.06, height), (z - width / 2, z + width / 2), skip=("x-", "y-"))
    m.box("steel", (x, x + 1.4), (height + 0.2, height + 0.4), (z - width / 2 - 0.5, z + width / 2 + 0.5), skip=("x-",))


def rocket_factory() -> Model:
    m = Model(TILES)
    m.use("Base")
    slab(m, (-17, 17), (-23, 23))
    rails(m, 0.0, -23, 23)
    m.use("Main")
    w, eave, ridge = 16.4, 10.2, 13.6
    for side in (-1, 1):
        outer = (side * w, side * (w - 0.4))
        x = (min(outer), max(outer))
        m.box("brick", x, (0.06, 3.0), (-22.0, 22.0))
        m.box("glass", x, (3.0, 7.0), (-22.0, 22.0))
        m.box("brick", x, (7.0, eave), (-22.0, 22.0))
        for i in range(8):
            z = -22.0 + i * 44.0 / 7
            px = (side * (w + 0.35), side * w)
            m.box("concrete", (min(px), max(px)), (0.06, eave), (max(-22.0, z - 0.4), min(22.0, z + 0.4)))
    gable_wall(m, "brick", -22.4, 1, w, eave, (6.0, 9.5))
    gable_wall(m, "brick", 22.4, -1, w, eave, (6.0, 9.5))
    m.use("Roof")
    # Saw-tooth roof with north lights.
    teeth = 5
    depth = 44.8 / teeth
    for i in range(teeth):
        z0 = -22.4 + i * depth
        z1 = z0 + depth
        m.poly("glass", [(w, eave, z0), (-w, eave, z0), (-w, ridge, z0), (w, ridge, z0)], two_sided=True)
        m.poly("roof", [(-w, eave, z1), (w, eave, z1), (w, ridge, z0), (-w, ridge, z0)], two_sided=True)
        m.poly("brick", [(w, eave, z1), (w, eave, z0), (w, ridge, z0)], two_sided=True)
        m.poly("brick", [(-w, eave, z0), (-w, eave, z1), (-w, ridge, z0)], two_sided=True)
    m.use("Details")
    # Boiler house stack inside the footprint, next to the wall.
    m.lathe([(0.06, 1.1), (9.0, 1.0), (22.0, 0.75), (22.0, 0.55)], 14, standing(-13.6, 0.0, 19.4), "brick")
    m.lathe([(20.6, 0.84), (21.6, 0.8)], 14, standing(-13.6, 0.0, 19.4), "red")
    for z in (-13.0, -4.0, 5.0):
        m.lathe([(11.5, 0.6), (14.6, 0.6), (14.6, 1.0), (15.2, 0.0)], 10, standing(10.5, 0.0, z), "steel")
    doorway(m, w, 0.0, 4.0)
    doorway(m, w, 6.0)
    star(m, (0.0, 11.4, 22.55), 1.1, 1)
    star(m, (0.0, 11.7, -22.55), 1.1, -1)
    return m


def assembly_center() -> Model:
    m = Model(TILES)
    m.use("Base")
    slab(m, (-17, 17), (-23, 23))
    # The track runs past both gates: locomotive plus 33 m rocket must fit between
    # the rail connections, and a 17 m locomotive did not fit the bare 46 m hall.
    slab(m, (-2.6, 2.6), (-30, -23))
    slab(m, (-2.6, 2.6), (23, 30))
    rails(m, 0.0, -30, 30)
    m.use("Main")
    w, eave, ridge = 12.4, 16.2, 18.0
    for side in (-1, 1):
        outer = (side * w, side * (w - 0.4))
        x = (min(outer), max(outer))
        m.box("concrete", x, (0.06, 2.4), (-22.0, 22.0))
        m.box("cladding", x, (2.4, 9.0), (-22.0, 22.0))
        m.box("glass", x, (9.0, 13.0), (-22.0, 22.0))
        m.box("cladding", x, (13.0, eave), (-22.0, 22.0))
        for i in range(8):
            z = -22.0 + i * 44.0 / 7
            px = (side * (w + 0.4), side * w)
            m.box("steel", (min(px), max(px)), (0.06, eave), (max(-22.0, z - 0.3), min(22.0, z + 0.3)))
    gable_wall(m, "cladding", -22.4, 1, w, eave, (6.0, 12.0))
    gable_wall(m, "cladding", 22.4, -1, w, eave, (6.0, 12.0))
    m.use("Annex")
    for side in (-1, 1):
        x = (min(side * 12.8, side * 16.6), max(side * 12.8, side * 16.6))
        wall = "x+" if side > 0 else "x-"
        m.box("concrete", x, (0.06, 1.0), (-20.0, 20.0), skip=("y-",))
        m.box("glass", x, (1.0, 3.0), (-20.0, 20.0), skip=("y-", "y+"), sides={"z-": "concrete", "z+": "concrete"})
        m.box("concrete", x, (3.0, 5.4), (-20.0, 20.0), skip=("y-",), sides={"y+": "roof"})
        assert wall in ("x-", "x+")
    m.use("Roof")
    for side in (-1, 1):
        edge = side * (w + 0.5)
        quad = [(0.0, ridge, 22.6), (edge, eave, 22.6), (edge, eave, -22.6), (0.0, ridge, -22.6)]
        m.poly("roof", quad if side > 0 else quad[::-1], two_sided=True)
    for z, side in ((22.4, 1), (-22.4, -1)):
        tri = [(-w, eave, z), (w, eave, z), (0.0, ridge, z)]
        m.poly("cladding", tri if side > 0 else tri[::-1], two_sided=True)
    # Lantern along the ridge.
    m.box("glass", (-2.2, 2.2), (17.2, 19.2), (-17.0, 17.0), skip=("y-", "y+"))
    m.box("roof", (-2.6, 2.6), (19.2, 19.5), (-17.4, 17.4))
    m.use("Crane")
    for x in (-11.6, 11.6):
        m.box("steel", (x - 0.25, x + 0.25), (13.2, 13.9), (-21.8, 21.8))
    for z in (-7.0, 8.0):
        m.box("hazard", (-11.4, 11.4), (13.9, 15.0), (z - 0.5, z + 0.5))
        m.box("steel_red", (-1.0, 1.0), (13.0, 13.9), (z - 0.9, z + 0.9))
    m.use("Details")
    doorway(m, 16.6, 0.0, 4.0)
    doorway(m, 16.6, 6.0)
    star(m, (0.0, 14.6, 22.55), 1.5, 1)
    star(m, (0.0, 14.6, -22.55), 1.5, -1)
    for z in (-16.0, 16.0):
        m.lathe([(5.4, 0.7), (6.6, 0.7), (6.6, 0.0)], 10, standing(14.7, 0.0, z), "steel")
    return m


PAD_X = 0.0  # the game raises the rocket at the building origin; the track runs at x = -11.5


def launch_pad() -> Model:
    m = Model(TILES)
    m.use("Base")
    slab(m, (-17, 17), (-17, 17))
    rails(m, -11.5, -17, 17)
    m.box("scorch", (PAD_X - 7.0, PAD_X + 7.0), (0.06, 0.12), (-7.0, 16.6), skip=("y-",))
    for z in (-15.8, 16.2):
        m.box("hazard", (-7.4, 12.5), (0.06, 0.1), (z - 0.25, z + 0.25), skip=("y-",))
    m.box("hazard", (-7.4, -6.9), (0.06, 0.1), (-15.5, 15.9), skip=("y-",))
    m.use("Stand")
    # Two blast walls lead the exhaust away along +Z.
    for side in (-1, 1):
        x = sorted((PAD_X + side * 6.6, PAD_X + side * 7.4))
        m.box("concrete", (x[0], x[1]), (0.06, 1.5), (-2.0, 16.6), skip=("y-",))
    # Ring under the nozzles.
    place = standing(PAD_X, 0.0, 0.0)
    m.lathe([(0.12, 6.2), (1.1, 5.6), (1.1, 4.6), (0.12, 4.3)], 24, place, "scorch")
    # Four support arms. The game turns the rocket on its own, so they stay clear
    # of the boosters and fins at every angle.
    for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        foot = (PAD_X + dx * 6.0, 0.9, dz * 6.0)
        knee = (PAD_X + dx * 5.4, 6.5, dz * 5.4)
        grip = (PAD_X + dx * 4.0, 10.6, dz * 4.0)
        m.beam("steel", foot, knee, 0.7)
        m.beam("steel", knee, grip, 0.5)
        m.beam("steel_red", (PAD_X + dx * 6.0, 5.0, dz * 6.0), (PAD_X + dx * 4.8, 7.8, dz * 4.8), 1.1)
        m.beam("steel", foot, (PAD_X + dx * 4.6, 9.0, dz * 4.6), 0.3)
    m.use("Masts")
    for x, z in ((15.4, -15.4), (15.4, 15.4), (-6.0, -15.4), (-6.0, 15.4)):
        m.box("concrete", (x - 1.3, x + 1.3), (0.06, 0.8), (z - 1.3, z + 1.3), skip=("y-",))
        m.lattice("steel", (x, z), 0.8, 32.0, 0.95, 0.35, 9, 0.22)
        m.beam("steel_red", (x, 32.0, z), (x, 40.0, z), 0.16)
    m.use("Gantry")
    gx = 11.6
    m.box("concrete", (gx - 2.6, gx + 2.6), (0.06, 0.8), (-2.6, 2.6), skip=("y-",))
    m.lattice("steel_red", (gx, 0.0), 0.8, 32.0, 2.0, 2.0, 8, 0.32)
    for level in range(1, 9):
        y = 0.8 + level * 3.9
        m.box("steel", (gx - 2.2, gx + 2.2), (y - 0.12, y + 0.05), (-2.2, 2.2))
    for y in (12.5, 20.3, 28.1):
        # Access arms, folded back so the rocket has a clear 6 m radius.
        m.box("hazard", (gx - 4.3, gx - 2.0), (y, y + 0.25), (1.2, 2.2))
        m.box("steel", (gx - 4.3, gx - 2.0), (y + 1.2, y + 1.3), (1.2, 1.3))
    m.use("Services")
    for z in (-12.0, -9.0):
        m.lathe([(0.0, 0.0), (0.15, 0.9), (0.5, 1.2), (5.5, 1.2), (5.85, 0.9), (6.0, 0.0)], 14,
                along_x(6.6, 1.5, z), "hull")
        for x in (7.6, 11.6):
            m.box("concrete", (x - 0.25, x + 0.25), (0.06, 0.7), (z - 0.9, z + 0.9), skip=("y-",))
    m.box("concrete", (12.4, 16.6), (0.06, 3.4), (7.0, 12.0), skip=("y-",), sides={"y+": "roof"})
    m.box("glass", (12.3, 12.4), (1.4, 2.6), (7.6, 11.4))
    for x in (-13.4, 1.0):
        for z in (-16.4, 16.4):
            m.box("steel", (x - 0.1, x + 0.1), (0.06, 7.0), (z - 0.1, z + 0.1), skip=("y-",))
            m.box("glass", (x - 0.7, x + 0.7), (7.0, 7.7), (z - 0.2, z + 0.2))
    return m


def mission_control() -> Model:
    m = Model(TILES)
    m.use("Base")
    slab(m, (-13, 13), (-11, 11), "asphalt")
    m.use("Main")
    m.box("granite", (-10.5, 10.5), (0.06, 1.0), (-7.5, 7.5), skip=("y-",))
    m.box("glass", (-10.0, 10.0), (1.0, 4.0), (-7.0, 7.0), skip=("y-", "y+"))
    m.box("concrete", (-10.4, 10.4), (4.0, 5.0), (-7.4, 7.4))
    m.box("glass", (-10.0, 10.0), (5.0, 8.0), (-7.0, 7.0), skip=("y-", "y+"))
    m.box("concrete", (-10.4, 10.4), (8.0, 9.2), (-7.4, 7.4), sides={"y+": "roof"})
    for x in (-10.25, -5.1, 0.0, 5.1, 10.25):
        for z in (-7.25, 7.25):
            m.box("concrete", (x - 0.25, x + 0.25), (1.0, 8.0), (z - 0.2, z + 0.2), skip=("y-", "y+"))
    m.use("Tower")
    m.box("concrete", (-9.0, -3.0), (9.2, 13.0), (-3.5, 3.5), skip=("y-",))
    m.box("glass", (-9.6, -2.4), (13.0, 15.4), (-4.1, 4.1), sides={"y-": "concrete"})
    m.box("concrete", (-10.0, -2.0), (15.4, 16.0), (-4.5, 4.5), sides={"y+": "roof"})
    m.lattice("steel_red", (-6.0, 0.0), 16.0, 28.0, 0.7, 0.2, 6, 0.16)
    m.use("Antenna")
    m.lathe([(9.2, 1.3), (10.2, 1.0), (12.4, 0.6)], 12, standing(5.0, 0.0, 0.0), "steel")
    tilt = math.radians(40)
    cos, sin = math.cos(tilt), math.sin(tilt)

    def dish(a: float, b: float, h: float) -> Vec:
        return (5.0 + a * cos + h * sin, 12.9 - a * sin + h * cos, b)

    m.lathe([(0.0, 0.5), (0.35, 1.9), (1.3, 3.8)], 20, dish, "hull")
    m.lathe([(1.35, 3.8), (0.45, 1.9), (0.12, 0.0)], 20, dish, "hull")
    m.lathe([(0.1, 0.12), (2.9, 0.08), (2.9, 0.0)], 6, dish, "dark")
    m.use("Details")
    m.box("granite", (10.0, 12.4), (0.06, 0.5), (4.0, 8.0), skip=("y-",))
    m.box("gate", (10.0, 10.55), (0.5, 3.2), (5.2, 6.8), skip=("x-",))
    m.box("concrete", (10.0, 12.6), (3.6, 4.0), (3.8, 8.2))
    m.box("gate", (10.4, 10.55), (0.06, 3.6), (-2.0, 2.0), skip=("x-",))
    star(m, (0.0, 8.6, 7.45), 0.95, 1)
    star(m, (0.0, 8.6, -7.45), 0.95, -1)
    return m


def monument() -> Model:
    m = Model(TILES)
    m.use("Base")
    m.box("granite", (-7.0, 7.0), (-0.6, 0.3), (-7.0, 7.0), skip=("y-",))
    m.box("granite", (-5.6, 5.6), (0.3, 0.65), (-5.6, 5.6), skip=("y-",))
    m.box("granite", (-4.4, 4.4), (0.65, 1.0), (-4.4, 4.4), skip=("y-",))
    # Pylon that carries the rocket like a frozen exhaust.
    m.lathe([(1.0, 3.6), (1.7, 3.0), (3.6, 2.3), (6.0, 2.9), (6.4, 3.4), (6.4, 0.0)], 16,
            standing(0.0, 0.0, 0.0), "concrete")
    for side in (-1, 1):
        star(m, (0.0, 2.2, side * 4.41), 1.0, side)
        m.box("granite", (-1.4, 1.4), (1.0, 3.4), sorted_pair(side * 3.6, side * 4.4), skip=("y-",))
    for x in (-5.0, 5.0):
        for z in (-5.0, 5.0):
            m.lathe([(0.65, 0.45), (1.3, 0.55), (1.3, 0.0)], 10, standing(x, 0.0, z), "concrete")
    m.use("Rocket")
    rocket(m, standing(0.0, 6.0, 0.0), core=20, booster=12, nozzle=6)
    return m


def sorted_pair(a: float, b: float) -> tuple[float, float]:
    return (min(a, b), max(a, b))


# target folder, mesh file, builder, triangle budget
ASSETS: dict[str, tuple[str, Callable[[], Model], int]] = {
    "buildings/kosm_zarya_monument": ("model.nmf", monument, 3600),
    "buildings/kosm_rocket_factory": ("model.nmf", rocket_factory, 5000),
    "buildings/kosm_assembly_center": ("model.nmf", assembly_center, 8000),
    "buildings/kosm_launch_pad": ("model.nmf", launch_pad, 8000),
    "buildings/kosm_mission_control": ("model.nmf", mission_control, 5000),
    "vehicles/kosm_zarya_k1": ("main.nmf", lambda: rocket_vehicle(on_wagon=True), 10000),
    "vehicles/kosm_zarya_k1_body": ("main.nmf", lambda: rocket_vehicle(on_wagon=False), 10000),
    "vehicles/kosm_body_carrier": ("main.nmf", body_carrier, 3000),
}

# --------------------------------------------------------------------------
# Textures: tileable, drawn pixel by pixel from a fixed seed.

SIZE = 256


def _noise(seed: int, cells: int) -> Callable[[int, int], float]:
    """Tileable value noise in 0..1."""
    rng = random.Random(seed)
    grid = [[rng.random() for _ in range(cells)] for _ in range(cells)]

    def sample(x: int, y: int) -> float:
        fx, fy = x * cells / SIZE, y * cells / SIZE
        ix, iy = int(fx), int(fy)
        tx, ty = fx - ix, fy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = grid[iy % cells], grid[(iy + 1) % cells]
        top = a[ix % cells] * (1 - tx) + a[(ix + 1) % cells] * tx
        low = b[ix % cells] * (1 - tx) + b[(ix + 1) % cells] * tx
        return top * (1 - ty) + low * ty

    return sample


def _painter(name: str) -> Callable[[int, int], tuple[float, float, float]]:
    seed = sum(map(ord, name))
    coarse, medium, fine = _noise(seed, 4), _noise(seed + 1, 16), _noise(seed + 2, 128)
    streak = _noise(seed + 3, 64)

    def shade(rgb: tuple[int, int, int], amount: float) -> tuple[float, float, float]:
        return tuple(c * amount for c in rgb)  # type: ignore[return-value]

    def grime(x: int, y: int, strength: float = 0.18) -> float:
        value = 0.45 * coarse(x, y) + 0.35 * medium(x, y) + 0.2 * fine(x, y)
        return 1 + strength * 2 * (value - 0.5)

    def run_off(x: int, y: int) -> float:
        # Vertical dirt streaks; constant in y at the tile border.
        return 1 - 0.16 * max(0.0, streak(x, 0) - 0.55) / 0.45

    def line(value: int, step: int, width: int) -> bool:
        return value % step < width

    def paint(x: int, y: int) -> tuple[float, float, float]:
        g = grime(x, y)
        if name == "concrete":
            joint = line(x, 128, 2) or line(y, 128, 2)
            return shade((176, 172, 160), g * run_off(x, y) * (0.78 if joint else 1))
        if name == "asphalt":
            return shade((92, 92, 90), grime(x, y, 0.3))
        if name == "scorch":
            soot = 0.45 + 0.55 * coarse(x, y)
            return shade((120, 114, 104), soot * g)
        if name == "granite":
            joint = line(x, 64, 1) or line(y, 64, 1)
            return shade((126, 100, 92), grime(x, y, 0.3) * (0.7 if joint else 1))
        if name == "brick":
            row = y // 8
            joint = y % 8 < 1 or (x + (row % 2) * 8) % 16 < 1
            tone = 0.88 + 0.24 * random.Random(row * 97 + ((x + (row % 2) * 8) % 256) // 16).random()
            return shade((170, 160, 145), g) if joint else shade((146, 84, 66), g * tone)
        if name == "cladding":
            wave = 0.86 + 0.14 * abs(math.sin(x * math.pi / 8))
            seam = 0.75 if line(y, 128, 2) else 1
            return shade((138, 154, 168), wave * seam * g * run_off(x, y))
        if name == "roof":
            return shade((84, 82, 80), grime(x, y, 0.22) * (0.8 if line(x, 64, 2) else 1))
        if name == "glass":
            if line(x, 32, 3) or line(y, 64, 3):
                return shade((168, 168, 160), g)
            pane = random.Random((x // 32) * 31 + (y // 64) * 7).random()
            return shade((74, 98, 112), (0.8 + 0.45 * pane) * (1.15 - 0.3 * (y % 64) / 64))
        if name == "gate":
            rib = 0.8 if line(x, 32, 3) or line(y, 64, 3) else 1
            return shade((78, 100, 84), rib * g * run_off(x, y))
        if name == "steel":
            return shade((128, 132, 134), g * (0.86 if line(y, 64, 2) else 1))
        if name == "steel_red":
            return shade((158, 52, 40), g * (0.86 if line(y, 64, 2) else 1))
        if name == "hazard":
            return shade((206, 164, 44), g) if (x + y) % 64 < 32 else shade((44, 42, 40), g)
        if name == "dark":
            return shade((58, 58, 60), g)
        if name == "hull":
            seam = line(y, 128, 2) or (line(x, 64, 1))
            rivet = y % 128 in (6, 7) and x % 16 in (4, 5)
            return shade((206, 202, 190), grime(x, y, 0.08) * run_off(x, y) * (0.84 if seam else 0.9 if rivet else 1))
        if name == "red":
            return shade((170, 34, 28), grime(x, y, 0.12))
        if name == "nozzle":
            return shade((66, 62, 62), g * (0.75 if line(y, 32, 3) else 1))
        raise KeyError(name)

    return paint


def write_texture(name: str, folder: Path) -> Path:
    paint = _painter(name)
    data = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            data += bytes(max(0, min(255, round(c))) for c in paint(x, y))
    path = folder / f"{name}.ppm"
    path.write_bytes(b"P6 %d %d 255\n" % (SIZE, SIZE) + bytes(data))
    return path


# The game lights upward faces strongly, so pale materials need a lower base.
BRIGHTNESS = {"concrete": 0.55, "asphalt": 0.75, "scorch": 0.75, "steel": 0.75, "cladding": 0.75, "hull": 0.75}


def material_file(used: list[str]) -> str:
    blocks = []
    for name in used:
        shiny = "0.600000" if name in {"glass", "hull", "red"} else "0.150000"
        tint = " ".join([f"{BRIGHTNESS.get(name, 0.85):.6f}"] * 3)
        blocks.append(f"""$SUBMATERIAL {name}
$TEXTURE_MTL 0 {name}.dds
$TEXTURE 1 blankspecular.dds
$TEXTURE 2 blankbump.dds

$DIFFUSECOLOR {tint} 1.000000
$SPECULARCOLOR {shiny} {shiny} {shiny} 1.000000
$AMBIENTCOLOR {tint} 1.000000

$SPECULARPOWER 8.000000
""")
    return "\n".join(blocks) + "\n$END\n"


def build(preview: Path | None) -> None:
    magick = shutil.which("magick")
    if not magick:
        raise SystemExit("ImageMagick 'magick' is required to encode DDS textures")
    with tempfile.TemporaryDirectory() as temporary:
        cache: dict[str, Path] = {}
        for relative, (mesh_name, builder, budget) in ASSETS.items():
            target = WORKSHOP / relative
            target.mkdir(parents=True, exist_ok=True)
            model = builder()
            triangles = model.triangles()
            if triangles > budget:
                raise SystemExit(f"{relative}: {triangles} triangles exceed the budget of {budget}")
            used = model.write_nmf(target / mesh_name)
            (target / "material.mtl").write_text(material_file(used), encoding="utf-8")
            for old in target.glob("*.dds"):
                if old.stem in TILES and old.stem not in used:
                    old.unlink()
            for name in used:
                if name not in cache:
                    source = write_texture(name, Path(temporary))
                    cache[name] = Path(temporary) / f"{name}.dds"
                    subprocess.run([magick, str(source), "-define", "dds:compression=dxt1",
                                    "-define", "dds:mipmaps=8", str(cache[name])], check=True)
                    if preview:
                        preview.mkdir(parents=True, exist_ok=True)
                        subprocess.run([magick, str(source), str(preview / f"{name}.png")], check=True)
                shutil.copyfile(cache[name], target / f"{name}.dds")
            if preview:
                model.write_obj(preview / f"{Path(relative).name}.obj")
            print(f"{relative}: {triangles}/{budget} triangles, {len(used)} materials")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="folder for OBJ and PNG previews")
    build(parser.parse_args().preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
