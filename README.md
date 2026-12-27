# Kosmograd: Sputnik

A space-program expansion for **Workers & Resources: Soviet Republic**.

The republic already knows how to mine, smelt, and ship. Kosmograd asks it to put something into the sky. The first chapter, **Sputnik**, is a playable launch loop: build the parts of a rocket, carry them by truck to the assembly center, raise the finished rocket on the pad and launch it from mission control.

The mod uses only our own models and the tokens of the base game. It does not need the Space Program DLC.

This repository is the design source of truth and the Workshop staging catalog. Release models and textures are generated from code by `tools/build_assets.py`. Configuration is the game's real `$TOKEN` language, not a fictional JSON schema.

| | |
|---|---|
| **Game** | Workers & Resources: Soviet Republic |
| **Mod** | Kosmograd: Sputnik |
| **First ship** | One historical-era orbital launch loop |
| **Later** | Full cosmodrome district (see [ROADMAP.md](ROADMAP.md)) |
| **License** | MIT |

## What to read, in order

1. **[docs/VISION.md](docs/VISION.md)** — what the mod is, and what it is not.
2. **[docs/DECISIONS.md](docs/DECISIONS.md)** — how the two source plans were merged, and why.
3. **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — the engine workarounds that make a launch exist.
4. **[docs/ASSETS.md](docs/ASSETS.md)** — every building and vehicle: `building.ini` / `script.ini` tokens **and** Blender modelling specs. This is the file you open when you model or configure anything.
5. **[ROADMAP.md](ROADMAP.md)** — phases, exit criteria, cut lines.
6. **[docs/BLENDER_MCP.md](docs/BLENDER_MCP.md)** — how an AI agent drives Blender against `ASSETS.md`.
7. **[docs/PROVENANCE.md](docs/PROVENANCE.md)** — what may be copied, what must be attributed, and what the repository license does not relicense.

## The Sputnik loop

```text
steel, aluminium, plastics, fabric, mechanical and electric components, electronics
        │
        ▼
Rocket Factory ──── builds four boosters, the core, its engine, the capsule and the satellite
        │  road, on Parts Carrier trucks
        ▼
Assembly Center ─── assembles "Zarya-K1" from the eight parts
        │  railway, a locomotive is enough
        ▼
Launch Pad ──────── the rocket stands upright
        │
        ▼
Mission Control ─── launches it
```

One rocket goes through the whole loop. Fuel and stage separation in flight are later ideas, see [ROADMAP.md](ROADMAP.md).

## Repository map

```text
kosmograd/
├── README.md                 ← you are here
├── ROADMAP.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── docs/                     design, engine, pipeline, testing
├── workshop/                 contents of the two Workshop items
│   ├── release.json          which objects ship
│   ├── items/                name, descriptions and preview of each item
│   ├── buildings/
│   └── vehicles/
├── blender/                  icon rendering and older source models
├── experiments/p0/           small test objects that proved the engine behavior
├── tests/
└── tools/                    asset generator, validator, staging
```

The live Steam folder is **not** this repo. Buildings and vehicles are two separate items. `tools/p0_harness.py` copies them into `SovietRepublic/media_soviet/workshop_wip/<item_id>/`. Details: [docs/WORKSHOP.md](docs/WORKSHOP.md).

## Canonical rules (do not drift)

1. **Vanilla-first.** 1960s–80s panel construction, weathered concrete, muted blue-grey metal, sparing red. A Kosmograd building at 200 m must read as the same republic, new district.
2. **No custom resources.** The documented toolchain cannot add new goods. Rockets and satellites are vehicles. Fuel is vanilla fuel. Static monument loyalty is not described as a per-launch reward.
3. **One `$TYPE` per building.** Never combine a production line and a cargo station in one ini. Split buildings instead.
4. **Original names on Workshop.** Display copy may evoke history. Folder IDs and `$NAME_STR` use the [naming registry](docs/NAMING.md). No Soyuz, Vostok, R-7, Baikonur, Sputnik-1 as product IDs.
5. **Grey-box first.** A correctly sized, correctly pathed cube that produces and consumes is more valuable than a pretty mesh that will not load.
6. **Copy pinned vanilla, then edit.** Every new `building.ini` / `script.ini` starts from a vanilla object of the same type from the game build recorded in `docs/TESTING.md`. A token existing in a guide does not prove that it works on the chosen building type.
7. **Fallbacks must run.** An untested alternative is a fallback candidate, not part of the architecture.

## Toolchain

| Tool | Role |
|---|---|
| Blender 5.2.0 LTS (P0 pin) | Modelling, UVs, grey-boxes. Driven by hand or [Blender MCP](docs/BLENDER_MCP.md) |
| paint.net / GIMP | Texture atlases, weathering, `imagegui.png` |
| WR:SR ModelViewer | `.obj` → `.nmf`, `.mtl` authoring |
| In-game Building / Vehicle Editor | Placement points, first-load bbox |
| This git repo | Design, ini sources, blend sources, changelog |

All of it is free. There is no custom engine plugin.

## Current status

The rocket now consists of eight parts instead of one body. This version passes the file checks but has not been run in the game yet. The results below are from the version with one body.

Alpha. The five buildings and the rocket load in game version 1.2.0.9. The factory makes the body, and the whole loop works with a test rocket: body from the factory, truck, hall, locomotive, pad, orbit ([S11](docs/evidence/p0/S11.md)). With the Zarya-K1 models the loop also works on a new map with only the release items, up to a 200 km orbit. The factory-built Zarya-K1 has a failure chance of about 50%, so many launches fail. Without the Space Program DLC the game itself can crash about 4 km into a flight while the camera follows the rocket; switching that camera off right after launch avoids it (S11, items 49 to 51 and 54 to 56). The loop script in [TESTING.md](docs/TESTING.md) has been completed three times (S11, items 44, 54 and 59). Test results are in [docs/evidence/p0/](docs/evidence/p0/README.md). Models and textures are simple and will be replaced in the next version. Nothing has been published on Steam yet.

## References

Official wiki and LovelyPL's token guides are listed in [docs/REFERENCES.md](docs/REFERENCES.md). When a token in this repo disagrees with those guides, the guides win until we prove otherwise in-game.
