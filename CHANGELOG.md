# Changelog

Format: keep a human-readable list. Breaking save changes go in **bold** at the top of a version.

## Unreleased

- **Zarya-K1 is now assembled from eight parts instead of one body: four boosters, the core stage, its engine, the capsule and the Zarya satellite. In older saves the finished body becomes the core stage, and the factory plan and truck stops need the new parts (not checked in the game yet).**
- Rebuilt the mod around the rocket types of the base game. One rocket goes from the factory to the launch; no DLC is needed.
- Added five buildings: Rocket Factory, Assembly Center, Launch Pad, Mission Control and the Zarya monument.
- Added the Zarya-K1 rocket, its parts and the Zarya-K1 Parts Carrier truck.
- Added `tools/build_assets.py`, which generates release models, textures and menu pictures from code, and `workshop/release.json`, which lists what ships.
- Split the mod into two Workshop items, buildings and vehicles, with Polish and English descriptions.
- Lengthened the Assembly Center track to 60 m, so that locomotives longer than 13 m can take the rocket.
- Tested the rocket mechanism in game version 1.2.0.9 (reports S9 to S11), including a new map with only the release items, where a factory-built Zarya-K1 reached a 200 km orbit.
- Rebuilt the launch pad and Zarya-K1 with detailed models, relief maps and lights at night.
- Fixed the pad tanks and small wheels, which were inside out.
- Moved finished bodies and rockets to the middle of their halls, and added a low platform beside the pad track (neither checked in the game yet).
- Fixed a clean install listing every object twice.
- Found the cause of a crash in flight: a base-game fault without the Space Program DLC. The item description now gives the workaround.
- Completed the loop test script three times and removed the release blocker file. The items stay private.

Earlier work on the first, airplane-based design:

- Added the P0A/S1–S7 experiment catalog, deterministic Blender grey-box generator, flat materials, safe Workshop WIP staging/verification harness, unit tests and evidence templates. In-game results remain explicitly `NOT RUN` pending ModelViewer conversion and private-WIP testing.
- Corrected the candidate vehicle-wagon pattern to `RESOURCE_TRANSPORT_OPEN` plus `RESOURCE_ALLOW_ONLY vehicles`; kept `$CARGOVEHICLE_MUSTBE_LOADED` unverified until S1 and prohibited the World Maps syntax reference from becoming a DLC dependency.
- Initial repository structure: vision, merged architecture, Sputnik P1 catalog, asset bible, Blender / Blender MCP pipeline, Workshop staging folders with annotated `building.ini` / `script.ini` templates.
- Reframed development around a P0 feasibility gate with eight recorded engine spikes and an explicit `GO` / `PIVOT` / `STOP` decision.
- Reduced P1 to the four-asset core; moved stage, satellite and dedicated fuel production to conditional P3 scope.
- Removed unverified claims about vehicle consumption fallback, per-launch loyalty and financial payback.
- Marked `workshop/` as non-installable, added static prototype/release validation and narrowed the active object list.
- Added reproducible test environments, three-cycle persistence checks, closed-beta criteria and asset provenance policy.
- Added pull-request CI for prototype catalog validation.
- Recovered three P1 Blender concept meshes from the legacy branch into a quarantined, non-release source area with audit and provenance notes; superseded documents, generated backups, renders and gated P3 models remain excluded.
