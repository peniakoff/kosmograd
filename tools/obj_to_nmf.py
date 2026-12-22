#!/usr/bin/env python3
"""Convert a triangulated OBJ into a WR:SR ``B3DMH`` mesh (.nmf).

The layout was derived by reading vanilla meshes; it is not an official format
description. ModelViewer remains the reference path: open every converted mesh
there before trusting it in game.

    python tools/obj_to_nmf.py main.obj main.nmf --material body
    python tools/obj_to_nmf.py model.obj model.nmf --mirror-x   # buildings
"""

from __future__ import annotations

import argparse
import math
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path


MAGIC = b"B3DMH\x0010"
ATTRIBUTES = 0x40139
MAX_VERTICES = 65535
NAME_BYTES = 64
IDENTITY = (1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0)

Vec = tuple[float, ...]


class MeshError(ValueError):
    """The mesh cannot be represented safely."""


@dataclass
class Mesh:
    name: str
    vertices: list[tuple[Vec, Vec, Vec]] = field(default_factory=list)  # pos, normal, uv
    indices: list[int] = field(default_factory=list)
    submeshes: list[tuple[int, int, int]] = field(default_factory=list)  # start, count, material


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(a: Vec) -> Vec:
    length = math.sqrt(_dot(a, a))
    return (a[0] / length, a[1] / length, a[2] / length) if length > 1e-12 else (0.0, 0.0, 0.0)


def _area2(a: Vec, b: Vec, c: Vec) -> float:
    normal = _cross(_sub(b, a), _sub(c, a))
    return _dot(normal, normal)


def _name(value: str) -> bytes:
    raw = value.encode("ascii", "strict")
    if not raw or len(raw) >= NAME_BYTES:
        raise MeshError(f"name must be 1-{NAME_BYTES - 1} ASCII characters: {value!r}")
    return raw.ljust(NAME_BYTES, b"\0")


def read_obj(
    path: Path, *, material: str | None = None, mirror_x: bool = False
) -> tuple[list[Mesh], list[str]]:
    """Read one mesh per ``o`` record. ``material`` overrides ``usemtl`` names."""
    positions: list[Vec] = []
    normals: list[Vec] = []
    uvs: list[Vec] = []
    materials: list[str] = [material] if material else []
    groups: list[tuple[str, dict[int, list[list[tuple[int, int, int]]]]]] = []
    current = 0
    sign = -1.0 if mirror_x else 1.0

    def material_index(name: str) -> int:
        if material:
            return 0
        if name not in materials:
            materials.append(name)
        return materials.index(name)

    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        parts = line.split()
        if not parts:
            continue
        key, values = parts[0], parts[1:]
        if key == "v":
            x, y, z = map(float, values[:3])
            positions.append((sign * x, y, z))
        elif key == "vn":
            x, y, z = map(float, values[:3])
            normals.append((sign * x, y, z))
        elif key == "vt":
            uvs.append((float(values[0]), 1.0 - float(values[1])))
        elif key == "o":
            groups.append((" ".join(values), {}))
        elif key == "usemtl":
            current = material_index(values[0])
        elif key == "f":
            if len(values) != 3:
                raise MeshError(f"{path}:{number}: face is not a triangle")
            face = []
            for corner in values:
                refs = corner.split("/")
                if len(refs) != 3 or not all(refs):
                    raise MeshError(f"{path}:{number}: face needs position/uv/normal")
                pools = (positions, uvs, normals)
                resolved = tuple(
                    int(ref) - 1 if int(ref) > 0 else len(pool) + int(ref)
                    for ref, pool in zip(refs, pools)
                )
                face.append(resolved)
            if mirror_x:
                face.reverse()
            if not groups:
                groups.append((path.stem, {}))
            groups[-1][1].setdefault(current, []).append(face)

    if not materials:
        materials.append("material")
    meshes: list[Mesh] = []
    for name, by_material in groups:
        if not by_material:
            continue
        mesh = Mesh(name)
        lookup: dict[tuple[int, int, int], int] = {}
        for index in sorted(by_material):
            start = len(mesh.indices)
            for face in by_material[index]:
                a, b, c = (positions[corner[0]] for corner in face)
                if _area2(a, b, c) < 1e-16:
                    continue  # a zero-area triangle has no usable collision plane
                for corner in face:
                    if corner not in lookup:
                        lookup[corner] = len(mesh.vertices)
                        p, t, n = corner
                        mesh.vertices.append((positions[p], normals[n], uvs[t]))
                    mesh.indices.append(lookup[corner])
            mesh.submeshes.append((start, len(mesh.indices) - start, index))
        if not mesh.indices:
            continue
        if len(mesh.vertices) > MAX_VERTICES:
            raise MeshError(f"{name}: {len(mesh.vertices)} vertices exceed {MAX_VERTICES}")
        meshes.append(mesh)
    if not meshes:
        raise MeshError(f"no triangles in {path}")
    return meshes, materials


