# Architecture

The base game already contains the rocket types that the Space Program DLC uses. Kosmograd combines them with its own models. This file describes the target loop. The experiments behind it are in [evidence S10 and S11](evidence/p0/README.md); the airplane and wagon design that came first is in [DECISIONS.md](DECISIONS.md) and git history.

Read [ASSETS.md](ASSETS.md) for the list of objects and [ENGINE_TOKENS.md](ENGINE_TOKENS.md) for the tokens.

## Constraints the design respects

- One `$TYPE` per building.
- No new resource types.
- No custom UI.
- No launch physics beyond what the game does with its own rockets.
- One Workshop item holds either buildings or vehicles, so the mod is two items.
- No DLC files and no references to them.
- Spaces in `$NAME_STR` quotes only. No spaces in folder names.

## The loop

```text
seven base game materials
        │
        ▼
kosm_rocket_factory     builds the eight parts of Zarya-K1
        │  kosm_body_carrier on the road, one part at a time
        ▼
kosm_assembly_center    eight parts + labour → kosm_zarya_k1
        │  train
        ▼
kosm_launch_pad         the rocket stands upright
        ▲
kosm_mission_control    launches it
```

1. **The parts travel as cargo.** Each is a `VEHICLETYPE_ROAD` vehicle without an engine. The truck `kosm_body_carrier` loads them because of `$RESOURCE_ALLOW_ONLY vehicles`. The player must pick the part as the cargo type at both stops; "any material" does not cover it.
2. **The factory** is a production line for rocket parts. The game works out the material bill from the mass of each part.
3. **The assembly center** is a production line for rockets. It needs labour and one of each part, which the carriers unload into its vehicle storage ([S11](evidence/p0/S11.md)).
4. **The rocket names its parts**, one `$ROCKET_PART` entry each. That makes them required inputs and also the models the player sees on the pad and in flight. The offsets come from `part_offset()` in `tools/build_assets.py`, and a test compares them with the ini file.
5. **The rocket is a rail vehicle** (`VEHICLETYPE_RAIL_VAGON`). A locomotive on a line couples it directly; there is no transport wagon.
6. **The pad** is an aircraft parking area with the rocket subtype. The train unloads on a side track.
7. **Mission control** needs university-educated dispatchers. Four of five were enough in every test; two were enough in S10 but too few in S11.

The factory, the assembly center and the pad let trains drive through. The factory and the assembly center also have a road connection for the carrier and for material deliveries.

Zarya-K1 defines no fuel capacity, so the launch needs no fuel. The pad has a small fuel storage for later rockets.

## Construction

Do not hand-author ruble costs. Start with copied `$COST_WORK` phases and `$COST_RESOURCE_AUTO`, then record the actual construction bill in the pinned game build. Geometry and named construction nodes affect the result, but documentation must not infer a ruble total from footprint alone.

## What we do not script

There is no mission duration or countdown UI. Staffing, materials, transport and the launch are the mission. The game itself gives each rocket a failure chance, shown as "Expected failure" in the rocket window; the mod does not add a second roll. A testing facility (`$TYPE_ROCKET_TESTING`), which the game uses to lower that chance, is not part of the alpha.

## File layout inside a Workshop item

```text
workshop_wip/<BUILDING ITEM>/
├── workshopconfig.ini           ← Steam writes IDs; we add $OBJECT_BUILDING lines
├── previewimage.png
└── kosm_<name>/
    ├── model.nmf
    ├── material.mtl
    ├── building.ini
    ├── renderconfig.ini
    ├── imagegui.png
    └── (dds as referenced by mtl)

workshop_wip/<VEHICLE ITEM>/
├── workshopconfig.ini           ← $OBJECT_VEHICLE lines
├── previewimage.png
└── kosm_<name>/
    ├── main.nmf
    ├── material.mtl
    ├── script.ini
    └── (dds as referenced by mtl)
```

`building.bbox`, `building.fire`, `bbox.bin`, `preview.dds` are **generated on first load**. Do not commit them. Do not copy them from another mod.

Object names are flat, without slashes. In git the same folders live in `workshop/buildings/` and `workshop/vehicles/`.
