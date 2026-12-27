# P0 experiment fixtures

These files are private feasibility fixtures, not Workshop release content and
not P1 art. `manifest.json` composes the object sets used by P0A and S1–S7.

## Build

```bash
blender --factory-startup --background --python experiments/p0/build_fixtures.py
```

This writes canonical test `.blend` files and Y-up OBJ exports under
`generated/`. Then create every NMF, `material.mtl` and missing texture:

```bash
python experiments/p0/build_meshes.py
```

`tools/obj_to_nmf.py` writes a layout derived from vanilla meshes. Open at least
`p0_pipeline_shed/model.nmf` in ModelViewer before the first game run; if it does
not load, save the OBJ through ModelViewer instead. Buildings are mirrored in X,
vehicles are not, and P0A's asymmetric shed is the check.

The harness refuses to stage an incomplete fixture:

```bash
python tools/p0_harness.py stage --spike P0A \
  --wip /absolute/path/to/media_soviet/workshop_wip/<ITEM_ID>
```

Use `--variant fallback` only after the primary S2 or S3 experiment has a
recorded FAIL. Use `--layout flat` only after nested S7 fails. Split layout needs
the two Steam-created private items:

```bash
python tools/p0_harness.py stage --spike S7 --layout split \
  --wip /.../workshop_wip/<BUILDING_ITEM_ID> \
  --vehicle-wip /.../workshop_wip/<VEHICLE_ITEM_ID>
```

Never copy Steam IDs, saves, generated bbox/fire files, or full recordings into
this directory.

## S9: one rocket for the whole loop

S9 replaces the S1-S4 airplane route as the first gameplay experiment. A single
`VEHICLETYPE_HELICOPTER` rocket should leave the factory, ride a wagon upright
and lift off vertically from the pad. Three copies differ only in cargo token,
so one game session compares them:

| Object | Colour | Cargo token |
|---|---|---|
| `p0_heli_plain` | light grey | none |
| `p0_heli_canbe` | blue | `$CARGOVEHICLE_CANBE_LOADED` |
| `p0_heli_mustbe` | red | `$CARGOVEHICLE_MUSTBE_LOADED` |

Record each answer per colour:

1. Does the game load, and is the rocket listed as a helicopter?
2. Can it be bought and stand upright on a vanilla heliport, then take off?
3. Can `p0_wagon` load it at a vanilla vehicle storage with rail?
4. Does `p0_factory` offer it for production and hand it to the wagon?
5. Does `p0_launch` unload it from the wagon?
6. Can that same rocket then take off from `p0_launch`?

S9 passes only if one colour answers yes to all six. If question 1 crashes the
game, repeat with `--variant rotor`. Use the split layout:

```bash
python tools/p0_harness.py stage --spike S9 --layout split \
  --wip /.../workshop_wip/<BUILDING_ITEM_ID> \
  --vehicle-wip /.../workshop_wip/<VEHICLE_ITEM_ID>
```

Result: S9 failed at question 3. See `docs/evidence/p0/S9.md`.

## S10: native rocket tokens without the DLC

S10 replaces the helicopter rocket. The hall, pad and tower use the base game's
`$SUBTYPE_ROCKET_ASSEMBLY`, and the rocket uses `$SPACE_ROCKET`. All meshes are
our placeholders. The loop to check is: assemble in the hall, collect by
locomotive, leave on the pad, launch from the tower.

`p0_native_body` is the visible rocket. The game draws only `$ROCKET_PART`
entries on the pad and in flight, and names them `<item id>/<folder>`. Sources
write `{ITEM_ID}` and `stage` fills in the id from the target directory name.

Observations are in `docs/evidence/p0/S10.md`. Making the body in a
parts plant and delivering it to the hall is S11.

```bash
python tools/p0_harness.py stage --spike S10 --layout split \
  --wip /.../workshop_wip/<BUILDING_ITEM_ID> \
  --vehicle-wip /.../workshop_wip/<VEHICLE_ITEM_ID>
```

## S11: the rocket is assembled from a delivered part

S11 adds the parts plant and the road carrier. The loop to check is: make
`p0_native_body` in the plant, take it to the hall by truck, assemble the rocket
from it, take the rocket to the pad by locomotive and launch it.

Two stop settings decide whether the loop runs. The truck needs the exact part
picked in the vehicle type window at both stops. The locomotive needs "any
material" and "wait until loaded" at the hall.

Observations are in `docs/evidence/p0/S11.md`. S11 passed.

```bash
python tools/p0_harness.py stage --spike S11 --layout split \
  --wip /.../workshop_wip/<BUILDING_ITEM_ID> \
  --vehicle-wip /.../workshop_wip/<VEHICLE_ITEM_ID>
```
