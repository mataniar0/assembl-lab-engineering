# ST-001 R37-C B1 — L1 internal CAD feasibility

2026-11-30 · P0 · LEAN v1.1 · DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE

**GO for nominal digital closure of isolated L1.** A three-segment rigid translational path brings 13 separated solids continuously to their pinned CAD poses. The swept-volume check covered every pair and every interval in both the exact FCStd and STEP. Maximum evaluated per-pair overlap bound was `5.76e-10 mm³` against a nominal acceptance threshold of `1e-5 mm³`. The smallest lower bound on initial assembly separation was approximately `20 mm`. **INDEPENDENT_QA_PENDING. PM decision required before any scope extension.**

Delivery uses the existing draft [PR #145](https://github.com/mataniar0/assembl-lab-engineering/pull/145) on `review/st001-r37a-readonly-139` under [#139](https://github.com/mataniar0/assembl-lab-engineering/issues/139) and its [B1 authorization](https://github.com/mataniar0/assembl-lab-engineering/pull/145#issuecomment-7279945200). This commit adds this report, [study.py](study.py) and [EVIDENCE.json](EVIDENCE.json). Geometry corrections: **0**.

## Inputs and interfaces

- Exact CAD commit `6454fbd54ef8417ad61887ca4a919b2662bb9b5d`. For both inputs the study recomputed byte count, SHA-256 and Git blob SHA-1, matching [R36](../R36/BASELINE_INTEGRITY.md). FCStd: 278,466 bytes, SHA-256 `9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a`. STEP: 1,658,575 bytes, SHA-256 `7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e`.
- Both B-rep reads yielded 13 valid closed L1 solids with planar faces and straight edges. Corresponding face wires, edges, vertices, volume and global placement were checked. Maximum vertex delta was `9.90e-11 mm` and maximum solid volume delta was `7.64e-8 mm³`. The per-member inventory, positions and topology are in the evidence. Eight A01/A02 wall plies form four virtual two-ply groups. A03 contributes HIGH, MID and LOW, and A04 contributes two cap plies. The motion covers `EDGE:LEG1:*`, `TAB:LEG1:{LOW,MID,HIGH}` and `EB:LEG1` in the pinned geometry. The A03 positions and final physical grouping remain provisional. [Interface register](../R18A_FIX/evidence/INTERFACES.csv)
- [R37-B evidence at 96961eb](https://github.com/mataniar0/assembl-lab-engineering/blob/96961eb1d8f6e2beb228486ffc8700fe0ba97d01/engineering-reviews/ST001/R37B/DELIVERY.md) supplied the unresolved L1 inventory and the A01 NEG P1/P2 inward-motion overlap witness. Since that witness concerned relative movement of the two plies, the candidate keeps both plies of each wall together during the shell opening and verifies their later separation explicitly. Zero of the prior 1,560 direction trials were repeated. The only final-pose checks here are L1 checks needed to establish this path on the two readbacks.

## Bounded alternatives

Six FCStd screens used kernel Boolean common at `t = 0.01, 0.1, 0.5, 1`. Each began at the assembled L1 pose. Full increments, positive pair witnesses and operation counts are in the evidence.

| Hypothesis | Sample result |
| --- | --- |
| Four wall groups translate simultaneously outward, two plies per group | 4/4 clear samples. Selected for swept verification. |
| A01 opposed wall groups translate apart first | 4/4 clear samples. Full alternate path NOT_RUN. |
| A02 opposed wall groups translate apart first | 4/4 clear samples. Full alternate path NOT_RUN. |
| A04 cap group axially downward | 4/4 clear samples. Full alternate path NOT_RUN. |
| All five A03/A04 inserts axially upward | FAIL at 4/4 poses. Three A03/A01 POS P2 pairs had positive commons. HIGH first witness `3.600 mm³` at `t=0.01`. |
| Two POS walls move together along global +Y | FAIL at `t=0.01`, clear at the other three poses including the endpoint. A03 HIGH/A01 POS P2 common `2.108 mm³` at the failing pose. |

## Continuous path

The study evaluates disassembly and reverses its time parameter to establish nominal assembly. Each solid remains in the active scene for the entire path, including in its separated pose. A solid follows `p(t) = p_start + t*d` on a segment, without rotation. The offsets, increments, order and all cross-pair results are recorded in JSON in global CAD XYZ and millimetres.

| Disassembly segment, in order | Motion | Pairs checked per source (relative motion) | Worst continuous bound, FCStd / STEP, mm³ |
| --- | --- | ---: | ---: |
| Open four wall groups | Each two-ply wall translates horizontally outward 90 mm, with the three diaphragms and two caps fixed | 78 (64) | `5.76e-10` / 0 |
| Separate four outer plies | The four P1 plies translate another 45 mm outward | 78 (42) | `4.69e-10` / 0 |
| Separate bottom cap plies | A04 P1 translates 20 mm in −Z | 78 (12) | 0 / 0 |

For a pair, subtract the second solid's translation to make it stationary. The first solid's sweep is covered by the initial solid and the extrusion of each of its trimmed planar boundary faces along the relative translation. Any point in a translated solid that starts outside the initial solid first enters through one of those faces. OCCT intersects the initial solid and each relevant B-rep face prism with the stationary solid. The sum bounds the volume of their union, hence also the overlap volume at every instant. Swept AABBs exclude disjoint cases. For thin or tangent extrusions (`|n·d| ≤ 1e-8 mm`), the full candidate prism volume `face area × |n·d|` is added to the bound. The calculation uses the source faces, including nonconvex boundaries and holes. The numerical bound is at OCCT working precision. Nominal face contact is allowed. Exact zero penetration below kernel precision and toleranced fit are outside this result.

All 234 pair/segment cases passed per source, with 333 OCCT Boolean commons per source after broad-phase filtering. There were zero unresolved pair intervals in the selected path. All three additional direct STEP checks at `t=0.25` had zero positive overlaps. The fully separated endpoint passed 78/78 pair distances on each readback (74 AABB lower bounds and four OCCT distances each). The reversed segment endpoints agree within `1.01e-14 mm` in the offset arithmetic, and the assembled pose uses the pinned transforms with zero offsets.

## Reproduction, corrections and handoff

The run used FreeCAD 1.0.0, OCCT 7.8.1 and Python 3.13.5. From the repository root with both pinned commits present and the FreeCAD Python modules installed:

```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 \
  engineering-reviews/ST001/R37C_B1/study.py --out /tmp/st001-r37c-b1.json
cmp /tmp/st001-r37c-b1.json engineering-reviews/ST001/R37C_B1/EVIDENCE.json
```

Validation counts by case type: 2/2 input digests and Git blob IDs, 13/13 matched members, 6/6 algorithm controls, 24 alternative sampled poses (19 clear, five with positive overlap), 3/3 selected continuous segments on both sources, 3/3 direct intermediate pose checks, 1/1 separated scene on both sources, and 3/3 reversed endpoint transitions. The six controls cover separated travel, contact retreat, sliding contact, crossing between clear endpoints, initial penetration and passage through a nonconvex frame.

**R37-C corrections:** one script correction, zero geometry corrections, one environment workaround. The standalone `freecadcmd --version` probe segfaulted. Importing the FreeCAD modules with the system Python succeeded. In the initial script, deriving the axial alternative from a rounded 5.38° angle introduced small spurious wall overlaps. The script now derives the axis from two wall planes. The cap-only screen changed from one failed pose to four clear poses, and the upward insert screen still failed at four poses with its three persistent tab/pocket witnesses. The selected horizontal path and its swept outcomes were the same in both script runs. These runs count as one correction/retest cycle for the alternatives. R37 cumulative: one R37-A parser correction plus one R37-C script correction, zero geometry corrections, and one R37-B analytical refinement.

**Disposition to PM:** review the isolated-L1 B1 evidence with a qualified independent CAD reviewer. Professional QA is pending and no score is assigned. L2–L4, external staging, full-body sequence, material fit, adhesive, strength and physical validation are NOT_RUN in B1. R36/full R37, G1–G4 and R38–R41 remain blocked. E01 P2, F01, the disc interface and the A03 requirement remain open. Stop after L1 at this PM handoff. The PR is for review, with no merge, gate release or production authorization.
