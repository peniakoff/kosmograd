# Testing and QA

Run the relevant matrix on every private or published WIP build. P0 evidence is more important than broad playtime: each fragile behavior needs a reproducible yes or no.

## Pinned environment

| Field | Value |
|---|---|
| Game version / build | 1.2.0.9, Steam build `26953348` |
| Operating system | Windows 11, DirectX 11.1, 1920×1080 |
| DLC | None. The Space Program DLC is not installed |
| Test map | A lab map with unlimited money, seven housing blocks and one railway |
| Benchmark hardware | Not recorded yet |

Whenever the pinned game build changes, rerun P0 loading plus the entire core-loop script before updating Workshop copy.

## Two test saves

### Technical save

A small deterministic republic with power, university workers, roads, broad rail curves, fuel access and the minimum required vanilla inputs. It exists to reproduce mechanics quickly. Using setup cheats is allowed, but the save note must list them.

### Campaign acceptance save

A representative late-game republic reached through normal play. It measures construction cost, staffing burden, time to first launch and whether the loop creates a worthwhile player decision. It is not used to debug sockets.

Back up both saves with the matching git commit or tag. If saves cannot be distributed in the repository, record their local path, checksum and setup recipe.

## Matrix

| Area | Check | When |
|---|---|---|
| Static package | `python tools/validate_workshop.py` | Every candidate build |
| Load | Mod alone: no crash, no missing models or textures | Every build |
| Version | Pinned game build recorded and unchanged | Every evidence run |
| Chain | Throughput vs `ECONOMY.md` at 100% staff | Each factory change |
| Causality | Removing each declared input stops the corresponding output | Each chain change |
| Pathing | Required vehicles reach every socket without deadlock | Every building change |
| Persistence | Three complete cycles with save/reload between cycles | P1 exit, every release |
| Terrain | Place on flat and moderate slope; document limits | Every building change |
| Performance | Reproducible FPS benchmark vs grey-box baseline | P2 exit, every release |
| Names | No banned strings in UI | Every release |
| Economy | Actual construction bill, cost per launch, time to first launch | P5 |
| Compatibility | Alone first; selected popular-mod mix | P6 |

## P0 harness and spike record

See [tools/sync_to_wip.md](../tools/sync_to_wip.md) for the release build. An experiment uses the default manifest instead:

```bash
python tools/p0_harness.py stage --spike S11 --wip /path/to/workshop_wip/BUILDINGS --layout split --vehicle-wip /path/to/workshop_wip/VEHICLES
```

The harness preserves Steam metadata, deletes only paths from its prior managed-state file and refuses targets outside a direct `workshop_wip` child. `workshop/` never receives P0 fixtures.

For P0A and each S1–S7 capture:

1. Question and expected observable result.
2. Pinned environment and source vanilla object.
3. Minimal ini diff.
4. Exact reproduction steps.
5. Observed result, including what happens after save/reload.
6. Screenshot or short capture for visual behavior.
7. `PASS` or `FAIL` in `docs/evidence/p0/` and `docs/DECISIONS.md`.

Do not record `PARTIAL` as architecture approval. Split an ambiguous result into a new question.

## P1 core-loop script

1. Load the technical save with only the two Kosmograd items active.
2. Join the assembly center and the launch pad by rail, and the factory, the assembly center and a road depot by road. Connect the buildings and mission control to housing by footpaths.
3. Deliver the seven materials to the factory. Remove one and check that production stops, then restore it.
4. Add all eight parts to the factory plan and "Zarya-K1" to the assembly center plan.
5. Send Zarya-K1 Parts Carriers from the factory to the assembly center, each with one part picked at both stops and "wait until loaded" off. Run a locomotive from the assembly center to the pad with "any material" and "wait until loaded".
6. Check that the parts are left in the assembly center, that assembly waits while one is missing and starts when all eight are there.
7. Check that the finished rocket stands upright on the pad.
8. Launch from mission control. Check flame, smoke, sound and the satellite count.
9. Save, reload and check for a stranded or duplicated part or rocket.
10. Check `log.html` for lines that mention `kosm_`.
11. Repeat the sequence twice more.

Any failed repetition blocks P1 exit.

## Pathing hunts

- A long train at the factory and the assembly center.
- The tightest curve the 24 m core passes.
- Several parts on the road at once.
- Save while the rocket is in the assembly center, on the train, on the pad and after the endpoint.

## Performance benchmark

Record resolution, graphics preset, camera location, game speed and map state. Run at least three 60-second samples for the grey-box and candidate build. Compare median FPS and note 1% lows if available. A regression greater than 5% requires investigation; measurement noise is not an automatic failure.

## Closed playtest

Starts after P2 has representative art. Recruit at least three testers who did not build the mod. Provide the technical save and ask for:

- whether they can complete the loop without verbal help;
- bug, reproduction steps and save file;
- the point at which the loop becomes unclear or tedious;
- whether the endpoint feels worth the logistics.

Public Workshop visibility is a release decision, not the mechanism for finding the first three testers.
