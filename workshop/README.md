# Kosmograd: Sputnik — Workshop contents

`release.json` lists the objects that ship and the files each one needs. `items/` holds one folder per Workshop item with its configuration, descriptions and preview image. `buildings/` and `vehicles/` hold the objects.

Folders that `release.json` does not list are unused concepts. They have no models and are never copied into the game.

Steam owns `$ITEM_ID` and `$OWNER_ID`. Keep them in the live folder, never in git.

```bash
python tools/validate_workshop.py            # the two release items are complete
python tools/validate_workshop.py --drafts   # ini syntax of everything
```

To put the mod into the game see [tools/sync_to_wip.md](../tools/sync_to_wip.md).
