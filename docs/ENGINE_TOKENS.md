# Engine tokens

Primary source of truth is the matching vanilla file from the game build pinned in `TESTING.md`. Public guides are discovery aids and syntax references; they may lag the current game. When a guide and pinned vanilla disagree, pinned vanilla wins and the discrepancy is recorded.

Legacy status legend used by the inventory below: **OK** = documented syntax exists · **COPY** = copy from a named vanilla object · **UNVERIFIED** = hypothesis · **REJECTED** = do not use.

`OK` does **not** mean valid for every building type or verified in Kosmograd. Every token used in a candidate build must also have a row in the spike or asset note with:

| Field | Meaning |
|---|---|
| Documented | Syntax exists in a guide or pinned vanilla file |
| Context | A pinned vanilla object uses it with the same `$TYPE` / subtype |
| Verified | Kosmograd loaded it and produced the expected observable behavior |
| Source | Game build and vanilla relative path, or guide revision |

## Buildings — types we actually use

| Token | Status | Notes |
|---|---|---|
| `$TYPE_FACTORY` | OK | P3 fuel-refinery candidate |
| `$TYPE_PRODUCTION_LINE` | OK | Vehicle / airplane plants |
| `$SUBTYPE_ROAD` | OK | With production line |
| `$SUBTYPE_AIRPLANE` | OK | With production line **or** cargo station |
| `$SUBTYPE_RAIL` | OK | Train plants; not used by the P1 pad |
| `$TYPE_CARGO_STATION` | OK | Pad |
| `$TYPE_AIRPLANE_PARKING` | OK | S3 fallback candidate for pad |
| `$TYPE_MONUMENT` | OK | Memorial plaza |
| `$TYPE_ATTRACTION` | OK | Museum |
| `$TYPE_STORAGE` | OK | Fuel farm fallback |
| `$SUBTYPE_SPACE_FOR_VEHICLES` | OK | With storage |

One type only. Subtype is extra, not a second type.

## Buildings — production and people

| Token | Status |
|---|---|
| `$NAME_STR "…"` | OK |
| `$WORKERS_NEEDED n` | OK |
| `$PROFESORS_NEEDED n` | OK (spelling) |
| `$PRODUCTION resource amount` | OK — amount is **per worker per workday** |
| `$CONSUMPTION resource amount` | OK |
| `$CONSUMPTION_PER_SECOND eletric n` | OK (spelling `eletric`) |
| `$STORAGE_IMPORT type capacity` | OK |
| `$STORAGE_EXPORT type capacity` | OK |
| `$STORAGE_IMPORT_SPECIAL type capacity resource` | OK |
| `$STORAGE_EXPORT_SPECIAL type capacity resource` | OK |
| `$STORAGE_IMPORT_CARPLANT type capacity` | OK — copy from vanilla car plant if VAB needs it |
| `$STORAGE_FUEL type amount` | OK |
| `$VEHICLE_LOADING_FACTOR n` | OK |
| `$VEHICLE_UNLOADING_FACTOR n` | OK |
| `$VEHICLE_UNLOADINGLOADING_MAXVAGONS n` | OK |
| `$STATION_NOT_BLOCK` | OK |
| `$WORKING_VEHICLES_NEEDED n` | OK; not needed for rocket halls, which take the part into `$STORAGE_IMPORT RESOURCE_TRANSPORT_VEHICLES` (S11) |

## Rockets (base game, no DLC needed)

Seen working in Steam build `26953348`, see [evidence S10 and S11](evidence/p0/README.md).

