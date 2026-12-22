from __future__ import annotations

import os
import struct
import tempfile
import unittest
from pathlib import Path

from tools import obj_to_nmf as nmf


# One quad facing +Z, asymmetric in X so a mirror is detectable.
QUAD = """o Panel
v 0 0 0
v 2 0 0
v 2 1 0
v 0 1 0
vt 0 0
vt 1 0
vt 1 1
vt 0 1
vn 0 0 1
usemtl body
f 1/1/1 2/2/1 3/3/1
f 1/1/1 3/3/1 4/4/1
"""


class ObjToNmfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.obj = Path(self.temp.name) / "mesh.obj"
        self.obj.write_text(QUAD, encoding="utf-8")

    def _planes(self, data: bytes, materials: int = 1) -> tuple[float, ...]:
        base = 20 + 64 * materials
        nv, ni = struct.unpack_from("<2I", data, base + 236)
        return struct.unpack_from("<4f", data, base + 260 + 2 * ni + 56 * nv)

    def test_header_sizes_and_submesh(self) -> None:
        data = nmf.write_nmf(*nmf.read_obj(self.obj))
        self.assertEqual(data[:8], b"B3DMH\x0010")
        self.assertEqual(struct.unpack_from("<3I", data, 8), (1, 1, len(data)))
        self.assertEqual(data[20:84].rstrip(b"\0"), b"body")
        self.assertEqual(struct.unpack_from("<2I", data, 84), (0, len(data) - 84))
        self.assertEqual(struct.unpack_from("<2I", data, 84 + 228), (1, len(data) - 84 - 232))
        self.assertEqual(struct.unpack_from("<6I", data, 84 + 236), (4, 6, 1, 0, 0x40139, 0))
        self.assertEqual(struct.unpack_from("<6f", data, 84 + 204), (0, 0, 0, 2, 1, 0))
        self.assertEqual(struct.unpack("<3I", data[-12:]), (0, 6, 0))
        self.assertEqual(self._planes(data)[:3], (0, 0, -1))

    def test_v_is_stored_top_down(self) -> None:
        (mesh,), _ = nmf.read_obj(self.obj)
        self.assertEqual(mesh.vertices[0][2], (0.0, 1.0))

    def test_mirror_x_moves_geometry_and_keeps_the_face_outward(self) -> None:
        meshes, materials = nmf.read_obj(self.obj, mirror_x=True)
        data = nmf.write_nmf(meshes, materials)
        self.assertEqual(struct.unpack_from("<6f", data, 84 + 204), (-2, 0, 0, 0, 1, 0))
        self.assertEqual(self._planes(data)[:3], (0, 0, -1))

    def test_material_override(self) -> None:
        _, materials = nmf.read_obj(self.obj, material="p0")
        self.assertEqual(materials, ["p0"])

    def test_rejects_quads(self) -> None:
        self.obj.write_text(QUAD + "f 1/1/1 2/2/1 3/3/1 4/4/1\n", encoding="utf-8")
        with self.assertRaisesRegex(nmf.MeshError, "not a triangle"):
            nmf.read_obj(self.obj)

    @unittest.skipUnless(os.environ.get("KOSMOGRAD_GAME_ROOT"), "needs a local game install")
    def test_reproduces_a_vanilla_mesh(self) -> None:
        root = Path(os.environ["KOSMOGRAD_GAME_ROOT"]) / "media_soviet"
        for relative in ("helicopters/mi10c/main.nmf", "helicopters/mi10c/screwcon.nmf"):
            with self.subTest(relative):
                data = (root / relative).read_bytes()
                materials = struct.unpack_from("<I", data, 8)[0]
                names = [
                    data[20 + 64 * i : 84 + 64 * i].split(b"\0")[0].decode() for i in range(materials)
                ]
                base = 20 + 64 * materials
                mesh = nmf.Mesh(data[base + 8 : base + 72].split(b"\0")[0].decode())
                nv, ni, ns = struct.unpack_from("<3I", data, base + 236)
                at = base + 260
                mesh.indices = list(struct.unpack_from(f"<{ni}H", data, at))
                at += 2 * ni
                read = lambda offset, count, i: struct.unpack_from(f"<{count}f", data, at + offset * nv + 4 * count * i)
                mesh.vertices = [(read(0, 3, i), read(12, 3, i), read(48, 2, i)) for i in range(nv)]
                mesh.submeshes = [
                    struct.unpack_from("<3I", data, len(data) - 12 * (ns - i)) for i in range(ns)
                ]
                built = nmf.write_nmf([mesh], names)
                self.assertEqual(len(built), len(data))
                self.assertEqual(built[: base + 76], data[: base + 76])
                # Everything up to the normals, then UVs, must be byte-identical.
                self.assertEqual(built[base + 228 : at + 24 * nv], data[base + 228 : at + 24 * nv])
                self.assertEqual(built[at + 48 * nv : at + 56 * nv], data[at + 48 * nv : at + 56 * nv])
                self.assertEqual(built[-12 * ns :], data[-12 * ns :])


if __name__ == "__main__":
    unittest.main()
