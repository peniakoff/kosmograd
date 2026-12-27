# Roadmap

Feasibility first, playable second, pretty third. Every phase has a binary exit criterion and a stop decision. Dependency order remains more important than calendar promises, but experiments are timeboxed so the project cannot spend months polishing an engine trick that does not work.

## Phase map

```text
Alpha   Working loop      five buildings, one rocket, simple models
Beta    Better graphics   textures, details, lights, player feedback
Later   More logistics    separate stages, satellite, fuel
Later   Cosmodrome        optional district buildings and vehicles
        Balance freeze    costs locked against test saves
        Public release    Workshop page and compatibility
```

The first plan used an airplane as the rocket and tested it in spikes S1 to S8. S9 to S11 replaced it, see [docs/DECISIONS.md](docs/DECISIONS.md), Decision 10. The old plan is in git history.

---

## Alpha — working loop

**Goal.** A player can go from materials to a launch without config errors. Simple models and textures are fine.

| Folder | Role |
|---|---|
| `kosm_rocket_factory` | Turns base game materials into the rocket parts |
| `kosm_body_carrier` | Truck that takes the parts to the assembly center |
| `kosm_assembly_center` | Assembles Zarya-K1 from eight parts |
| `kosm_launch_pad` | Raises the rocket |
| `kosm_mission_control` | Launches it |
| `kosm_zarya_monument` | Optional monument |

**Exit criterion**

- The release validator passes and the game log has no errors from Kosmograd files.
- The whole loop works on a new map and after saving and loading.
- Placing, demolishing and burning the buildings does not crash the game.
- Every model fits the triangle budget in `docs/ASSETS.md` and every building has a menu picture.
- Descriptions exist in Polish and English and say what was actually tested.

Making the Workshop items visible to others is a separate decision by the owner.

---

## Beta — better graphics

**Goal.** The buildings fit next to the base game's buildings.

- Final textures with wear and night lights.
- Refined launch pad, rocket, assembly center and factory, in this order.
- Performance checked with `docs/TESTING.md`.
- Feedback from players other than the author.

---

## Later — more logistics

Only if players ask for more depth in production.

| Asset | Purpose |
|---|---|
| Separate K-1 stages | More than one part per rocket |
| Satellite factory + Vestnik-1 | Payload made and delivered separately |
| Fuel refinery | Dedicated fuel chain; Zarya-K1 currently flies without fuel |

A new delivery must be required for the rocket, not decorative.

---

## Later — optional cosmodrome

Candidate assets remain specified in `docs/ASSETS.md`: memorial plaza, rail terminus, tracking station, propellant storage, research bureau, museum, training center, quarters, recovery depot, heavy pad, stacking hall and gate.

Each asset requires a short gameplay statement before modelling: what decision it creates, what engine-supported effect it has, and why existing vanilla content cannot fill the role.

No custom resources, UI, orbital simulation or vanilla-file edits enter this phase.

---

## Balance freeze

**Exit criterion**

- Construction and operating costs match the observed game calculations, not estimated mesh dimensions alone.
- Cost per launch and time to first launch are recorded for both the technical save and a representative late-game republic.
- Documentation calls Kosmograd a prestige sink, static district benefit or profitable program according to measured behavior. It does not promise payback without a revenue mechanism.
- Throughput tables match the shipped ini files at 100% staffing.

---

## Public Workshop release

**Exit criterion**

- `python tools/validate_workshop.py` passes against the release contents.
- The matrix in `docs/TESTING.md` is green on the pinned game version.
- Workshop page contains tested version, screenshots, honest feature list, known limitations and changelog.
- EN strings are complete. RU is included if reviewed by a speaker; otherwise it is deferred rather than machine-translated silently.
- Release is `1.0.0` only after the core loop and art are stable. Extended logistics and the full district are not required for 1.0.

## Pre-agreed cut order

1. Full cosmodrome.
2. Separate stages, satellite and fuel.
3. Monument.

The minimum promise is: **base game materials → manufactured rocket → physical transport → a real launch**.

## Out of scope for the v1 line

- Orbital station assembly
- Lunar program
- Booster reuse or refurbishment
- Foreign contract board or AI space race
- Random launch failures
- Lasers, space elevators or interplanetary drives
- Edits to vanilla files

Park later ideas in `docs/PARKING.md`.