| Token | Use |
|---|---|
| `$SUBTYPE_ROCKET_PARTS` | With `$TYPE_PRODUCTION_LINE`: a factory for vehicles marked `$SPACE_ROCKETPART` |
| `$SUBTYPE_ROCKET_ASSEMBLY` | With `$TYPE_PRODUCTION_LINE`: assembly hall. With `$TYPE_AIRPLANE_PARKING`: launch pad. With `$TYPE_AIRPLANE_TOWER`: launch control |
| `$SPACE_ROCKET`, `$SPACE_ROCKETPART` | Mark a vehicle as a rocket or as a rocket part |
| `$ROCKET_PART {ITEM_ID}/<part>` + `x y z` | The part that the hall needs and that is drawn on the pad and in flight. Without the item number the game crashes while loading a save |
| `$PARTICLE_ROCKET_START`, `_FIRE`, `_SMOKE` | Exhaust emitters. They belong in the visible part (`$SPACE_ROCKETPART`); in the assembled rocket they do nothing (S11) |
| `$LONG_TRAINS` | Only for a rail depot. It does nothing for a factory (S11) |
| `$RAIL_SECONDARY_NOT_RENDER_ELETRIC` | No catenary poles on the building's own tracks |

The game stands the rocket at the origin of the pad building, not at the station line, and turns it independently of the building. Keep the stand at the origin and clear at every angle. The game rereads a vehicle's `script.ini` on every save load, so offsets can be tuned without a restart.

`$RESOURCE_VISUALIZATION n` counts all storages in file order, starting at 0. A production line needs one for its export storage, otherwise finished vehicles have nowhere to go.

The material bill of a part comes from its mass. The `$CONSUMPTION` lines only have to list the materials.

## Buildings — connections and slots

Coordinates: two points `(x y z)` `(x2 y2 z2)`. **Y is up.** Y = 0 is ground for vehicle paths.

| Token | Status |
|---|---|
| `$CONNECTION_ROAD` | OK |
| `$CONNECTION_RAIL` | OK |
| `$CONNECTION_PIPE_INPUT` / `_OUTPUT` | OK |
| `$CONNECTION_PEDESTRIAN` | OK |
| `$CONNECTION_ELETRIC_HIGH_INPUT` etc. | OK |
| `$CONNECTION_AIRROAD` | OK |
| `$VEHICLE_STATION x y z x2 y2 z2` | OK — one truck per line. A truck that waits for cargo holds it, so give a factory at least two (S11) |
| `$AIRPLANE_STATION_30M` / `_40M` / `_50M` | OK |
| `$PARTICLE type x y z alpha scale` | OK |
| `$COST_WORK phase factor` | OK |
| `$COST_WORK_BUILDING_NODE Name` | OK |
| `$COST_RESOURCE_AUTO preset factor` | OK |
| `$MONUMENT_GOVERNMENT_LOYALTY_RADIUS n` | OK |
| `$MONUMENT_GOVERNMENT_LOYALTY_STRENGTH n` | OK |
| `$NO_LIFESPAN` | OK |

## Buildings — REJECTED (do not put in ini files)

| Draft token | Use instead |
|---|---|
| `$RAIL_NODE` | `$CONNECTION_RAIL` |
| `$STATION_TRAIN` | cargo station type + `$CONNECTION_RAIL` |
| `$LOADING_VEHICLES` | vehicle cargo type on the **wagon** + stations on the building |
| `$UNLOADING_VEHICLES` | same |
| `$TYPE_AIRPLANE` as a building type | `$TYPE_PRODUCTION_LINE` `$SUBTYPE_AIRPLANE` or `$TYPE_CARGO_STATION` `$SUBTYPE_AIRPLANE` |
| JSON `"inputs": {…}` | `$CONSUMPTION` / `$PRODUCTION` lines |

## Vehicles — types

