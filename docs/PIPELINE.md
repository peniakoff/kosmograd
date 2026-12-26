# Pipeline (idea → in-game)

End-to-end path for one asset. Same path for a shed and for the launch pad.

```text
ASSETS.md row
    → function in tools/build_assets.py (model.nmf or main.nmf, material.mtl, dds)
    → menu icon with blender/scripts/render_icons.py
    → building.ini or script.ini written from the matching vanilla type
    → workshop/release.json and workshop/items/<item>/workshopconfig.ini
    → python tools/validate_workshop.py
    → python tools/p0_harness.py stage, then verify
    → place it on a test map, run vehicles through it
    → git commit, changelog line
```

## P0 first asset

Do not start with the pad. Start with a disposable shed. The shed may live only in the WIP folder and never in git. The satellite factory is P3 content and should not become the pipeline test by accident.

## Vanilla copy rule

Before writing tokens, copy the entire `building.ini` / `script.ini` of a vanilla object of the **same `$TYPE`** from the game build pinned in `TESTING.md`. Record the source path in the spike note. Then:

1. Preserve a clean copy or diff for evidence, then change `$NAME_STR`.
2. Change worker counts and consumption numbers toward ASSETS.md.
3. Replace connection coordinates with the sheet, keeping token *kinds*.
4. Delete tokens you do not understand; do not invent replacements.

## Workshop config

Steam writes `$ITEM_ID`, `$OWNER_ID`, `$ITEM_TYPE` and `$TAGS` when you create a WIP item. They stay in the live folder. Our part of the file is `workshop/items/<item>/workshopconfig.ini`.

Buildings and vehicles are two items with flat paths, for example `$OBJECT_BUILDING kosm_launch_pad`. One item cannot hold both kinds.

The rocket script names its body as `{ITEM_ID}/kosm_zarya_k1_body`. The harness replaces `{ITEM_ID}` with the number of the vehicle item while staging.

## Files the game generates

Never commit: `*.bbox`, `*.fire`, `bbox.bin`, `preview.dds`, `preview_side.dds`.

First load after a new building may show it as unbuildable. Second load is the real test.

## Git

- Branch per asset or per phase, not per cube tweak if you are solo — but commit every in-game-verified step.
- `workshop/` is source. `workshop_wip/<id>/` is a deploy target.
- Changelog is part of the commit, not a release-day essay.
- Run `python tools/validate_workshop.py`. Add `--drafts` to check only ini syntax, unused concepts included.
