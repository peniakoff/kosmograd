from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools import validate_workshop as validator


class ReleaseValidationTests(unittest.TestCase):
    """A small, complete release tree that each test breaks in one place."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workshop = Path(temp.name)
        self.hall = self._object("buildings/hall", "building.ini", "model.nmf")
        (self.hall / "renderconfig.ini").write_text("$TYPE_WORKSHOP\n\nEND\n", encoding="utf-8")
        (self.hall / "imagegui.png").write_bytes(b"png")
        self._object("vehicles/rocket", "script.ini", "main.nmf")
        (self.workshop / "release.json").write_text(json.dumps({"objects": {
            "hall": {"kind": "building", "source": "buildings/hall"},
            "rocket": {"kind": "vehicle", "source": "vehicles/rocket"},
        }}), encoding="utf-8")
        self._item("buildings", "$OBJECT_BUILDING hall")
        self._item("vehicles", "$OBJECT_VEHICLE rocket")

    def _object(self, relative: str, ini: str, mesh: str) -> Path:
        folder = self.workshop / relative
        folder.mkdir(parents=True)
        (folder / ini).write_text('$NAME_STR "X"\n\nend\n', encoding="utf-8")
        (folder / mesh).write_bytes(b"mesh")
        (folder / "material.mtl").write_text("$SUBMATERIAL a\n$TEXTURE_MTL 0 a.dds\n$END\n", encoding="utf-8")
        (folder / "a.dds").write_bytes(b"dds")
        return folder

    def _item(self, name: str, objects: str) -> None:
        folder = self.workshop / "items" / name
        folder.mkdir(parents=True)
        (folder / "workshopconfig.ini").write_text(
            f'$ITEM_NAME "{name}"\n$VISIBILITY 0\n{objects}\n\n$END\n', encoding="utf-8")
        (folder / "previewimage.png").write_bytes(b"png")
        for language in ("en", "pl"):
            (folder / f"description.{language}.txt").write_text("Text", encoding="utf-8")

    def _errors(self) -> str:
        return "\n".join(validator.validate(self.workshop))

    def test_complete_release_passes(self) -> None:
        self.assertEqual(self._errors(), "")

    def test_missing_texture(self) -> None:
        (self.hall / "a.dds").unlink()
        self.assertIn("missing texture a.dds", self._errors())

    def test_object_not_in_any_item(self) -> None:
        config = self.workshop / "items/vehicles/workshopconfig.ini"
        config.write_text('$ITEM_NAME "v"\n$VISIBILITY 0\n\n$END\n', encoding="utf-8")
        self.assertIn("rocket is in no Workshop item", self._errors())

    def test_unknown_object_in_item(self) -> None:
        config = self.workshop / "items/vehicles/workshopconfig.ini"
        config.write_text(config.read_text(encoding="utf-8").replace(
            "$END", "$OBJECT_VEHICLE ghost\n$END"), encoding="utf-8")
        self.assertIn("ghost is not in release.json", self._errors())

    def test_steam_identifiers_are_rejected(self) -> None:
        config = self.workshop / "items/vehicles/workshopconfig.ini"
        config.write_text("$ITEM_ID 123\n" + config.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertIn("Steam identifier", self._errors())

    def test_public_visibility_is_rejected(self) -> None:
        config = self.workshop / "items/vehicles/workshopconfig.ini"
        config.write_text(config.read_text(encoding="utf-8").replace(
            "$VISIBILITY 0", "$VISIBILITY 2"), encoding="utf-8")
        self.assertIn("$VISIBILITY 0", self._errors())

    def test_oversized_preview(self) -> None:
        (self.workshop / "items/vehicles/previewimage.png").write_bytes(b"0" * (validator.PREVIEW_LIMIT + 1))
        self.assertIn("larger than", self._errors())

    def test_placeholder_and_format(self) -> None:
        (self.hall / "building.ini").write_text('# note\n$NAME_STR "TODO"\n', encoding="utf-8")
        errors = self._errors()
        self.assertIn("placeholder marker", errors)
        self.assertIn("'#' is not a comment", errors)
        self.assertIn("must close with end", errors)

    def test_blocker_file(self) -> None:
        (self.workshop / validator.BLOCKER).write_text("x", encoding="utf-8")
        self.assertIn("still blocks release", self._errors())


if __name__ == "__main__":
    unittest.main()
