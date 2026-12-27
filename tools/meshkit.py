"""Small procedural mesh kit for Kosmograd assets.

Coordinates are game coordinates: metres, Y up, X/Z on the ground. They match
the coordinates used in ``building.ini``. Faces wind counter-clockwise seen
from outside. Textures tile, so UVs are plain metres divided by the tile size.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import obj_to_nmf as nmf  # noqa: E402

Vec = tuple[float, ...]
SIDES = ("x-", "x+", "y-", "y+", "z-", "z+")


class Model:
    """Named nodes, each holding triangles grouped by material."""

    def __init__(self, tiles: dict[str, float]) -> None:
        self.tiles = tiles  # material name -> metres covered by one texture tile
        self.nodes: dict[str, dict[str, list[list[tuple[Vec, Vec, Vec]]]]] = {}
        self.node = ""

    def use(self, node: str) -> None:
        self.node = node
        self.nodes.setdefault(node, {})

    def tri(self, material: str, corners: list[tuple[Vec, Vec, Vec]]) -> None:
        if material not in self.tiles:
            raise KeyError(f"unknown material: {material}")
        self.nodes[self.node].setdefault(material, []).append(corners)

    def poly(self, material: str, points: list[Vec], *, two_sided: bool = False) -> None:
        """Flat convex polygon with planar UVs."""
        normal = nmf._unit(nmf._cross(nmf._sub(points[1], points[0]), nmf._sub(points[2], points[0])))
        size = self.tiles[material]
        ax, ay, az = (abs(c) for c in normal)

        def uv(p: Vec) -> Vec:
            if ay >= ax and ay >= az:
                return (p[0] / size, p[2] / size)
            return ((p[2] if ax > az else p[0]) / size, -p[1] / size)

        corners = [(p, normal, uv(p)) for p in points]
        for i in range(1, len(points) - 1):
            self.tri(material, [corners[0], corners[i], corners[i + 1]])
        if two_sided:
            self.poly(material, points[::-1])

    def quad(self, material: str, points: list[Vec]) -> None:
        """Four corners that show the whole texture once, starting at its bottom left."""
        normal = nmf._unit(nmf._cross(nmf._sub(points[1], points[0]), nmf._sub(points[2], points[0])))
        corners = [(p, normal, uv) for p, uv in zip(points, ((0, 1), (1, 1), (1, 0), (0, 0)))]
        self.tri(material, corners[:3])
        self.tri(material, [corners[0], corners[2], corners[3]])

    def box(
        self,
        material: str,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        *,
        skip: Iterable[str] = (),
        sides: dict[str, str] | None = None,
    ) -> None:
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        faces = {
            "x-": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            "x+": [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
            "y-": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "y+": [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
            "z-": [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
            "z+": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        }
        for side in SIDES:
            if side not in skip:
                self.poly((sides or {}).get(side, material), faces[side])

    def beam(self, material: str, a: Vec, b: Vec, width: float) -> None:
        """Square bar between two points, without end caps."""
        axis = nmf._unit(nmf._sub(b, a))
        helper = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
        u = nmf._unit(nmf._cross(helper, axis))
        v = nmf._cross(axis, u)
        h = width / 2
        ring = [
            tuple(h * (su * u[k] + sv * v[k]) for k in range(3))
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        low = [tuple(a[k] + r[k] for k in range(3)) for r in ring]
        high = [tuple(b[k] + r[k] for k in range(3)) for r in ring]
        for i in range(4):
            j = (i + 1) % 4
            self.poly(material, [low[i], low[j], high[j], high[i]])

    def lattice(
        self,
        material: str,
        centre: tuple[float, float],
        y0: float,
        y1: float,
        bottom: float,
        top: float,
        bays: int,
        bar: float,
    ) -> None:
        """Square lattice tower; ``bottom`` and ``top`` are half widths."""
        cx, cz = centre
        signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))

        def corner(i: int, t: float) -> Vec:
            h = bottom + (top - bottom) * t
            return (cx + signs[i][0] * h, y0 + (y1 - y0) * t, cz + signs[i][1] * h)

        for i in range(4):
            self.beam(material, corner(i, 0), corner(i, 1), bar)
            j = (i + 1) % 4
            for bay in range(bays):
                t0, t1 = bay / bays, (bay + 1) / bays
                pair = (corner(i, t0), corner(j, t1)) if bay % 2 == 0 else (corner(j, t0), corner(i, t1))
                self.beam(material, *pair, bar * 0.6)
                self.beam(material, corner(i, t1), corner(j, t1), bar * 0.6)

    def lathe(
        self,
        profile: list[tuple[float, float]],
        segments: int,
        place: Callable[[float, float, float], Vec],
        material: str | Callable[[float], str],
        *,
        skin: tuple[float, float] | None = None,
        smooth: bool = False,
    ) -> None:
        """Surface of revolution.

        ``profile`` lists (height, radius) upward. ``place(a, b, h)`` maps local
        coordinates to the model and must keep the orientation (determinant +1
        for local axes a, h, b being X, Y, Z). ``material`` may depend on height.
        ``skin`` wraps the texture once around: its bottom edge lies at the first
        height and its top edge at the second. ``smooth`` hides shallow edges
        between bands.
        """
        origin = place(0, 0, 0)
        axes = [nmf._sub(place(*axis), origin) for axis in ((1, 0, 0), (0, 0, 1), (0, 1, 0))]
        if nmf._dot(axes[0], nmf._cross(axes[1], axes[2])) <= 0:
            raise ValueError("place() mirrors the solid, so its faces would point inward")
        turn = 2 * math.pi / segments
        slants = [math.atan2(r0 - r1, h1 - h0) for (h0, r0), (h1, r1) in zip(profile, profile[1:])]

        def slant(band: int, neighbour: int) -> float:
            if smooth and 0 <= neighbour < len(slants) and abs(slants[band] - slants[neighbour]) < 0.6:
                return (slants[band] + slants[neighbour]) / 2
            return slants[band]

        for band, ((h0, r0), (h1, r1)) in enumerate(zip(profile, profile[1:])):
            name = material if isinstance(material, str) else material((h0 + h1) / 2)
            size = self.tiles[name]
            radius = max(r0, r1)
            repeat = max(1, round(2 * math.pi * radius / size))

            def corner(i: int, h: float, r: float, lean: float) -> tuple[Vec, Vec, Vec]:
                # Local a = cos, b = -sin turns counter-clockwise seen from +h.
                c, s = math.cos(i * turn), -math.sin(i * turn)
                nr, nh = math.cos(lean), math.sin(lean)
                normal = nmf._unit(nmf._sub(place(c * nr, s * nr, nh), origin))
                if skin:
                    return (place(c * r, s * r, h), normal, (i / segments, (skin[1] - h) / (skin[1] - skin[0])))
                along = h / size if abs(h1 - h0) > 1e-6 else r / size
                return (place(c * r, s * r, h), normal, (i / segments * repeat, -along))

            low, high = slant(band, band - 1), slant(band, band + 1)
            for i in range(segments):
                a, b = corner(i, h0, r0, low), corner(i + 1, h0, r0, low)
                c, d = corner(i + 1, h1, r1, high), corner(i, h1, r1, high)
                if r0 > 1e-6:
                    self.tri(name, [a, b, c])
                if r1 > 1e-6:
                    self.tri(name, [a, c, d])

    def pipe(self, material: str, points: list[Vec], radius: float, segments: int = 6) -> None:
        """Round pipe along a polyline, open at both ends."""
        for a, b in zip(points, points[1:]):
            axis = nmf._unit(nmf._sub(b, a))
            helper = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
            u = nmf._unit(nmf._cross(helper, axis))
            v = nmf._cross(u, axis)
            length = math.dist(a, b)
            self.lathe([(0.0, radius), (length, radius)], segments,
                       lambda p, q, h, a=a, u=u, v=v, axis=axis: tuple(
                           a[k] + p * u[k] + q * v[k] + h * axis[k] for k in range(3)), material)

    def triangles(self) -> int:
        return sum(len(t) for mats in self.nodes.values() for t in mats.values())

    def meshes(self) -> tuple[list[nmf.Mesh], list[str]]:
        used = [m for m in self.tiles if any(m in mats for mats in self.nodes.values())]
        result = []
        for name, mats in self.nodes.items():
            mesh = nmf.Mesh(name)
            lookup: dict[tuple, int] = {}
            for index, material in enumerate(used):
                start = len(mesh.indices)
                for corners in mats.get(material, ()):
                    if nmf._area2(*(c[0] for c in corners)) < 1e-12:
                        continue
                    for corner in corners:
                        key = tuple(tuple(round(v, 5) for v in part) for part in corner)
                        if key not in lookup:
                            lookup[key] = len(mesh.vertices)
                            mesh.vertices.append(key)
                        mesh.indices.append(lookup[key])
                if len(mesh.indices) > start:
                    mesh.submeshes.append((start, len(mesh.indices) - start, index))
            if len(mesh.vertices) > nmf.MAX_VERTICES:
                raise nmf.MeshError(f"{name}: too many vertices")
            if mesh.indices:
                result.append(mesh)
        return result, used

    def write_nmf(self, path: Path) -> list[str]:
        meshes, used = self.meshes()
        path.write_bytes(nmf.write_nmf(meshes, used))
        return used

    def write_obj(self, path: Path) -> None:
        """Preview export for Blender (Y up)."""
        lines, count = [], 1
        for node, mats in self.nodes.items():
            lines.append(f"o {node}")
            for material, triangles in mats.items():
                lines.append(f"usemtl {material}")
                for corners in triangles:
                    for p, n, t in corners:
                        lines.append("v %.5f %.5f %.5f" % p)
                        lines.append("vn %.5f %.5f %.5f" % n)
                        lines.append("vt %.5f %.5f" % (t[0], 1 - t[1]))
                    lines.append("f " + " ".join(f"{count + k}/{count + k}/{count + k}" for k in range(3)))
                    count += 3
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
