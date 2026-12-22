#!/usr/bin/env python3
"""Turn the P0 OBJ files into installable NMF, material and texture files.

Needs no Blender or ModelViewer. ImageMagick is used only for objects that do
not have a texture yet.

    python experiments/p0/build_meshes.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


P0 = Path(__file__).resolve().parent
sys.path.insert(0, str(P0.parents[1]))

from tools import obj_to_nmf  # noqa: E402

MATERIAL = "p0"
MTL = f"""$SUBMATERIAL {MATERIAL}
$TEXTURE_MTL 0 diffuse.dds
$TEXTURE 1 blankspecular.dds
$TEXTURE 2 blankbump.dds

$DIFFUSECOLOR 0.800000 0.800000 0.800000 1.000000
$SPECULARCOLOR 1.000000 1.000000 1.000000 1.000000
$AMBIENTCOLOR 0.800000 0.800000 0.800000 1.000000

$SPECULARPOWER 2.000000

$END
"""
# Distinct colours let one game session tell the rocket variants apart.
COLORS = {
    "p0_heli_plain": "#C9C4B8",
    "p0_heli_canbe": "#3F6FA8",
    "p0_heli_mustbe": "#B03A2E",
    "p0_launch": "#B7B3A8",
}


def build_textures() -> None:
    missing = {k: v for k, v in COLORS.items() if not (P0 / "assets" / k / "diffuse.dds").is_file()}
    if not missing:
        return
    magick = shutil.which("magick")
    if not magick:
        raise SystemExit("ImageMagick 'magick' is required to encode DXT1 DDS")
    for object_id, color in missing.items():
        target = P0 / "assets" / object_id / "diffuse.dds"
        subprocess.run(
            [magick, "-size", "256x256", f"xc:{color}", "-define", "dds:compression=dxt1", str(target)],
            check=True,
        )
    icon = P0 / "assets" / "p0_launch" / "imagegui.png"
    if not icon.is_file():
        shutil.copyfile(P0 / "assets" / "p0_pad" / "imagegui.png", icon)


def main() -> int:
    manifest = json.loads((P0 / "manifest.json").read_text(encoding="utf-8"))
    build_textures()
    for object_id, spec in manifest["objects"].items():
        building = spec["kind"] == "building"
        stem = "model" if building else "main"
        source = P0 / spec.get("mesh", f"generated/{object_id}/{stem}.obj")
        target = P0 / spec["source"]
        # Buildings appear mirrored in game, vehicles do not (community guide;
        # P0A's asymmetric shed is the check).
        meshes, names = obj_to_nmf.read_obj(source, material=MATERIAL, mirror_x=building)
        (target / f"{stem}.nmf").write_bytes(obj_to_nmf.write_nmf(meshes, names))
        (target / "material.mtl").write_text(MTL, encoding="utf-8", newline="\n")
        print(f"{object_id}: {sum(len(m.indices) for m in meshes) // 3} triangles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
