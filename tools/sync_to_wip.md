# Copy the mod into the game

The game loads unpublished items from:

```text
<steam>/steamapps/common/SovietRepublic/media_soviet/workshop_wip/<ITEM_ID>/
```

## Once

1. In the game open Workshop, Your items (WIP), and create two private items: one for buildings, one for vehicles.
2. Close the game. Each item now has a numbered folder. Keep the numbers out of git.

## Every build

Close the game first. Replace the two numbers with your own:

```bash
WIP=<steam>/steamapps/common/SovietRepublic/media_soviet/workshop_wip
python tools/validate_workshop.py
python tools/p0_harness.py --manifest workshop/release.json stage --spike ALPHA --layout split --wip $WIP/BUILDINGS --vehicle-wip $WIP/VEHICLES
python tools/p0_harness.py --manifest workshop/release.json verify --spike ALPHA --wip $WIP/BUILDINGS --no-dlc --game-root <steam>/steamapps/common/SovietRepublic
python tools/p0_harness.py --manifest workshop/release.json verify --spike ALPHA --wip $WIP/VEHICLES --no-dlc --game-root <steam>/steamapps/common/SovietRepublic
```

`stage` keeps Steam's own metadata, writes the object list and puts the vehicle item's number into the rocket script. It removes only the objects it staged before.

Buildings that already stand in a save keep their old layout after an ini change. Place them again to test the change.
