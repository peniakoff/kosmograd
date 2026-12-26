# Contributing

This is a small, opinionated catalog. New content follows the P0 decision gate and current roadmap; it does not turn unverified behavior into a feature by repetition.

## Add or change an asset

1. Edit `docs/ASSETS.md` first (footprint, tokens, sockets, tris). That commit can stand alone.
2. Add the model to `tools/build_assets.py` and run it. Render the menu icon with `blender/scripts/render_icons.py`.
3. Write `workshop/.../building.ini` or `script.ini` from the matching vanilla type.
4. Add the object to `workshop/release.json` and to the `workshopconfig.ini` of its item in `workshop/items/` only when it ships.
5. Line in `CHANGELOG.md` under Unreleased.
6. Run `python tools/validate_workshop.py --drafts`, `python tools/validate_workshop.py` and the relevant rows of `docs/TESTING.md`.
7. Update `docs/PROVENANCE.md` for any non-trivial external or AI-assisted source material.

Legacy P3 prototype folders already in `workshop/` are a design catalog, not shipped scope. They are not listed in `workshop/release.json`, so they are not part of either item.

## Ini edits

Copy from the named vanilla object in the pinned game build. Record the source path. No REJECTED tokens. No spaces outside quotes. Track separately whether a token is documented, valid in this context and verified in game.

## Art

Budgets in ASSETS.md are ceilings. Shared atlas. No interiors. No static rocket on the pad stand.

## Language

Docs are English. In-game `$NAME_STR` English until the public-release localization pass.

## Release readiness

A release needs a clean `python tools/validate_workshop.py`, a clean `log.html` and the loop from `docs/TESTING.md` played in the game. Prototype ini files may contain explanatory comments; a release candidate may not contain placeholder instructions.
