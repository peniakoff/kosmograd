from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from tools import build_assets, meshkit


class MeshKitTests(unittest.TestCase):
    def test_box_faces_point_outward(self) -> None:
        model = meshkit.Model({"steel": 1.0})
        model.use("Main")
        model.box("steel", (-1, 1), (-1, 1), (-1, 1))
        self.assertEqual(model.triangles(), 12)
        for corners in model.nodes["Main"]["steel"]:
            centre = [sum(c[0][k] for c in corners) / 3 for k in range(3)]
            normal = corners[0][1]
            self.assertGreater(sum(a * b for a, b in zip(centre, normal)), 0)

    def test_unknown_material_is_rejected(self) -> None:
        model = meshkit.Model({"steel": 1.0})
        model.use("Main")
        with self.assertRaises(KeyError):
            model.box("gold", (0, 1), (0, 1), (0, 1))

    def test_mirrored_lathe_is_rejected(self) -> None:
        """A mirrored placement turns the solid inside out: the game then shows its far wall."""
        model = meshkit.Model({"steel": 1.0})
        model.use("Main")
        profile = [(0.0, 0.0), (0.0, 1.0), (2.0, 1.0), (2.0, 0.0)]
        with self.assertRaises(ValueError):
            model.lathe(profile, 8, lambda a, b, h: (h, a, b), "steel")

    def test_lying_lathe_faces_point_outward(self) -> None:
        model = meshkit.Model({"steel": 1.0})
        model.use("Main")
        profile = [(-1.0, 0.0), (-1.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        model.lathe(profile, 8, build_assets.along_x(0.0, 0.0, 0.0), "steel")
        for corners in model.nodes["Main"]["steel"]:
            a, b, c = (corner[0] for corner in corners)
            u, v = ([q[k] - a[k] for k in range(3)] for q in (b, c))
            face = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            self.assertGreater(sum(n * p for n, p in zip(face, a)), 0)

    def test_nmf_lists_only_used_materials(self) -> None:
        model = meshkit.Model({"steel": 1.0, "glass": 1.0})
        model.use("Main")
        model.box("glass", (0, 1), (0, 1), (0, 1))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.nmf"
            self.assertEqual(model.write_nmf(path), ["glass"])
            data = path.read_bytes()
        self.assertEqual(struct.unpack_from("<3I", data, 8), (1, 1, len(data)))


class ReleaseAssetTests(unittest.TestCase):
    def test_every_asset_is_within_budget_and_matches_the_repository(self) -> None:
        for relative, (mesh, builder, budget) in build_assets.ASSETS.items():
            with self.subTest(relative), tempfile.TemporaryDirectory() as folder:
                model = builder()
                self.assertLessEqual(model.triangles(), budget)
                target = build_assets.WORKSHOP / relative
                used = model.write_nmf(Path(folder) / mesh)
                self.assertEqual(len((Path(folder) / mesh).read_bytes()), len((target / mesh).read_bytes()))
                for file, content in build_assets.material_files(relative, used).items():
                    text = (target / file).read_text(encoding="utf-8")
                    self.assertEqual(text, content)
                    for line in text.splitlines():
                        if line.startswith("$TEXTURE_MTL"):
                            self.assertTrue((target / line.split()[-1]).is_file(), line)

    def test_construction_nodes_exist_in_the_mesh(self) -> None:
        for relative, (_, builder, _) in build_assets.ASSETS.items():
            ini = build_assets.WORKSHOP / relative / "building.ini"
            if not ini.is_file():
                continue
            nodes = set(builder().nodes)
            for line in ini.read_text(encoding="utf-8").splitlines():
                if line.startswith("$COST_WORK_BUILDING_NODE "):
                    with self.subTest(relative, line=line):
                        self.assertIn(line.split()[1], nodes)


if __name__ == "__main__":
    unittest.main()
