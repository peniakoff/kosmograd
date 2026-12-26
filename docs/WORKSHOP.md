# Workshop publish

## Current status

The mod is two items, because one item holds either buildings or vehicles:

| Item | Source |
|---|---|
| Kosmograd: Sputnik - Buildings | `workshop/items/buildings/`, `workshop/buildings/` |
| Kosmograd: Sputnik - Rocket | `workshop/items/vehicles/`, `workshop/vehicles/` |

Players need both. `workshop/release.json` lists what ships. Other folders in `workshop/` are unused concepts.

## Create the private WIP items (once)

1. Game → Workshop → Your items (WIP) → plus.
2. Make one building item and one vehicle item with the names above.
3. Preview: `workshop/items/<item>/previewimage.png`, 512×512, at most 1 MB.
4. Description: paste `description.en.txt`. `description.pl.txt` is the Polish version.
5. Accept Steam workshop agreement in a browser if this is the first item (silent fail otherwise).
6. Close game. Open `SovietRepublic/media_soviet/workshop_wip/<ITEM_ID>/`.
7. Stage both items with `tools/p0_harness.py`, see [tools/sync_to_wip.md](../tools/sync_to_wip.md).
8. Keep `$ITEM_ID` and `$OWNER_ID` in the live WIP folder, not in git.

## Preview image

Both are screenshots of the mod in the game. No spacecraft photos.

## Description rules

- Feature list for **what actually loads**.
- Grey-box limitations stated plainly in private and closed-test instructions.
- Tested game version pinned at the top.
- Load order: no vanilla edits; should not care. If it does, that is a bug.
- EN and PL. RU strings should ship only after review by a speaker.

## Visibility

`$VISIBILITY 0` = private. Keep P0/P1 private and P2 in a closed beta. Public visibility starts only after representative art, three external test completions and an honest feature description.

## Release checklist (P6)

- [ ] Five screenshots: district, pad close-up, VAB, the exact verified endpoint, and logistics overview
- [ ] Short trailer if you have the footage; skip rather than fake
- [ ] Changelog
- [ ] Name search (NAMING.md banned list + "Kosmograd" clash)
- [ ] Semver: breaking saves only on major, bold in changelog
- [ ] Matrix in TESTING.md green
- [ ] `python tools/validate_workshop.py` passes

## Updating

Change files in git, validate, stage, test in the game, then upload. Do not edit only in the numbered folder.
