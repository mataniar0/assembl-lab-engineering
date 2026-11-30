# ST-001 R37-B — bounded alternative assembly feasibility
2026-11-30 | #139 | P0 | LEAN v1.1 | DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE
**PARTIAL / REVISE — continuous nominal group-motion certificates obtained; individual leg closure unresolved; CAD-kernel validation BLOCKED.** No formal G1/G2 release or qualified independent QA.

## Scope, immutable input and reproducibility
[PM authorization](https://github.com/mataniar0/assembl-lab-engineering/pull/145#issuecomment-7279515911); [R37-A report](https://github.com/mataniar0/assembl-lab-engineering/blob/c21b2bbf0986aaf085787e68628d2924d15f484d/engineering-reviews/ST001/R37A/DELIVERY.md). Same draft #145/branch, CAD 6454fbd54ef8417ad61887ca4a919b2662bb9b5d, exact STEP blob fd569cb9828dd5556ec5c77c7ecbca586d5c9429, 1,658,575 ASCII bytes retrieved directly via connector, SHA-256 7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e carried from R36 (not rehashed in connector); CLI scripts enforce SHA-256 before running. No R37-A geometry/contact/height/path rerun. 33,596 entities, 80 named solid members and 72 identity transforms checked as parser preconditions. All relevant surfaces planar, edges linear; maximum vertex-to-face-plane residual 7.072e-11 mm. Millimetres. STEP exporter OCCT 7.8; computation JavaScript/V8 (exact version unavailable). Executed algorithms preserved in [study.mjs](study.mjs), [EVIDENCE.json](EVIDENCE.json), [witnesses.mjs](witnesses.mjs). Node CLI wrappers for local reproduction: node study.mjs PATH_TO_PINNED_STEP > evidence.json; node witnesses.mjs PATH_TO_PINNED_STEP. Actual computation performed in connector JS runtime; CLI wrappers not separately executed. Evidence includes moving/fixed member lists, virtual translation vectors, pair counts, numerical bounds, unresolved candidate examples, and synthetic controls. No CAD/mesh file created or modified. 
CAD-kernel requirement: local OCP/CadQuery packages detected, but exact STEP cannot be transferred from authenticated connector into kernel environment (raw.githubusercontent.com DNS resolution failed; exact STEP title search in file library/conversation yielded no file). No reconstructed proxy accepted as substitute. FCStd and exact STEP kernel import/sweep NOT_RUN. Recommend Codex/local kernel execution only for remaining targeted leg closure and independent confirmation of selected group path. This is a real execution gap, not a claim of kernel validation.

## Method: continuous conservative separation, not endpoint or pose sampling
For a moving solid A translated by t*d, t in [0,1], and stationary B, select a fixed normalized axis n. Projection interval for A is [min_A(n)+t*(n·d), max_A(n)+t*(n·d)]; B constant. The minimum separating gap over the entire linear segment is the minimum of endpoint gaps for that fixed ordering, evaluated algebraically. Certify the pair if one fixed axis separates the enclosing vertex convex hulls throughout the segment within epsilon=1e-6 mm. AABB axes first, then source face normals and cross-products of source edge directions. All planar straight-edged source solids contained in their vertex convex hulls; actual shapes cannot overlap with positive thickness along a certified axis beyond epsilon. This is a sufficient conservative certificate; a missing axis is UNKNOWN, not a collision. Source face/edge candidates need not form a complete axis set for nonconvex solids. Near-contact accepted at projection tolerance only; no guarantee of exact mathematical zero penetration or manufacturing fit. Tiny negative bounds observed are much smaller than epsilon. No continuous rotation, deformation, glue, fixture or physical analysis. Endpoint AABB gaps separately recorded. Synthetic controls 4/4 correct: contact retreat, penetration rejection, endpoints clear but interior crossing rejection, separated sweep acceptance. No physical assembly instructions; 500 mm virtual travel selected solely as open-workspace diagnostic length.

## A — screen three strategies, all members accounted for
Four leg groups L1..L4 each 13 solids (8 A01/A02 walls, 3 A03, 2 A04); four side groups S1..S4 each 7 solids (4 C01, 1 B01, 2 E01 P1). Total 52+28=80. Group motion holds members rigid relative to each other; does not assert bonded/preassembled feasibility. E01 P2 eight omitted actual historical layers and F01 16 placeholders remain unresolved controlled requirements, not approved deletions. Disc absent. Source R37-A: 24 vertical approaches obstructed with final neighbours, 8/8 E01–B01 nominal contact, 1.398 mm height difference; HIGH risks and MID inconclusive preserved.

| Strategy | Four independent virtual cases against fixed remainder | Pair checks | Uncertified pairs | Result |
|---|---:|---:|---:|---|
| A: one leg group radial horizontal | 4 | 3484 | 0 | 4/4 conservative continuous certificates |
| B: one side group outward horizontal | 4 | 2044 | 0 | 4/4 |
| C: one two-leg + adjacent-side panel (33 solids) outward horizontal | 4 | 6204 | 0 | 4/4 |

These are alternative candidate screens, not 12 complete assembly sequences. Pair counts include conservative AABB rejects, not Boolean operations. All 12 cases certified to nominal tolerance; endpoint AABB lower bound for each moving/fixed pair at least 328.727 mm across the strategy screens. Select A because separates leg closure from side groups, preserves all 80 IDs and avoids known vertical insertion constraints.

## B — detailed selected sequence, reverse-disassembly model
For isolated candidate staging: remove L1,L2,L3,L4 then S1,S2,S3,S4 from active virtual scene, holding remaining groups at their final poses. Inverse motion corresponds to candidate assembly at group granularity only. Each group reaches a strictly AABB-separated endpoint before being excluded. Removed groups' storage/staging motions outside active workspace not modeled. No simultaneous movement or physical assembly order authorized.

| Stage | Moving / fixed solids | AABB / projection certificates | Uncertified | Worst bound mm | Minimum endpoint AABB gap mm |
|---|---:|---:|---:|---:|---:|
| L1 | 13/67 | 823/48 | 0 | -6.709e-11 | 452.110 |
| L2 | 13/54 | 654/48 | 0 | -1.607e-11 | 452.110 |
| L3 | 13/41 | 485/48 | 0 | -1.607e-11 | 452.110 |
| L4 | 13/28 | 316/48 | 0 | -6.710e-11 | 452.110 |
| S1 | 7/21 | 147/0 | 0 | 21.058 | 374.611 |
| S2 | 7/14 | 98/0 | 0 | 21.058 | 374.611 |
| S3 | 7/7 | 49/0 | 0 | 21.058 | 374.611 |
| S4 | 7/0 | 0/0 | 0 | n/a | n/a |

2764 moving/fixed pair certificates; 7 nontrivial stages + final empty-remainder stage. Some screens in A and B reuse same pair geometries/trajectory; counts are per stage/scope and must not be added as unique pair tests. No static global rerun. 
Isolated side groups: 6 single-solid removal segments per group plus last remaining solid, 24 nontrivial segments total, 84 moving/fixed pair certificates, 0 unresolved along selected segments. All 28 side solids represented. Four side groups resolved at nominal translation-only level; no physical prebonding assertion. Across selected group stages and isolated-side segments, 31 nontrivial continuous segments plus final group/singleton bookkeeping. These certificates establish kinematic feasibility for those subproblems under stated assumptions, not full body assembly.

## C — unresolved leg closure and actual sampled negative evidence
For each isolated leg, bounded single-member search tested source normal directions plus 26 Cartesian lattice directions, normalized (parallel axes deduplicated then both signs). 390 attempted part/direction cases per leg, 1560 total; no initial single-member removal certified with a fixed separating axis against all 12 remaining members. All four legs remain 13-member subproblems. This is NOT 1560 proven collisions: failure to find a separating convex-hull axis may be due to nonconvex finger joints, not actual interference. No multi-member internal split, rotation or multi-segment non-linear path searched. In particular, no assertion that leg closure is impossible. Rejected candidate examples recorded in EVIDENCE.json.

Targeted supplemental sampling on a new internal risk, not R37-A vertical rails: A01_LEGi_NEG_P1 translated 2 mm in the approximate companion-ply direction against fixed NEG_P2. STEP planar face loops, two independent parity-ray directions, 1e-5 mm boundary exclusion, 7x7x7 candidate grid in intersecting bounding boxes. Each case found a point strictly inside both solids on first candidate; 4/4 actual overlap witnesses (only specific pose/direction; no overlap volume or general impossibility).
| Leg | interior witness XYZ mm |
|---|---|
| 1 | -15.548522, -170.974199, 199.933555 |
| 2 | 170.974199, -15.548522, 199.933555 |
| 3 | 15.548522, 170.974199, 199.933555 |
| 4 | -170.974199, 15.548522, 199.933555 |
Exact vectors, point coordinates, member IDs and executable sampling method in witnesses.mjs. Sampled positive overlap rejects the individual trial path; sampled absence would not certify clearance. Distinguish these 4 positive cases from 1560 conservative noncertificates.

## D — disposition / minimum next work
R37-B PARTIAL/REVISE; material progress: candidate horizontal group motion and all four side-group internal sequences analytically certified, no final geometry change. Full 80-solid sequence NOT DEMONSTRATED: leg internal closure unresolved, staging not modeled, true CAD kernel/FCStd cross-readback NOT_RUN. No approved disc interface, E01 P2 or F01 disposition; A03 retained provisionally. Preserve current 6454fbd. Recommended next executor: Codex/local CAD kernel only if PM authorizes focused leg closure, using pinned STEP SHA, exact BREP, one representative leg first (symmetry not assumed for acceptance), local group splits and nonconvex collision with intermediate states, continuous swept validation or conservative certificates where valid; if found verify remaining legs and selected overall path, not R37-A static/contact checks. No redesign/CR until a bounded kernel result establishes need. Qualified independent reviewer and PM decide formal acceptance. 
Counts: 3 strategies / 12 screen cases; 8 selected external stages (7 nontrivial), 24 successful internal-side segments, 4 unresolved leg groups, 1560 conservative noncertified trials, 4 actual sampled collision witnesses, 4/4 controls. No new formal QA score. Zero geometry corrections; zero calculation bug-fix cycles (initial screen refined into evidence-recording detailed analysis, not a failed test correction); one analytical refinement, one supplemental witness study. R37-A previous 1 parser correction separate. No repeated prior R37-A checks. No physical validation, manufacturing, occupant use, Merge or downstream R38–R41; full R37/R36 and G1/G2/G3/G4 remain blocked pending existing gates.
