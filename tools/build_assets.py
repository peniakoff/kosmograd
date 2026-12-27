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
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import textures  # noqa: E402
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
    **{name: metres for name, (_, metres, _) in textures.TILES.items()},
    **{name: 1.0 for name in textures.SKINS},  # wrapped once around, not tiled
}
RAIL_TOP = 0.2

# --------------------------------------------------------------------------
# Zarya-K1. Same outline as the source model in blender/assets/vehicles/.
# (height above the nozzle plane, radius)
CORE = [(1.0, 0.0), (1.0, 1.0), (1.6, 1.25), (4.0, 1.3), (19.0, 1.5), (20.5, 1.5)]
UPPER = [(21.7, 1.1), (21.7, 1.5), (22.0, 1.5), (23.8, 1.45), (24.0, 1.1), (24.8, 1.1), (24.8, 0.0)]
CAPSULE = [(24.8, 0.0), (24.8, 1.1), (25.0, 1.3), (28.5, 1.3), (28.6, 1.35), (29.6, 1.27), (30.5, 1.1), (31.3, 0.87),
           (32.0, 0.6), (32.6, 0.32), (33.0, 0.0)]
BOOSTER = [(1.0, 0.0), (1.0, 1.2), (1.6, 1.3), (4.0, 1.35), (9.0, 1.25), (16.6, 0.63), (19.5, 0.35), (20.0, 0.2),
           (20.2, 0.0)]
ROCKET_LENGTH = 33.0
AXIS_HEIGHT = 5.0  # rocket axis above the rail while lying down
STAND_AXIS = -3.2  # where the game puts the rocket axis while it tips it up
STAND_LIFT = 1.1  # nozzle plane above the origin of the pad
DECK = 2.35  # deck of the road carrier, above its low cab

Place = Callable[[float, float, float], Vec]


def standing(x: float, y: float, z: float) -> Place:
    return lambda a, b, h: (x + a, y + h, z + b)


def lying(y: float, z: float) -> Place:
    return lambda a, b, h: (a, y - b, z + h)


def along_x(x: float, y: float, z: float) -> Place:
    """Axis along +X. Swapping two axes alone would mirror the solid, hence the minus."""
    return lambda a, b, h: (x + h, y + a, z - b)


def bell(m: Model, place: Place, a: float, b: float, size: float, segments: int, detail: bool) -> None:
    """Nozzle with its dark inside, opening downward at height 0."""
    shape = [(0.35, 0.0), (0.0, 0.3), (0.0, 0.33), (0.25, 0.3), (0.55, 0.22), (0.75, 0.15), (1.05, 0.2)]
    if not detail:
        shape = [(0.35, 0.0), (0.0, 0.32), (0.6, 0.24), (1.05, 0.2)]
    low = 1.05 * (1 - size)
    m.lathe([(low + h * size, r * size) for h, r in shape], segments,
            lambda p, q, h: place(a + p, b + q, h), "nozzle", smooth=detail)


def cluster(m: Model, place: Place, a: float, b: float, spread: float, segments: int, detail: bool) -> None:
    for sa, sb in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        bell(m, place, a + sa * spread, b + sb * spread, 1.0, segments, detail)


