#!/usr/bin/env python3
"""Static completeness checks for the Kosmograd Workshop release.

``workshop/release.json`` lists the shipped objects and ``workshop/items/``
holds one folder per Workshop item. Release mode checks that every object is
complete and belongs to exactly one item. ``--drafts`` checks only the syntax
of all ini files, including concepts that are not shipped.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSHOP = ROOT / "workshop"
BLOCKER = "NOT_INSTALLABLE_YET.md"
PREVIEW_LIMIT = 1024 * 1024

OBJECT_RE = re.compile(r"^\$OBJECT_(BUILDING|VEHICLE)\s+(\S+)\s*$")
STEAM_ID_RE = re.compile(r"^\$(ITEM_ID|OWNER_ID)\b", re.MULTILINE)
TEXTURE_RE = re.compile(r"^\$TEXTURE_MTL\s+\d+\s+(\S+)", re.MULTILINE)
PLACEHOLDER_RE = re.compile(
    r"\bCOPY\b[^\n]*\bvanilla\b|\bUNVERIFIED\b|<paste>|<ITEM_ID>|\bTODO\b|\bFIXME\b",
    re.IGNORECASE,
)
FILES = {
    "building": ("building.ini", "renderconfig.ini", "model.nmf", "material.mtl", "imagegui.png"),
    "vehicle": ("script.ini", "main.nmf", "material.mtl"),
}


def check_format(name: str, content: str) -> list[str]:
    """Rules every working Workshop item we inspected follows."""
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    code = [line for line in lines if not line.startswith(("//", "-"))]
    problems = [f"'#' is not a comment: {line}" for line in lines if line.startswith("#")]
    if name == "renderconfig.ini":
        if not code or code[0] != "$TYPE_WORKSHOP":
            problems.append("must start with $TYPE_WORKSHOP")
        if not code or code[-1] != "END":
            problems.append("must close with END")
    elif not code or code[-1].lower() != "end":
        problems.append("must close with end")
    if name == "building.ini":
        connections = [line for line in code if re.match(r"\$CONNECTION_\w+$", line)]
        through = [line == "$CONNECTION_RAIL_ALLOWPASS" for line in connections]
        if sum(through) % 2:
            problems.append("$CONNECTION_RAIL_ALLOWPASS must come in pairs")
        if through != sorted(through, reverse=True):
            problems.append("$CONNECTION_RAIL_ALLOWPASS must precede other connections")
    return problems


def check_ini(path: Path, workshop: Path) -> list[str]:
    label = path.relative_to(workshop.parent).as_posix()
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [f"not UTF-8: {label}"]
    return [f"{label}: {problem}" for problem in check_format(path.name, content)]


def validate_object(name: str, spec: dict, workshop: Path) -> list[str]:
    folder = workshop / spec["source"]
    errors = [f"missing {spec['source']}/{f}" for f in FILES[spec["kind"]] if not (folder / f).is_file()]
    for ini in sorted(folder.glob("*.ini")):
        errors += check_ini(ini, workshop)
        if PLACEHOLDER_RE.search(ini.read_text(encoding="utf-8", errors="replace")):
            errors.append(f"placeholder marker in {spec['source']}/{ini.name}")
    material = folder / "material.mtl"
    if material.is_file():
        for texture in TEXTURE_RE.findall(material.read_text(encoding="utf-8")):
            if not (folder / texture).is_file():
                errors.append(f"{name}: missing texture {texture}")
    return errors


def validate_item(folder: Path, objects: dict, owners: dict[str, str]) -> list[str]:
    label = f"items/{folder.name}"
    config = folder / "workshopconfig.ini"
    if not config.is_file():
        return [f"missing {label}/workshopconfig.ini"]
    text = config.read_text(encoding="utf-8")
    errors = []
    if STEAM_ID_RE.search(text):
        errors.append(f"{label}: Steam identifier must stay out of the repository")
    if not re.search(r"^\$VISIBILITY 0$", text, re.MULTILINE):
        errors.append(f"{label}: must keep $VISIBILITY 0; publishing is a manual step")
    if PLACEHOLDER_RE.search(text):
        errors.append(f"{label}: placeholder metadata")
    for line in text.splitlines():
        match = OBJECT_RE.match(line.strip())
        if not match:
            continue
        kind, name = match.group(1).lower(), match.group(2)
        if name not in objects:
            errors.append(f"{label}: {name} is not in release.json")
        elif objects[name]["kind"] != kind:
            errors.append(f"{label}: {name} is not a {kind}")
        elif name in owners:
            errors.append(f"{label}: {name} is already in items/{owners[name]}")
        else:
            owners[name] = folder.name
    for required in ("previewimage.png", "description.en.txt", "description.pl.txt"):
        if not (folder / required).is_file():
            errors.append(f"missing {label}/{required}")
    preview = folder / "previewimage.png"
    if preview.is_file() and preview.stat().st_size > PREVIEW_LIMIT:
        errors.append(f"{label}/previewimage.png is larger than {PREVIEW_LIMIT} bytes")
    return errors


def validate(workshop: Path = WORKSHOP) -> list[str]:
    objects = json.loads((workshop / "release.json").read_text(encoding="utf-8"))["objects"]
    errors: list[str] = []
    for name, spec in objects.items():
        errors += validate_object(name, spec, workshop)
    owners: dict[str, str] = {}
    for folder in sorted((workshop / "items").glob("*/")):
        errors += validate_item(folder, objects, owners)
    errors += [f"{name} is in no Workshop item" for name in objects if name not in owners]
    if (workshop / BLOCKER).exists():
        errors.append(f"{BLOCKER} still blocks release")
    return errors


def validate_drafts(workshop: Path = WORKSHOP) -> list[str]:
    errors: list[str] = []
    for pattern in ("buildings/*/*.ini", "vehicles/*/*.ini"):
        for path in sorted(workshop.glob(pattern)):
            errors += check_ini(path, workshop)
    experiments = workshop.parent / "experiments" / "p0"
    for pattern in ("assets/*/*.ini", "overlays/*/*/*.ini"):
        for path in sorted(experiments.glob(pattern)):
            errors += check_ini(path, workshop)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drafts", action="store_true", help="check ini syntax only, drafts included")
    mode = "draft" if parser.parse_args().drafts else "release"
    errors = validate_drafts() if mode == "draft" else validate()
    if errors:
        print(f"Workshop {mode} validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Workshop {mode} validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