| Token | Status |
|---|---|
| `$TYPE VEHICLETYPE_AIRPLANE` | OK |
| `$TYPE VEHICLETYPE_RAIL_VAGON` | OK (not `WAGON`) |
| `$TYPE VEHICLETYPE_ROAD` | OK |
| `$TRAINGROUP_VAGON` | OK |
| `$NAME_STR "…"` | OK |
| `$COUNTRY 39011` | OK |
| `$AVAILABLE y1 y2` | OK |
| `$COST_RUB 1` | OK |
| `$MOVEMENT_SPEED n` | OK — speed only; the transport requirement is part of S1 |
| `$MOVEMENT_POWER_KW n` | OK |
| `$MOVEMENT_EMPTY_WEIGHT n` | OK (tons) |
| `$RESOURCE_TRANSPORT_TYPE RESOURCE_TRANSPORT_OPEN` | COPY — vehicle-carrying wagon pattern; verify without World Maps in S2 |
| `$RESOURCE_ALLOW_ONLY vehicles` | OK (S11) — an open hold that carries whole vehicles, rocket parts included. The schedule must name the vehicle type |
| `$RESOURCE_CAPACITY n` | OK (tons or passengers) |
| `$CARGOVEHICLE_MUSTBE_LOADED` | Not needed for rocket parts and absent from the base-game definitions (S11) |
| `$CARGOVEHICLE_CANBE_LOADED` | OK, but not needed for rocket parts (S11) |
| `$CARGOVEHICLE_VISUALIZATION min … max …` | OK — the box on the carrier in which the carried vehicle is drawn |
| `$TAKEOFF_DISTANCE n` | OK (meters) |
| `$MOVEMENT_WHEEL_FRONT` / `_BACK` | OK |
| `$PARTICLE_MOVEMENT type x y z` | OK |
| `$PURCHASE_EXCLUDE` | OK — on cargo hulls the player should not buy in the shop |
| `$SOUND_PARAMS path` | COPY from similar vanilla vehicle |

A road depot refuses a vehicle that is longer than its parking bays ("too long for this building"). The mesh sets the length. The small depot refused a 25 m truck and sold a 17 m one; its bays are about 18.5 m long. The carried vehicle does not count.

## Vehicles — REJECTED

| Draft token | Use instead |
|---|---|
| `$TYPE WAGON` | `$TYPE VEHICLETYPE_RAIL_VAGON` |
| `$CARGO_TYPE VEHICLES` | `$RESOURCE_TRANSPORT_TYPE RESOURCE_TRANSPORT_OPEN` + `$RESOURCE_ALLOW_ONLY vehicles` (S11) |
| `$MAX_CARGO_WEIGHT` | `$RESOURCE_CAPACITY` |
| `$WHEEL_BOGIE_…` | mesh naming; game infers turning wheels |
| `$PARTICLE_MOVEMENT factory_big_gray` | building particle; not for vehicles |

## Vanilla resources (Appendix A, plus COPY)

Use these strings in `$PRODUCTION` / `$CONSUMPTION` / `$RESOURCE_ALLOW_ONLY`:

`alcohol alumina aluminium asphalt bauxite boards bricks chemicals clothes concrete ecomponents eletric eletronics food gravel mcomponents meat nuclearfuel oil plants prefabpanels steel uf6 uranium usagewater waste water wood workers yellowcake`

**COPY:** `fuel` — confirm in vanilla oil refinery `building.ini` during P0. Never invent `avionics`, `propellant`, `glory`, `rp_k`.

Note spellings: `aluminium`, `eletronics`, `ecomponents`, `mcomponents`, `eletric`.

## Cargo kinds (Appendix F)

`RESOURCE_TRANSPORT_PASSANGER` (engine spelling), `CEMENT`, `COVERED`, `GRAVEL`, `OIL`, `OPEN`, `COOLER`, `CONCRETE`, `LIVESTOCK`, `GENERAL`, `VEHICLES`, `WATER`, `SEWAGE`.

## Construction phases (Appendix B)

`SOVIET_CONSTRUCTION_GROUNDWORKS`  
`SOVIET_CONSTRUCTION_BOARDS_LAYING`  
`SOVIET_CONSTRUCTION_BRICKS_LAYING`  
`SOVIET_CONSTRUCTION_SKELETON_CASTING`  
`SOVIET_CONSTRUCTION_STEEL_LAYING`  
`SOVIET_CONSTRUCTION_PANELS_LAYING`  
`SOVIET_CONSTRUCTION_ROOFTOP_BUILDING`  
`SOVIET_CONSTRUCTION_WIRE_LAYING`

## Particle names (buildings)

`factory_big_black` `factory_medium_black` `factory_small_black`  
`factory_big_gray` `factory_medium_gray` `factory_small_gray`  
`factory_big_white` `factory_medium_white` `factory_small_white`

Vehicles: `vehicle_medium` `train_electric` `train_small` `train_medium` — plus **COPY** from a vanilla jet for exhaust.