def core_stage(m: Model, place: Place, *, core: int, detail: bool = True) -> None:
    """Second stage without its engine, up to the joint with the capsule."""
    skin = (0.0, ROCKET_LENGTH)
    m.lathe(CORE, core, place, "zarya_core", skin=skin, smooth=True)
    # Open truss around the engine bay of the upper section.
    m.lathe([(20.5, 1.5), (20.5, 1.05), (21.7, 1.05)], core // 2, place, "dark")
    struts = 12 if detail else 8
    for k in range(struts):
        a0, a1 = (2 * math.pi * (k + d) / struts for d in (0, 1))
        ends = [(1.43 * math.cos(a), 1.43 * math.sin(a)) for a in (a0, a1)]
        m.beam("red", place(*ends[0], 20.45), place(*ends[1], 21.75), 0.1)
        m.beam("red", place(*ends[1], 20.45), place(*ends[0], 21.75), 0.1)
    m.lathe(UPPER, core, place, "zarya_core", skin=skin, smooth=True)
    if detail:
        for side in (-1, 1):
            # Cable ducts on the core, clear of the lettering.
            for h0, h1, r in ((4.2, 11.5, 1.36), (11.5, 18.9, 1.44)):
                a, b = side * 0.924 * r, side * 0.383 * r
                m.beam("steel", place(a, b, h0), place(a * 1.06, b * 1.06, h1), 0.2)


def core_engine(m: Model, place: Place, *, nozzle: int, detail: bool = True, loose: bool = False) -> None:
    """Four chambers and four steering engines. ``loose`` adds what the core hides."""
    cluster(m, place, 0.0, 0.0, 0.42, nozzle, detail)
    if detail:
        for a, b in ((1.02, 0.0), (0.0, 1.02), (-1.02, 0.0), (0.0, -1.02)):
            bell(m, place, a, b, 0.55, 8, detail)
    if loose:
        m.lathe([(1.02, 0.0), (1.02, 0.95), (1.14, 0.95), (1.14, 0.0)], 20, place, "steel")
        m.lathe([(1.14, 0.0), (1.14, 0.3), (1.9, 0.34), (2.0, 0.22), (2.5, 0.22), (2.6, 0.0)], 14, place, "dark")
        for sa, sb in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            m.pipe("steel", [place(sa * 0.42, sb * 0.42, 1.1), place(sa * 0.48, sb * 0.48, 1.6),
                             place(sa * 0.2, sb * 0.2, 1.85)], 0.08, 6)
            m.beam("red", place(sa * 0.62, sb * 0.62, 1.1), place(sa * 0.12, sb * 0.12, 2.35), 0.08)


def booster_direction(k: int) -> tuple[float, float]:
    """Boosters sit on the diagonals, which keeps the lying rocket 7.2 m wide."""
    return math.cos(math.pi / 4 + k * math.pi / 2), math.sin(math.pi / 4 + k * math.pi / 2)


def booster_stage(m: Model, place: Place, k: int, *, booster: int, nozzle: int, detail: bool = True) -> None:
    """First-stage block number k, in its place beside the core."""
    ua, ub = booster_direction(k)

    def offset(h: float) -> float:
        return 2.65 if h <= 4.0 else 2.65 - 1.05 * (h - 4.0) / 16.2

    def spot(d: float, t: float, h: float) -> Vec:
        """Point at distance d from the rocket axis, t to the side, height h."""
        return place(ua * d - ub * t, ub * d + ua * t, h)

    m.lathe(BOOSTER, booster, lambda p, q, h: place(ua * offset(h) + p, ub * offset(h) + q, h),
            "zarya_booster", skin=(0.0, 20.2), smooth=True)
    cluster(m, place, ua * 2.65, ub * 2.65, 0.4, nozzle, detail)
    if detail:
        for t in (-0.95, 0.95):
            bell(m, place, ua * 2.65 - ub * t, ub * 2.65 + ua * t, 0.5, 8, detail)
            # Struts that tie the booster to the core.
            m.beam("steel", spot(1.15, t * 0.3, 4.6), spot(2.0, t, 4.3), 0.13)
        m.beam("steel", spot(1.3, 0.0, 18.3), spot(1.62, 0.0, 19.4), 0.22)
        m.beam("steel", spot(3.98, 0.0, 4.2), spot(3.62, 0.0, 9.0), 0.18)
    outline = [(3.85, 1.0), (5.05, 1.0), (4.85, 2.2), (3.85, 3.6)]
    sides = [[spot(d, t, h) for d, h in outline] for t in (-0.07, 0.07)]
    for i in range(4):
        j = (i + 1) % 4
        m.poly("steel", [sides[0][i], sides[0][j], sides[1][j], sides[1][i]], two_sided=True)
    for side_points in sides:
        m.poly("steel", side_points, two_sided=True)


def capsule(m: Model, place: Place, *, core: int) -> None:
    """Payload fairing."""
    m.lathe(CAPSULE, core, place, "zarya_core", skin=(0.0, ROCKET_LENGTH), smooth=True)


def satellite(m: Model, place: Place) -> None:
    """Zarya: a polished sphere with four swept antennas, drawn where it flies inside the capsule."""
    centre, r = 26.6, 0.78
    ball = [(centre - r * math.cos(math.pi * i / 12), r * math.sin(math.pi * i / 12)) for i in range(13)]
    ball[0], ball[-1] = (ball[0][0], 0.0), (ball[-1][0], 0.0)
    m.lathe(ball, 24, place, "steel", smooth=True)
    m.lathe([(centre - 0.05, 0.77), (centre - 0.05, 0.84), (centre + 0.05, 0.84), (centre + 0.05, 0.77)], 24, place, "dark")
    m.lathe([(25.4, 0.0), (25.4, 0.5), (25.55, 0.5), (26.05, 0.4)], 16, place, "red")
    for k in range(4):
        ua, ub = booster_direction(k)
        m.lathe([(-0.16, 0.0), (-0.16, 0.12), (0.16, 0.09), (0.16, 0.0)], 8,
                lambda p, q, h, ua=ua, ub=ub: place(ua * 0.62 + p, ub * 0.62 + q, centre + 0.52 + h), "dark")
        m.pipe("steel", [place(ua * 0.62, ub * 0.62, centre + 0.6), place(ua * 0.98, ub * 0.98, 29.4)], 0.025, 5)


def rocket(m: Model, place: Place, *, core: int, booster: int, nozzle: int, detail: bool = True) -> None:
    core_stage(m, place, core=core, detail=detail)
    core_engine(m, place, nozzle=nozzle, detail=detail)
    capsule(m, place, core=core)
    for k in range(4):
        booster_stage(m, place, k, booster=booster, nozzle=nozzle, detail=detail)


# Part -> (what it draws, sideways centre while lying, height that lies at its middle).
# The game needs every one of them in the hall before it assembles the rocket.
PARTS: dict[str, tuple[Callable[[Model, Place], None], float, float]] = {
    "kosm_zarya_k1_body": (lambda m, p: core_stage(m, p, core=36), 0.0, 12.9),
    "kosm_zarya_k1_engine": (lambda m, p: core_engine(m, p, nozzle=14, loose=True), 0.0, 1.3),
    "kosm_zarya_k1_capsule": (lambda m, p: capsule(m, p, core=36), 0.0, 28.9),
    "kosm_zarya_satellite": (satellite, 0.0, 27.4),
    **{f"kosm_zarya_k1_booster_{letter}": (
        lambda m, p, k=k: booster_stage(m, p, k, booster=24, nozzle=12),
        round(2.65 * booster_direction(k)[0], 2), 10.1) for k, letter in enumerate("bvgd")},
}


def part_ground(name: str) -> float:
    """Height of the rocket axis above the ground when the loose part lies on it."""
    draw, side, middle = PARTS[name]
    m = Model(TILES)
    m.use("Part")
    draw(m, lambda a, b, h: (a - side, -b, h - middle))
    lowest = min(corner[0][1] for faces in m.nodes["Part"].values() for face in faces for corner in face)
    return round(-lowest, 2)


def part_model(name: str) -> Model:
    draw, side, middle = PARTS[name]
    axis = part_ground(name)
    m = Model(TILES)
    m.use("Part")
    draw(m, lambda a, b, h: (a - side, axis - b, h - middle))
    return m


def part_point(name: str, a: float, b: float, h: float) -> Vec:
    """Point of the rocket in the coordinates of a loose part, for its flames."""
    _, side, middle = PARTS[name]
    return tuple(round(v, 2) + 0.0 for v in (a - side, part_ground(name) - b, h - middle))  # type: ignore[return-value]


def part_offset(name: str) -> Vec:
    """Offset under $ROCKET_PART that puts the part in its place on the pad."""
    _, side, middle = PARTS[name]
    return tuple(round(v, 2) + 0.0 for v in (side, STAND_AXIS - part_ground(name), STAND_LIFT + middle))  # type: ignore[return-value]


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
        for side in (-1, 1):
            m.beam("steel", (side * 1.3, 1.2, z - 1.3), (side * (half - 0.2), top - 0.15, z), 0.16)
            m.beam("steel", (side * 1.3, 1.2, z + 1.3), (side * (half - 0.2), top - 0.15, z), 0.16)
    for side in (-1, 1):
        # Truss frame under the bed between the bogies.
        m.beam("steel", (side * 1.2, 0.62, -9.0), (side * 1.2, 0.62, 9.0), 0.14)
        for i in range(8):
            z = -9.0 + i * 2.25
            low, high = (0.62, 1.05) if i % 2 == 0 else (1.05, 0.62)
            m.beam("steel", (side * 1.2, low, z), (side * 1.2, high, z + 2.25), 0.1)
        # Hydraulic cylinder that tips the rocket.
        m.pipe("dark", [(side * 0.9, 1.5, -10.5), (side * 0.9, 1.75, -7.8)], 0.17, 8)
        m.pipe("steel", [(side * 0.9, 1.75, -7.8), (side * 0.9, 1.9, -6.2)], 0.1, 8)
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
    """Heavy truck for one rocket part. The front is +Z.

    The smallest base game depot takes vehicles up to about 17 m, so the 24 m
    core stage hangs over both ends, above a low cab.
    """
    m = Model(TILES)
    m.use("Chassis")
    m.box("steel", (-1.5, 1.5), (2.1, DECK), (-8.4, 4.8))
    m.box("steel", (-1.4, 1.4), (0.95, 1.2), (-8.4, 4.8))
    for x in (-1.0, 1.0):
        m.box("dark", (x - 0.2, x + 0.2), (0.6, 0.95), (-8.4, 8.0))
    m.box("hazard", (-1.55, 1.55), (2.0, DECK), (-8.5, -8.4))
    m.box("hazard", (-1.55, 1.55), (0.7, 1.1), (-8.5, -8.4))
    # Truss that carries the deck.
    for x in (-1.3, 1.3):
        for i in range(6):
            z = -8.2 + i * 2.14
            m.beam("steel_red", (x, 1.15, z), (x, 2.15, z), 0.16)
            m.beam("steel_red", (x, 1.15, z), (x, 2.15, z + 2.14), 0.12)
    for x in (-0.55, 0.55):
        m.box("lagging", (x - 0.35, x + 0.35), (1.2, 1.9), (0.4, 3.6))
    m.use("Cab")
    m.box("steel_red", (-1.45, 1.45), (0.7, 1.45), (5.0, 8.2))
    m.box("glass", (-1.38, 1.38), (1.45, 2.05), (5.6, 8.1))
    m.box("steel_red", (-1.42, 1.42), (2.05, 2.2), (5.0, 8.15))
    m.box("dark", (-1.4, 1.4), (1.45, 2.05), (5.0, 5.6))
    m.box("hazard", (-1.45, 1.45), (0.55, 0.95), (8.2, 8.35))
    m.use("Wheels")
    for z in (-7.6, -6.3, -5.0, -3.7, 0.6, 1.9, 3.9, 7.0):
        for x in (-1.25, 1.25):
            wheel(m, x, 0.5, z, 0.5, 0.45)
    return m


def rocket_vehicle() -> Model:
    """The assembled rocket on its rail bed."""
    m = Model(TILES)
    m.use("Rocket")
    rocket(m, lying(AXIS_HEIGHT, -ROCKET_LENGTH / 2), core=36, booster=24, nozzle=12)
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


FLOODLIGHTS = ((-14.6, -16.0), (-14.6, 16.0), (3.0, 16.0), (4.6, -16.0))
PAD_X = 0.0  # the game raises the rocket at the building origin; the track runs at x = -11.5


def railing(m: Model, points: list[Vec], *, height: float = 1.0, step: float = 2.4) -> None:
    """Handrail with a knee rail along a polyline of floor points."""
    for a, b in zip(points, points[1:]):
        for up in (height, height * 0.5):
            m.beam("hazard", (a[0], a[1] + up, a[2]), (b[0], b[1] + up, b[2]), 0.07)
        posts = max(1, round(math.dist(a, b) / step))
        for i in range(posts + 1):
            p = tuple(a[k] + (b[k] - a[k]) * i / posts for k in range(3))
            m.beam("hazard", p, (p[0], p[1] + height, p[2]), 0.07)


def floodlight(m: Model, x: float, z: float, top: float) -> None:
    """Lamp post that lights the stand at the origin."""
    m.box("pad_concrete", (x - 0.35, x + 0.35), (0.06, 0.4), (z - 0.35, z + 0.35), skip=("y-",))
    m.pipe("truss", [(x, 0.4, z), (x, top, z)], 0.13)
    reach = math.hypot(x, z)
    fx, fz = -x / reach, -z / reach  # toward the stand
    for side in (-1, 1):
        cx, cz = x - fz * side * 0.55, z + fx * side * 0.55
        m.beam("truss", (x, top - 0.1, z), (cx, top - 0.1, cz), 0.1)
        # Head tilted down: a front frame with the lamp and a smaller back.
        def corner(forward: float, right: float, up: float, cx: float = cx, cz: float = cz) -> Vec:
            tilt = forward - 0.35 * up
            return (cx + fx * tilt - fz * right, top + 0.4 + up - 0.35 * forward, cz + fz * tilt + fx * right)

        front = [corner(0.25, r, u) for r, u in ((-0.45, -0.35), (0.45, -0.35), (0.45, 0.35), (-0.45, 0.35))]
        back = [corner(-0.25, r, u) for r, u in ((-0.28, -0.22), (0.28, -0.22), (0.28, 0.22), (-0.28, 0.22))]
        m.quad("lamp", front[::-1])
        m.poly("dark", back)
        for k in range(4):
            n = (k + 1) % 4
            m.poly("dark", [front[k], front[n], back[n], back[k]])


def support_arm(m: Model, dx: int, dz: int) -> None:
    """Truss arm that holds the rocket. It does not move at launch.

    The game turns the rocket on its own, so the arm stays clear of the boosters
    and fins at every angle.
    """
    def at(radius: float, y: float, side: float) -> Vec:
        return (PAD_X + dx * radius - dz * side, y, dz * radius + dx * side)

    def chord(outer: bool, side: int, t: float) -> Vec:
        (r0, y0), (r1, y1) = ((7.1, 2.5), (4.75, 10.9)) if outer else ((5.9, 2.2), (4.2, 10.4))
        return at(r0 + (r1 - r0) * t, y0 + (y1 - y0) * t, side * (0.85 - 0.45 * t))

    bays = 4
    corners = ((True, -1), (True, 1), (False, 1), (False, -1))
    for outer, side in corners:
        m.beam("truss", chord(outer, side, 0), chord(outer, side, 1), 0.24)
    for k in range(4):
        near, far = corners[k], corners[(k + 1) % 4]
        for bay in range(bays):
            t0, t1 = bay / bays, (bay + 1) / bays
            pair = (chord(*near, t0), chord(*far, t1)) if bay % 2 else (chord(*far, t0), chord(*near, t1))
            m.beam("truss", *pair, 0.12)
            m.beam("truss", chord(*near, t1), chord(*far, t1), 0.12)
    # Grip pad, pivot and counterweight.
    grip = [at(r, y, s) for r, y, s in ((4.15, 9.9, -0.7), (4.15, 9.9, 0.7), (4.05, 11.1, 0.7), (4.05, 11.1, -0.7))]
    rear = [at(r, y, s) for r, y, s in ((4.6, 9.9, -0.7), (4.6, 9.9, 0.7), (4.6, 11.1, 0.7), (4.6, 11.1, -0.7))]
    solid(m, "truss_red", grip, rear)
    foot = [at(r, y, s) for r, y, s in ((5.7, 2.0, -1.1), (5.7, 2.0, 1.1), (5.7, 2.6, 1.1), (5.7, 2.6, -1.1))]
    heel = [at(r, y, s) for r, y, s in ((7.3, 2.0, -1.1), (7.3, 2.0, 1.1), (7.3, 2.9, 1.1), (7.3, 2.9, -1.1))]
    solid(m, "truss_red", foot, heel)
    front = [at(r, y, s) for r, y, s in ((7.3, 2.1, -0.9), (7.3, 2.1, 0.9), (7.0, 4.3, 0.9), (7.0, 4.3, -0.9))]
    back = [at(r, y, s) for r, y, s in ((8.1, 2.1, -0.9), (8.1, 2.1, 0.9), (7.8, 4.3, 0.9), (7.8, 4.3, -0.9))]
    solid(m, "hazard", front, back)


def solid(m: Model, material: str, near: list[Vec], far: list[Vec]) -> None:
    """Closed block between two quads with matching corners, in either winding."""
    faces = [near, far] + [[near[k], near[(k + 1) % 4], far[(k + 1) % 4], far[k]] for k in range(4)]
    middle = [sum(p[k] for p in near + far) / 8 for k in range(3)]
    for face in faces:
        u, v = ([face[i][k] - face[0][k] for k in range(3)] for i in (1, 2))
        normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        outward = sum(normal[k] * (sum(p[k] for p in face) / 4 - middle[k]) for k in range(3))
        m.poly(material, face if outward > 0 else face[::-1])


def launch_pad() -> Model:
    m = Model(TILES)
    m.use("Base")
    m.box("pad_concrete", (-13.6, 17), (-0.6, 0.06), (-17, 17), skip=("y-", "x-"))
    # Low platform beyond the track: uneven ground would show through a flat slab here.
    m.box("pad_concrete", (-17, -13.6), (-0.6, 0.45), (-17, 17), skip=("y-",))
    rails(m, -11.5, -17, 17)
    # Flame channel: open toward +Z, with a ramp that turns the exhaust.
    m.box("burnt", (-5.7, 5.7), (0.06, 0.12), (-5.7, 16.9), skip=("y-",))
    m.poly("burnt", [(-5.7, 0.95, -5.7), (-5.7, 0.13, 3.0), (5.7, 0.13, 3.0), (5.7, 0.95, -5.7)])
    m.box("hazard", (-8.9, -8.6), (0.06, 0.1), (-16.5, 16.5), skip=("y-", "z-", "z+"))
    m.box("hazard", (8.6, 16.6), (0.06, 0.1), (-3.6, -3.3), skip=("y-",))
    m.box("hazard", (8.6, 16.6), (0.06, 0.1), (3.3, 3.6), skip=("y-",))

    m.use("Stand")
    # Raised deck on three sides of the channel; its inner faces are burnt.
    deck = 1.5
    for side in (-1, 1):
        x = sorted_pair(side * 5.7, side * 8.2)
        inner = "x-" if side > 0 else "x+"
        m.box("pad_concrete", x, (0.06, deck), (-8.2, 9.0), skip=("y-",), sides={inner: "burnt"})
        # Wing walls slope down along the channel.
        wall = sorted_pair(side * 5.7, side * 6.5)
        near = [(wall[0], 0.06, 9.0), (wall[1], 0.06, 9.0), (wall[1], deck, 9.0), (wall[0], deck, 9.0)]
        far = [(wall[0], 0.06, 16.9), (wall[1], 0.06, 16.9), (wall[1], 0.4, 16.9), (wall[0], 0.4, 16.9)]
        solid(m, "burnt", near, far)
        # Stairs up to the deck.
        for i in range(5):
            m.box("pad_concrete", sorted_pair(side * 6.7, side * 7.9), (0.06, deck - 0.28 * (i + 1)),
                  (9.0 + 0.4 * i, 9.4 + 0.4 * i), skip=("y-", "z-"))
    m.box("pad_concrete", (-5.7, 5.7), (0.06, deck), (-8.2, -5.7), skip=("y-", "x-", "x+"), sides={"z+": "burnt"})
    railing(m, [(-8.1, deck, 8.9), (-8.1, deck, 1.3)])
    railing(m, [(-8.1, deck, -1.3), (-8.1, deck, -8.1), (-1.3, deck, -8.1)])
    railing(m, [(1.3, deck, -8.1), (8.1, deck, -8.1), (8.1, deck, -1.3)])
    railing(m, [(8.1, deck, 1.3), (8.1, deck, 8.9)])
    # Launch ring that carries the arms across the channel.
    m.lathe([(deck, 5.35), (deck, 7.0), (2.0, 7.0), (2.0, 5.35), (deck, 5.35)], 32, standing(PAD_X, 0.0, 0.0),
            lambda h: "grating" if h > 1.99 else "truss")
    for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        support_arm(m, dx, dz)

    m.use("Masts")
    for x, z in ((15.2, -15.2), (15.2, 15.2), (-6.0, -15.2), (-6.0, 15.2)):
        m.box("pad_concrete", (x - 1.3, x + 1.3), (0.06, 0.8), (z - 1.3, z + 1.3), skip=("y-",))
        m.lattice("truss", (x, z), 0.8, 22.0, 0.95, 0.55, 5, 0.2)
        m.lattice("truss_red", (x, z), 22.0, 32.0, 0.55, 0.3, 3, 0.18)
        m.box("grating", (x - 0.95, x + 0.95), (21.9, 22.05), (z - 0.95, z + 0.95))
        m.pipe("truss_red", [(x, 32.0, z), (x, 40.0, z)], 0.07, 5)

    m.use("Gantry")
    gx, half, floors, rise = 11.6, 2.0, 8, 3.9
    m.box("pad_concrete", (gx - 2.6, gx + 2.6), (0.06, 0.8), (-2.6, 2.6), skip=("y-",))
    m.lattice("truss_red", (gx, 0.0), 0.8, 32.0, half, half, floors, 0.3)
    for level in range(1, floors + 1):
        y = 0.8 + level * rise
        m.box("grating", (gx - 2.2, gx + 2.2), (y - 0.12, y + 0.05), (-2.2, 2.2))
        for a, b in (((-2.15, -2.15), (2.15, -2.15)), ((2.15, -2.15), (2.15, 2.15)), ((2.15, 2.15), (-2.15, 2.15))):
            for up in (0.55, 1.05):
                m.beam("hazard", (gx + a[0], y + up, a[1]), (gx + b[0], y + up, b[1]), 0.06)
        # Flights of stairs alternate along the far side.
        z0, z1 = (-1.7, 1.7) if level % 2 else (1.7, -1.7)
        flight = [(gx + 1.0, y - rise, z0), (gx + 1.8, y - rise, z0), (gx + 1.8, y, z1), (gx + 1.0, y, z1)]
        m.poly("grating", flight, two_sided=True)
        for x in (1.0, 1.8):
            m.beam("hazard", (gx + x, y - rise + 1.0, z0), (gx + x, y + 1.0, z1), 0.06)
    # Lift shaft up the middle.
    m.box("lagging", (gx - 0.8, gx + 0.5), (0.8, 33.4), (-0.7, 0.7), skip=("y-",))
    for y, reach in ((8.6, 6.2), (16.4, 5.7), (24.2, 5.7), (28.1, 5.7)):
        # Access bridges end outside the path of the fins and boosters.
        x0, x1 = reach, gx - 2.0
        m.box("grating", (x0, x1), (y + 0.0, y + 0.14), (-0.9, 0.9))
        for z in (-0.9, 0.9):
            m.beam("truss_red", (x0, y + 1.15, z), (x1, y + 1.15, z), 0.1)
            m.beam("truss_red", (x0, y + 0.05, z), (x0, y + 1.15, z), 0.1)
            m.beam("truss_red", (x0, y + 0.1, z), ((x0 + x1) / 2, y + 1.15, z), 0.08)
            m.beam("truss_red", ((x0 + x1) / 2, y + 1.15, z), (x1, y + 0.1, z), 0.08)
            m.beam("truss_red", (x0 + 0.8, y, z), (gx - 2.0, y - 1.8, z), 0.12)
    # Crane on the roof.
    m.box("truss", (gx - 0.7, gx + 0.7), (33.4, 35.0), (-0.7, 0.7), skip=("y-",))
    m.beam("hazard", (gx, 35.0, -3.6), (gx, 35.0, 8.0), 0.4)
    m.beam("truss", (gx, 36.8, 0.0), (gx, 35.1, 7.6), 0.08)
    m.beam("truss", (gx, 36.8, 0.0), (gx, 35.1, -3.4), 0.08)
    m.beam("truss", (gx, 35.0, 0.0), (gx, 36.8, 0.0), 0.2)
    m.box("dark", (gx - 0.6, gx + 0.6), (34.2, 35.0), (-3.7, -2.6))
    m.beam("dark", (gx, 35.0, 7.4), (gx, 31.0, 7.4), 0.05)

    m.use("Services")
    # Cable mast behind the stand.
    m.box("pad_concrete", (-0.9, 0.9), (0.06, 0.8), (-10.9, -9.1), skip=("y-",))
    m.lattice("truss", (0.0, -10.0), 0.8, 24.0, 0.6, 0.45, 6, 0.16)
    for y in (13.0, 23.0):
        m.beam("truss_red", (0.0, y, -10.0), (0.0, y, -5.7), 0.3)
        m.beam("truss_red", (0.0, y + 1.6, -9.6), (0.0, y, -6.2), 0.1)
        m.pipe("dark", [(0.25, y - 0.1, -5.8), (0.25, y - 1.3, -7.6), (0.25, y - 1.0, -9.4)], 0.09)
    m.pipe("lagging", [(0.75, 0.9, -10.0), (0.6, 22.6, -10.0)], 0.12)
    # Propellant tanks in a bund, with pipes to the launch ring.
    for x0, x1, z0, z1 in ((8.8, 16.6, -13.7, -13.4), (8.8, 16.6, -7.3, -7.0), (8.8, 9.1, -13.4, -7.3),
                           (16.3, 16.6, -13.4, -7.3)):
        m.box("pad_concrete", (x0, x1), (0.06, 0.75), (z0, z1), skip=("y-",))
    for z in (-11.9, -8.8):
        axis = along_x(9.5, 1.85, z)
        m.lathe([(0.0, 0.0), (0.06, 0.45), (0.25, 0.85), (0.6, 1.15), (0.9, 1.25), (5.5, 1.25), (5.8, 1.15),
                 (6.15, 0.85), (6.34, 0.45), (6.4, 0.0)], 20, axis, "tank_skin", skin=(0.0, 6.4), smooth=True)
        for x in (10.9, 14.5):
            m.box("pad_concrete", (x - 0.25, x + 0.25), (0.06, 1.0), (z - 1.0, z + 1.0), skip=("y-",))
        m.box("grating", (10.6, 14.8), (3.12, 3.2), (z - 0.4, z + 0.4))
        for side in (-0.4, 0.4):
            m.beam("hazard", (10.6, 4.1, z + side), (14.8, 4.1, z + side), 0.06)
            for x in (10.6, 12.7, 14.8):
                m.beam("hazard", (x, 3.1, z + side), (x, 4.1, z + side), 0.06)
        m.pipe("steel", [(12.7, 3.2, z), (12.7, 3.7, z)], 0.16, 8)
        m.pipe("lagging", [(9.45, 1.0, z), (8.5, 1.0, z), (8.5, 1.0, -7.6), (7.4, 1.75, -7.6), (6.0, 1.75, -4.6)],
               0.15)
    m.beam("hazard", (15.9, 0.1, -10.65), (15.9, 3.2, -10.65), 0.07)
    m.beam("hazard", (15.4, 0.1, -10.65), (15.4, 3.2, -10.65), 0.07)
    m.box("grating", (15.2, 16.1), (3.12, 3.2), (-11.5, -8.4))
    # Firing room: thick walls, windows toward the stand.
    m.box("pad_concrete", (12.4, 16.6), (0.06, 3.4), (6.6, 12.4), skip=("y-",), sides={"y+": "roof"})
    m.box("pad_concrete", (12.2, 16.8), (3.4, 3.75), (6.4, 12.6), sides={"y+": "roof"})
    m.box("window", (12.32, 12.4), (1.3, 2.7), (7.1, 10.1), skip=("x+",))
    m.box("window", (13.1, 15.9), (1.3, 2.7), (6.52, 6.6), skip=("z+",))
    m.box("gate", (12.3, 12.4), (0.06, 2.3), (10.7, 11.8), skip=("x+", "y-"))
    for z in (8.0, 10.6):
        m.box("steel", (13.6, 14.8), (3.75, 4.35), (z - 0.5, z + 0.5), skip=("y-",))
    m.pipe("steel", [(16.2, 3.7, 12.0), (16.2, 8.2, 12.0)], 0.06, 5)
    m.beam("steel", (15.6, 7.4, 12.0), (16.8, 7.4, 12.0), 0.06)
    for x, z in FLOODLIGHTS:
        floodlight(m, x, z, 8.0)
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
    rocket(m, standing(0.0, 6.0, 0.0), core=20, booster=12, nozzle=6, detail=False)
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
    "vehicles/kosm_zarya_k1": ("main.nmf", rocket_vehicle, 10000),
    **{f"vehicles/{name}": ("main.nmf", lambda name=name: part_model(name), 3500) for name in PARTS},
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
BRIGHTNESS = {"concrete": 0.55, "asphalt": 0.75, "scorch": 0.75, "steel": 0.75, "cladding": 0.75, "hull": 0.75,
              "pad_concrete": 0.6, "burnt": 0.75, "zarya_core": 0.75, "zarya_booster": 0.75, "tank_skin": 0.75}


def material_file(used: list[str], *, vehicle: bool = False, night: bool = False) -> str:
    """Materials in mesh order. ``night`` is the variant the game uses after dark."""
    blocks = []
    for name in used:
        shiny = "0.600000" if name in {"glass", "hull", "red", *textures.SHINY} else "0.150000"
        tint = " ".join([f"{BRIGHTNESS.get(name, 0.85):.6f}"] * 3)
        second, bump = "$TEXTURE 1 blankspecular.dds", "$TEXTURE 2 blankbump.dds"
        if name in textures.NAMES:
            bump = f"$TEXTURE_MTL 2 {name}_n.dds"
            if vehicle and name in textures.SHINY:
                second = f"$TEXTURE_MTL 1 {name}_s.dds"
            if night and name in textures.GLOWING:
                second = f"$TEXTURE_MTL 1 {name}_e.dds"
        blocks.append(f"""$SUBMATERIAL {name}
$TEXTURE_MTL 0 {name}.dds
{second}
{bump}

$DIFFUSECOLOR {tint} 1.000000
$SPECULARCOLOR {shiny} {shiny} {shiny} 1.000000
$AMBIENTCOLOR {tint} 1.000000

$SPECULARPOWER 8.000000
""")
    return "\n".join(blocks) + "\n$END\n"


def material_files(relative: str, used: list[str]) -> dict[str, str]:
    """File name -> content for one asset."""
    files = {"material.mtl": material_file(used, vehicle=relative.startswith("vehicles/"))}
    if relative.startswith("buildings/") and set(used) & set(textures.GLOWING):
        files["material_e.mtl"] = material_file(used, night=True)
    return files


def make_texture(job: tuple[str, str, str]) -> None:
    """Write one texture with all its maps, plus a PNG for previews, into a folder."""
    name, folder, magick = job
    if name in textures.NAMES:
        textures.write(name, Path(folder), magick)
        return
    source = write_texture(name, Path(folder))
    subprocess.run([magick, str(source), "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=8",
                    str(source.with_suffix(".dds"))], check=True)
    subprocess.run([magick, str(source), str(source.with_suffix(".png"))], check=True)


def build(preview: Path | None) -> None:
    magick = shutil.which("magick")
    if not magick:
        raise SystemExit("ImageMagick 'magick' is required to encode DDS textures")
    needed: dict[str, list[str]] = {}
    for relative, (mesh_name, builder, budget) in ASSETS.items():
        target = WORKSHOP / relative
        target.mkdir(parents=True, exist_ok=True)
        model = builder()
        triangles = model.triangles()
        if triangles > budget:
            raise SystemExit(f"{relative}: {triangles} triangles exceed the budget of {budget}")
        used = needed[relative] = model.write_nmf(target / mesh_name)
        for file, content in material_files(relative, used).items():
            (target / file).write_text(content, encoding="utf-8")
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            model.write_obj(preview / f"{Path(relative).name}.obj")
        print(f"{relative}: {triangles}/{budget} triangles, {len(used)} materials")
    with tempfile.TemporaryDirectory() as temporary:
        names = sorted({name for used in needed.values() for name in used})
        with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            list(pool.map(make_texture, [(name, temporary, magick) for name in names]))
        for relative in needed:
            target = WORKSHOP / relative
            wanted = {line.split()[-1] for file in target.glob("material*.mtl")
                      for line in file.read_text(encoding="utf-8").splitlines() if line.startswith("$TEXTURE_MTL")}
            for old in target.glob("*.dds"):
                if old.name not in wanted and re.sub(r"_[nse]$", "", old.stem) in TILES:
                    old.unlink()
            for file in wanted:
                shutil.copyfile(Path(temporary) / file, target / file)
        if preview:
            for picture in Path(temporary).glob("*.png"):
                shutil.copyfile(picture, preview / picture.name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="folder for OBJ and PNG previews")
    build(parser.parse_args().preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
