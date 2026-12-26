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
kosm_rocket_factory     builds kosm_zarya_k1_body
        │  train
        ▼
kosm_assembly_center    body + labour → kosm_zarya_k1
        │  train
        ▼
kosm_launch_pad         the rocket stands upright
        ▲
kosm_mission_control    launches it
```

1. **Body and rocket are rail vehicles.** Both are `$TYPE VEHICLETYPE_RAIL_VAGON`. A locomotive on a line couples them directly; there is no transport wagon.
2. **The factory** is a production line for rocket parts. The game works out the material bill from the mass of the body.
3. **The assembly center** is a production line for rockets. It needs labour and one body. How the body gets from the train into the hall is not solved yet, see [S11](evidence/p0/S11.md).
4. **The rocket names its body** in `$ROCKET_PART`. That makes the body a required input and also the model the player sees on the pad and in flight.
5. **The pad** is an aircraft parking area with the rocket subtype. The train unloads on a side track.
6. **Mission control** needs university-educated dispatchers. Two of the five are enough to launch.

All three rail buildings let trains drive through, so one straight track can serve the whole complex.

Zarya-K1 defines no fuel capacity, so the launch needs no fuel. The pad has a small fuel storage for later rockets.

## Construction

Do not hand-author ruble costs. Start with copied `$COST_WORK` phases and `$COST_RESOURCE_AUTO`, then record the actual construction bill in the pinned game build. Geometry and named construction nodes affect the result, but documentation must not infer a ruble total from footprint alone.

## What we do not script

There is no mission duration, countdown UI or success roll. Staffing, materials, rail transport and the launch are the mission. Random failure is out of scope for the v1 line.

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
