# tools

Helpers that do not ship in the Workshop item.

- `sync_to_wip.md` — copy `workshop/` into Steam's numbered folder without clobbering IDs.
- `build_assets.py` — generates every release mesh, texture and material from code. `--preview DIR` writes preview files instead. Uses `meshkit.py` and, for the detailed pad and rocket textures, `textures.py`.
- `obj_to_nmf.py` — converts an OBJ mesh to the game's NMF format.
- `p0_harness.py` — copies a build into Steam's private item folders (`stage`) and checks the result (`verify`).
- `validate_workshop.py` — checks the two release items listed in `workshop/release.json`. `--drafts` checks only the syntax of all ini files.

Menu icons come from `blender/scripts/render_icons.py`.
