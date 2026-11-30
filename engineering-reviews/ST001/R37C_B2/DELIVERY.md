# ST-001 R37-C B2 — L2, L3 and L4 internal CAD feasibility

2026-11-30 · P0 · LEAN TASK PLANNING v1.1 · DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE

**L2 GO · L3 GO · L4 GO for nominal digital assembly of each isolated leg.** Each verified continuous path takes 13 separated solids to their exact source poses in three translational segments. FCStd and STEP both passed. `INDEPENDENT_QA_PENDING`. Return to PM at the end of B2. [Issue #139](https://github.com/mataniar0/assembl-lab-engineering/issues/139) · [PM authorization](https://github.com/mataniar0/assembl-lab-engineering/pull/145#issuecomment-7280359339)

| Leg | Members matched | Continuous pair–segment cases per source | Worst pair bound FCStd / STEP (mm³) | Minimum initial separation bound, both sources (mm) | B2 decision |
| --- | ---: | ---: | ---: | ---: | --- |
| L2 | 13/13 | 234/234 | `5.76e-10` / `3.43e-11` | ≈20 | **GO** |
| L3 | 13/13 | 234/234 | `5.76e-10` / `3.43e-11` | ≈20 | **GO** |
| L4 | 13/13 | 234/234 | `5.76e-10` / `3.43e-11` | ≈20 | **GO** |

The nominal pair-volume threshold is `1e-5 mm³`. There were zero obstructed or unresolved intervals on the selected paths. The minimum separation is a lower bound for a pair of members in the fully separated starting scene. It is a virtual staging clearance.

## Source identity, parts and frames

The script read the two Git blobs at `6454fbd54ef8417ad61887ca4a919b2662bb9b5d` and recomputed their byte counts, SHA-256 and Git blob SHA-1 against R36 before reading them into FreeCAD 1.0.0 / Open CASCADE 7.8.1 / Python 3.13.5. [Pinned CAD](https://github.com/mataniar0/assembl-lab-engineering/tree/6454fbd54ef8417ad61887ca4a919b2662bb9b5d/engineering-reviews/ST001/NATIVE_CAD_CANDIDATE) · [R36 integrity](../R36/BASELINE_INTEGRITY.md)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| FCStd | 278,466 | `9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a` |
| STEP | 1,658,575 | `7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e` |

The expected B1 role mapping agreed with the R37-B inventory for all three legs. For each leg, both readbacks contain four two-ply A01/A02 walls, the three A03 diaphragms and two A04 cap plies. The check covered the modeled geometry of the leg's four `EDGE` interfaces, three `TAB` interfaces and `EB` perimeter. Each member was checked for identity, single closed valid solid topology, planar faces and straight edges. Named cross-format matches included face wires, global vertex coordinates and volume. The maximum global vertex mismatch was `9.90e-11 mm` and the maximum volume mismatch was `6.74e-8 mm³`. The evidence records both the imported feature shape placement and its single-solid placement. [Interface register](../R18A_FIX/evidence/INTERFACES.csv) · [R37-B inventory](https://github.com/mataniar0/assembl-lab-engineering/blob/96961eb1d8f6e2beb228486ffc8700fe0ba97d01/engineering-reviews/ST001/R37B/EVIDENCE.json)

For each leg and each format, the script measured wall face normals, verified parallel plies, checked that P1 is outward from P2 and that the signed direction points away from the A03 MID core, and projected the measured normals into XY. The A01 POS and A02 POS axes with source +Z form a right-handed frame. Opposite walls were checked against the paired axes, and all six frames had determinant +1 within `1e-6`. The native A01 POS headings measured +135°, −135° and −45° for L2, L3 and L4 respectively. The largest direction mismatch between FCStd and STEP was `3.52e-16`. These measured frames provide three rigid transports of the B1 trajectory, each subsequently checked on its own source solids in both formats. [B1 evidence and controls](https://github.com/mataniar0/assembl-lab-engineering/blob/465875cfe06a6c5db5520e23edd17d5a439005c2/engineering-reviews/ST001/R37C_B1/EVIDENCE.json)

## Continuous test and coverage

The B2 script imports the unchanged B1 swept-pair implementation after a SHA-256 check and reads the approved B1 path and control results from commit `465875cfe06a6c5db5520e23edd17d5a439005c2`. In the reverse-disassembly model, four wall groups move outward together by 90 mm, four P1 wall plies move another 45 mm outward, and A04 P1 moves 20 mm along −Z. All 13 solids remain in the scene throughout. Reversing time gives the assembly path with zero offset at the pinned source placements. The maximum reverse transition arithmetic residual was `1.01e-14 mm`.

For each pair, the second solid's motion is subtracted to make it stationary. The continuous volume occupied by the first solid is covered by its initial solid and the extrusions of its trimmed planar faces along the relative translation. OCCT Boolean commons with the stationary solid bound the overlap across the entire segment. The study reuses the B1 numerical bounds, including the `1e-6 mm` geometry guard and the full candidate prism volume for tangential or thin cases up to `1e-8 mm` projected thickness. Bounds apply at the kernel's working precision with nominal contact allowed. Exact zero penetration below this precision, toleranced fit and physical performance are outside the result. [B1 method](https://github.com/mataniar0/assembl-lab-engineering/blob/465875cfe06a6c5db5520e23edd17d5a439005c2/engineering-reviews/ST001/R37C_B1/study.py) · [B2 evidence](EVIDENCE.json)

| Check | Cases and result |
| --- | --- |
| Files, member matches and frames | 2/2 files match R36, 39/39 cross-format member matches (78 source reads), 6/6 right-handed frames |
| Continuous verification | 3/3 segments per leg per source, 78 pairs per segment (64, 42, 12 with relative motion by segment). 702/702 pairs per source across the three legs, 1,404 total readback cases and 1,998 Boolean commons after broad-phase filtering |
| Discrete spot checks distinct from the sweep | 9 STEP poses at `t=0.25` in disassembly time, 354 relative pair cases, zero positive Boolean overlap |
| Separated starting scenes | 78/78 pair distances per leg per source, 468/468 total. Each scene uses 74 AABB distance lower bounds and four OCCT distances with an occupancy Boolean check |
| Final CAD pose and junctions | 9/9 reversed endpoint transitions agree. Each of the six readback paths ends at its own zero-offset source pose |
| Controls | Six B1 control results retained from evidence, zero reruns. Two new B2 adapter controls passed: signed transport of a known vector and rejection of a reflected frame. One intentional missing-kernel invocation returned BLOCKED for all three legs |
| Prior suites | L1, prior 1,560 direction trials and broad static tests had zero reruns. Alternate paths were unnecessary after all three transported candidates passed |

## Reproduction and correction history

From the repository root with the B1 and CAD commits present and the system FreeCAD modules installed:

```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 \
  engineering-reviews/ST001/R37C_B2/study.py --out /tmp/st001-r37c-b2.json
```

The invocation reports the three decisions and writes [machine-readable evidence](EVIDENCE.json) with source digests, 39 members, frame vectors, full member offsets, per-pair swept bounds and counts, discrete pose checks and endpoint separations. A separate data check verified every expected pair record, relative vector, stage chain and source digest without repeating the CAD tests. For the missing-kernel control, the same script ran under the system Python with `PYTHONPATH` unset in the test environment. It recorded `No module named 'FreeCAD'` and returned BLOCKED for L2, L3 and L4.

**B2 corrections: one script cycle, zero geometry changes and zero environment workarounds.** The first run stopped before any path sweep when reading a centroid on an FCStd Compound wrapper for a single solid. The corrected adapter extracts the existing solid, verifies that the wrapper contributes no additional topology, and uses the subshape's accumulated global placement. Each leg has 11 single-solid wrappers and two direct solids in FCStd. All 13 members are direct solids in the STEP readback. The corrected run completed, with zero path failures. Cumulative R37 tracking is three script/parser corrections, one analytical refinement, one environment workaround and zero geometry changes.

## PM handoff

Published on the existing evidence branch in draft [PR #145](https://github.com/mataniar0/assembl-lab-engineering/pull/145). The deliverables are this report, [study.py](study.py) and [EVIDENCE.json](EVIDENCE.json). B2 stops here for PM and qualified independent CAD review. Independent QA is pending, with no independent score assigned. Full-body integration and staging, R36/full R37 and G1–G4 remain blocked. The A03 requirement, E01 P2/F01 disposition and disc interface remain open. Physical verification is NOT_RUN. DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE. No merge or production authorization.
