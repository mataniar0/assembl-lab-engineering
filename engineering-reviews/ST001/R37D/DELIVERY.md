# ST-001 R37-D — Full body assembly integration

2026-11-30 · P0 · LEAN TASK PLANNING v1.1 · DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE

**GO for nominal digital assembly of the 80 modeled body solids.** One continuous 22-segment trajectory takes all 80 from a mutually separated virtual staging scene to their exact source poses. No solids leave the scene. Both CAD readbacks have complete pair/interval coverage and no unresolved intervals. The minimum separation in the starting scene is approximately 20 mm. **INDEPENDENT_QA_PENDING. Stop at the PM handoff.** [Issue #139](https://github.com/mataniar0/assembl-lab-engineering/issues/139) · [PM authorization](https://github.com/mataniar0/assembl-lab-engineering/pull/145#issuecomment-7289953331)

## Inputs and identity

The script materialized the exact Git blobs from `6454fbd54ef8417ad61887ca4a919b2662bb9b5d`, verified their lengths, SHA-256 and Git blob SHA-1 against R36, then opened them using FreeCAD 1.0.0, Open CASCADE 7.8.1 and Python 3.13.5.

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| FCStd | 278,466 | `9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a` |
| STEP | 1,658,575 | `7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e` |

The four legs contain 52 solids (32 A01/A02 wall plies, 12 A03 diaphragms and 8 A04 cap plies). The four side groups contain 28 (16 C01, 4 B01, 8 E01 P1). The study resolved the three distinct solids within each upper compound by the expected member IDs and unique global vertex matches. The 80 members mapped one-to-one in both readbacks. The raw STEP supports used in R37-B agreed with OCCT world vertices exactly at the precision read for STEP and within `9.90e-11 mm` for FCStd. All 72 STEP representation transforms used by the analytical evidence were verified as identity, with global millimetre units. [Pinned CAD](https://github.com/mataniar0/assembl-lab-engineering/tree/6454fbd54ef8417ad61887ca4a919b2662bb9b5d/engineering-reviews/ST001/NATIVE_CAD_CANDIDATE) · [R36 integrity and BOM](../R36/BASELINE_INTEGRITY.md)

## Trajectory and coverage

Each phase below describes the disassembly parameterization used by the computation. Assembly reverses all 22 affine segments. The evidence records all 80 offsets at every vertex and all translation increments in global XYZ, including previously moved members. A vertex is defined by the cumulative sum of increments, so adjacent segments share the same pose. All 21 junctions agreed in every coordinate and the largest arithmetic residual in the stored vectors was `4.55e-13 mm`. The final assembly offsets are exactly zero for all 80 members.

| Disassembly phase | Segments | Applicable prior pair–interval records per format | New continuous AABB pair–interval records per format |
| --- | ---: | ---: | ---: |
| Translate whole groups outward in L1–L4, S1–S4 order with all parked groups present | 8 | 2,764 R37-B | 2,764 |
| Move the eight separated groups farther out along their radial directions, from 500 to 3,000 mm virtual offsets | 1 | 0 | 2,764 |
| Run the three R37-C internal leg segments in the four separate staging locations | 3 | 936 R37-C | 2,942 |
| Run the six R37-B internal side segments and interleave four C01 parking segments | 10 | 84 R37-B | 2,986 |
| **Total** | **22** | **3,784** | **11,456** |

Side parking places each of the four lowered C01 members per side at a different outward radial offset, in descending order of 1,400, 1,050, 700 and 350 mm relative to its group location. This keeps the next member's downward path clear. Motions in separate staging locations run concurrently only where the complete cross-group checks below apply. [R37-B certificates](https://github.com/mataniar0/assembl-lab-engineering/blob/96961eb1d8f6e2beb228486ffc8700fe0ba97d01/engineering-reviews/ST001/R37B/EVIDENCE.json) · [R37-C B1](https://github.com/mataniar0/assembl-lab-engineering/blob/465875cfe06a6c5db5520e23edd17d5a439005c2/engineering-reviews/ST001/R37C_B1/EVIDENCE.json) · [R37-C B2](https://github.com/mataniar0/assembl-lab-engineering/blob/89518dbf90ea1796b3985527e9b1b0f43f3f688b/engineering-reviews/ST001/R37C_B2/EVIDENCE.json)

Each readback covers `22 × 3,160 = 69,520` pair–intervals (139,040 across the two readbacks). Beyond the tabled cases, 54,280 intervals per format carry a certificate from an adjacent tested stage or the separated endpoint at the identical relative pose. Separate data validation reconstructed those poses using exact decimal sums of the logged translations and verified all coverage references, without executing prior CAD checks. There were zero gaps in coverage, zero unresolved pair–intervals and zero reported path collisions. The 3,160 mutually separated endpoint pairs per format comprise 312 retained leg-pair checks and 2,848 new strict AABB separations. The new endpoint checks have a minimum margin of 118.794 mm along their recorded axes, and the retained cap-ply pairs set the global minimum at approximately 20 mm.

## Continuous collision criterion and evidence reuse

- **New exposures.** On every new pair–interval a single oriented global axis separated the OCCT source bounding boxes throughout the relative translation. The projected bound is affine in time, so its minimum is determined by the two endpoint values for the same axis and ordering. The smallest new interval gap was `98.5568 mm` (rounded down). The analytical proof used both OCCT readbacks and required no new kernel swept Booleans or pose sampling.
- **R37-B applicability.** Original member partitions, relative translations, source supports and endpoint transformations were checked before reuse. Each certified pair has a fixed unit separating axis with a recorded stage-wide lower bound on its gap. The study subtracts both members' world-vertex errors and a `1e-11 mm` source-frame arithmetic guard. A possible negative corrected gap defines a slab. Multiplying its thickness by the smaller of the two maximum projected box areas bounds the overlap volume at all times. The largest transferred bounds were `9.205e-6 mm³` for FCStd and `2.629e-6 mm³` for STEP, below the `1e-5 mm³` nominal threshold. These are conservative bounds. They are separate from the strictly positive gaps for new exposures.
- **R37-C applicability.** Each leg's start offsets, pair identities and relative per-member translations were matched to its own two-format certificate at a common rigid staging translation. The largest retained bound was `5.76e-10 mm³`. The `1e-6 mm` geometry guard and `1e-8 mm` tangent-face prism threshold are carried forward. This result allows nominal contact at the working precision of the readbacks and certificates. Toleranced fit and exact penetration below that precision are outside scope.

## Reproduction, LEAN accounting and handoff

Run from the repository root with the pinned source and evidence commits present and the FreeCAD Python modules installed:

```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 \
  engineering-reviews/ST001/R37D/study.py --out /tmp/st001-r37d.json
cmp /tmp/st001-r37d.json engineering-reviews/ST001/R37D/EVIDENCE.json
```

[The study](study.py) prints the decision and builds [the evidence file](EVIDENCE.json). Use the raw file for machine inspection. `member_order` indexes each stage's 80 offset vectors. Pair indices enumerate the two-member combinations of that same order. The ledger gives per-pair methods, margins or bounds, applicable prior records and stationary references. It also contains source digests, mapped members, separated endpoint distances and the exact reverse stage order. The three new controls passed for a separated sweep, a crossing between clear endpoints, and rejection of a transferred bound above the nominal threshold. The intentional missing-FreeCAD control returned BLOCKED. Twelve earlier controls were retained from R37-B and R37-C without reruns. The D computation ran twice to check the delivery serialization. The geometrical and coverage results agreed.

**R37-D correction cycles:** zero software corrections, zero geometry changes, zero environment workarounds. No prior leg internals, B direction search or broad static sweep was rerun. Cumulative R37 remains three script/parser corrections, one analytical refinement and one environment workaround.

Delivery adds only this report, the script and the JSON to the existing draft [PR #145](https://github.com/mataniar0/assembl-lab-engineering/pull/145). Stop for the PM decision and qualified independent CAD review. R36/full R37, G1–G4 and R38–R41 remain blocked. E01 P2, F01, A03 disposition and the disc interface remain open. Physical tests are NOT_RUN. The draft is for review, with no merge, gate release or production authorization.
