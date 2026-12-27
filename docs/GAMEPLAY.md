# Gameplay loop

The launch only becomes possible when the rocket has physically arrived on the pad.

## Core loop

1. The republic already makes or buys steel, aluminium, plastics, fabric, mechanical and electric components and electronics.
2. The **Rocket Factory** turns them into the eight parts of Zarya-K1: four **Stage 1 Boosters** (B, V, G, D), the **Stage 2 Core**, the **Core Engine**, the **Payload Capsule** and the **Zarya Satellite**.
3. **Parts Carrier** trucks take the parts to the **Assembly Center** by road. The player picks the part as the cargo type at both stops.
4. Workers in the Assembly Center put the eight parts together into **Zarya-K1**. Assembly waits until all of them are there.
5. A locomotive takes the rocket to the **Launch Pad** by rail.
6. The player launches it from **Mission Control**.

If materials, staff or transport are missing, the loop stops at that point. Zarya-K1 needs no fuel.

## Player-facing difficulty (by design)

- **Labour.** The game derives material and workdays from the mass of the vehicle, so a heavier rocket costs more.
- **Educated dispatchers.** Mission Control needs university graduates.
- **Two kinds of transport.** The parts need a road, the finished rocket needs a track.
- **One pad.** Two rockets cannot stand on it at the same time.

## What the player is not asked to do

- Train cosmonauts.
- Research a tech tree (years on `$AVAILABLE` are the only gate).
- Win a race against another nation.
- Recover boosters.
- Export Vestnik-1 for cash.

## Later: extended logistics

A separate Satellite Factory, Vestnik-1 and the dedicated Fuel Refinery are later ideas. Parallel decorative deliveries that do not affect the output do not satisfy the project pillar of real logistics.

## Later layers (not in the first release)

| Layer | Loop addition |
|---|---|
| Tracking / mission control | Extra workers and a coverage fiction; attraction score |
| Crewed | Citizens (passengers) from quarters → training → pad; Chaika as cargo/airplane |
| Heavy lift | Second pad, Bogatyr, longer rail |
| Museum | Culture + loyalty; the "Glory multiplier" analogue |

Crewed flight uses **passengers**, not a new "crew" resource. Training center is a building that needs educated workers and time; the "roster" is the citizens who live in the quarters. There is no custom crew UI.

## Failure

The game gives every rocket a failure chance, shown as "Expected failure" in the rocket window (51% for the test rocket, 47% for the first Zarya-K1). A launch can therefore fail. The game lowers the chance with a rocket testing facility, which the alpha does not have. The mod adds no other random events.
