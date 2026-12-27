# P0 decision

Decision: `GO` (single-rocket design)

S1 to S7 tested the older design with separate stages and a cargo airplane. Decision 10 in [DECISIONS.md](../../DECISIONS.md) replaced that design, so those spikes no longer decide anything. The decision now rests on S9 to S11: one rocket is made from a delivered part, carried to the pad and launched into orbit, without the DLC ([S11](S11.md)).

Not covered by this decision, checked separately: the loop with the Zarya-K1 models up to the launch passed (S11, run D) and so did a new map with only the release items (S11, run E). A factory-built Zarya-K1 reached orbit (S11, item 44). The crash seen in flight is a base-game fault that needs the follow camera and no DLC (S11, items 49 to 51 and 54 to 56); players get a warning with the workaround. Still required before release: the rest of the P1 script in [TESTING.md](../../TESTING.md).

The original criteria are kept for the record:

- `GO`: S1 and S4 pass; S2/S3 pass in primary or named fallback; S7 passes in one or two items.
- `PIVOT`: production and transport work, but S4 has no honest, repeatable launch endpoint. Continue as an aerospace-industry logistics pack with a static finale.
- `STOP`: cargo-airplane production, every transport/transfer path, or every Workshop packaging layout fails.

S5 and S6 only determine whether fuel and static loyalty enter P1. S8 remains a separate P3 gate.