def _tangents(mesh: Mesh) -> tuple[list[Vec], list[Vec]]:
    tangents = [[0.0, 0.0, 0.0] for _ in mesh.vertices]
    bitangents = [[0.0, 0.0, 0.0] for _ in mesh.vertices]
    for i in range(0, len(mesh.indices), 3):
        corner = mesh.indices[i : i + 3]
        (p0, _, t0), (p1, _, t1), (p2, _, t2) = (mesh.vertices[k] for k in corner)
        e1, e2 = _sub(p1, p0), _sub(p2, p0)
        u1, v1, u2, v2 = t1[0] - t0[0], t1[1] - t0[1], t2[0] - t0[0], t2[1] - t0[1]
        det = u1 * v2 - u2 * v1
        if abs(det) < 1e-12:
            continue
        # Vanilla bitangents point against the stored (top-down) V axis.
        for k in range(3):
            along_u = (e1[k] * v2 - e2[k] * v1) / det
            along_v = (e2[k] * u1 - e1[k] * u2) / det
            for vertex in corner:
                tangents[vertex][k] += along_u
                bitangents[vertex][k] -= along_v
    out_t: list[Vec] = []
    out_b: list[Vec] = []
    for (_, normal, _), t, b in zip(mesh.vertices, tangents, bitangents):
        projected = _sub(tuple(t), tuple(_dot(normal, tuple(t)) * c for c in normal))
        tangent = _unit(projected)
        if tangent == (0.0, 0.0, 0.0):
            axis = (1.0, 0.0, 0.0) if abs(normal[0]) < 0.9 else (0.0, 1.0, 0.0)
            tangent = _unit(_cross(axis, normal))
        bitangent = _unit(_cross(normal, tangent))
        if _dot(bitangent, tuple(b)) < 0:
            bitangent = (-bitangent[0], -bitangent[1], -bitangent[2])
        out_t.append(tangent)
        out_b.append(bitangent)
    return out_t, out_b


def _bounds(points: list[Vec]) -> Vec:
    return tuple(f(p[k] for p in points) for f in (min, max) for k in range(3))


def _encode(mesh: Mesh) -> bytes:
    nv, ni = len(mesh.vertices), len(mesh.indices)
    tangents, bitangents = _tangents(mesh)
    positions = [v[0] for v in mesh.vertices]
    body = bytearray()
    body += struct.pack("<6I", nv, ni, len(mesh.submeshes), 0, ATTRIBUTES, 0)
    body += struct.pack(f"<{ni}H", *mesh.indices)
    for stream in (positions, [v[1] for v in mesh.vertices], tangents, bitangents):
        for value in stream:
            body += struct.pack("<3f", *value)
    for _, _, uv in mesh.vertices:
        body += struct.pack("<2f", *uv)
    planes, boxes = bytearray(), bytearray()
    for i in range(0, ni, 3):
        a, b, c = (positions[k] for k in mesh.indices[i : i + 3])
        n = _unit(_cross(_sub(b, a), _sub(c, a)))
        inward = (-n[0], -n[1], -n[2])
        planes += struct.pack("<4f", *inward, -_dot(inward, a))
        boxes += struct.pack("<6f", *_bounds([a, b, c]))
    body += planes + boxes
    for submesh in mesh.submeshes:
        body += struct.pack("<3I", *submesh)

    header = _name(mesh.name) + struct.pack("<I", 0xFFFF)
    header += struct.pack("<32f", *IDENTITY, *IDENTITY)
    header += struct.pack("<6f", *_bounds(positions))
    size = 8 + len(header) + 8 + len(body)
    # The LOD size counts from its own field to the end of the object.
    return struct.pack("<2I", 0, size) + header + struct.pack("<2I", 1, len(body) + 4) + bytes(body)


def write_nmf(meshes: list[Mesh], materials: list[str]) -> bytes:
    objects = b"".join(_encode(mesh) for mesh in meshes)
    names = b"".join(_name(material) for material in materials)
    size = 20 + len(names) + len(objects)
    return MAGIC + struct.pack("<3I", len(materials), len(meshes), size) + names + objects


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--material", help="single material name for the whole mesh")
    parser.add_argument("--mirror-x", action="store_true", help="mirror X (buildings)")
    args = parser.parse_args()
    try:
        meshes, materials = read_obj(args.source, material=args.material, mirror_x=args.mirror_x)
        data = write_nmf(meshes, materials)
    except (MeshError, OSError, UnicodeEncodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    args.target.write_bytes(data)
    triangles = sum(len(mesh.indices) for mesh in meshes) // 3
    print(f"{args.target}: {len(meshes)} objects, {triangles} triangles, materials {materials}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
