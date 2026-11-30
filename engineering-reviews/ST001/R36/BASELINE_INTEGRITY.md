# ST-001 R36 — Selected baseline integrity and evidence review

2026-11-30 | #137 | P0 | DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE

**PM disposition: PARTIAL / BLOCKED — INDEPENDENT_QA_PENDING.** R36-01 PASS; R36-02 evidence reconciliation complete, requirements closure pending; R36-03 professional review NOT_RUN. No score or independent GO asserted. R37 #139 remains blocked by predecessor.

## R36-01 — exact artifact integrity

Selected source commit `6454fbd54ef8417ad61887ca4a919b2662bb9b5d`, [PR #134](https://github.com/mataniar0/assembl-lab-engineering/pull/134), [owner decision](https://github.com/mataniar0/assembl-lab-engineering/pull/134#issuecomment-7186277034). R30 is historical DISPLAY_ONLY; no equivalence or B21 matching required. R35 historical addendum #133 remains separate. This report is stacked on #134, not main.

| Artifact | Bytes (computed, matching Git metadata) | SHA-256 computed | Git blob SHA-1 independently recomputed and matched |
|---|---:|---|---|
| [FCStd](../NATIVE_CAD_CANDIDATE/ST001_NATIVE_CAD_CANDIDATE_DESIGN_ONLY.FCStd) | 278466 | 9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a | 82db287302c20656ee3f01280c0c32e7ef7ced6d |
| [STEP](../NATIVE_CAD_CANDIDATE/ST001_NATIVE_CAD_CANDIDATE_DESIGN_ONLY.step) | 1658575 | 7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e | fd569cb9828dd5556ec5c77c7ecbca586d5c9429 |

Method: retrieved FCStd base64 at pinned commit, decoded bytes; STEP obtained via Git blob endpoint as ASCII text (all code points <=127). Computed SHA-256 and Git SHA-1 over blob header + bytes, confirmed byte lengths against pinned directory metadata. Both digest functions passed standard abc known-answer tests. Initial STEP contents API returned empty payload; blob route resolved it. No rebuild or CAD readback rerun. Source hashes in prior QA are reported, not newly recomputed. Prior [QA.json](../NATIVE_CAD_CANDIDATE/QA.json), [README](../NATIVE_CAD_CANDIDATE/README_HE.md), and rebuild script remain authoritative evidence within their scope.

## R36-02 — BOM reconciliation

Sources: [R18 BOM](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/evidence/BOM.csv), [layers](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/evidence/LAYERS.csv), [parameters](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/parameters.json), [R21 QA](https://github.com/mataniar0/assembl-lab-engineering/blob/b8bfe123f2a77c628f2730af3a9a1c08ed2e6843/engineering-reviews/ST001/R21_VISUAL/QA.json), [#126 requirements](https://github.com/mataniar0/assembl-lab-engineering/issues/126), candidate QA members.

| Family | Historical components | Historical layers | Active solids | Classification |
|---|---:|---:|---:|---|
| A01/A02 | 16 | 32 | 32 | leg wall layer review geometry |
| A03 | 12 | 12 | 12 | diaphragm review geometry; four middle positions provisional |
| A04 | 4 | 8 | 8 | bottom cap layer review geometry |
| B01 | 4 | 4 | 4 | upper rail review geometry |
| C01 | 8 | 16 | 16 | lower tie layer review geometry |
| E01 | 8 | 16 | 8 | gusset P1 review geometry; eight P2 layers omitted |
| F01 | 8 | 16 | 0 | undefined lock placeholders (not physical geometry) |
| Total | 60 | 104 | 80 | 52 represented historical component IDs; not an approved physical BOM |

72 features = 68 single-member features + 4 compounds of three solids each. Each compound contains B01 and two E01 P1 members; group containers add no physical solid; no Boolean union. All 80 mapped members originate from non-proxy review geometry; none identified as F01 reference-only placeholders. Individual layer/lamination vs final integrated component classification remains unresolved (especially E01/B01 and provisional A03); 80 is not a cutting-part count. E01 omitted set is P2 for both ends on all four sides, real historical review geometry, not proxies. R21 visual omission does not establish engineering deletion approval. F01 excluded set is P1/P2 for both ends on all four sides, eight undefined locking components; exclusion from scene is supported but requirement disposition remains open. No geometry change authorized.

Historical nominal review targets #126 and parameters: 400 mm body height, 50x50 mm horizontal leg section, birch nominal 4 mm per layer, double layers 4+4 where specified, 900x450 stock reference. R18 layer data A01/A02 Z=0..400; candidate source mapping preserves Z translations (zero). These are source-derived nominal dimensions, not new candidate measurements or actual stock measurements. Actual thickness, tolerances/kerf, final finished height including top disc, disc geometry/retention/interface and final layer grouping not frozen by selected CAD. Source expressly excludes top plate/seat/X; disc interface missing, not validated by baseline. Owner/qualified reviewer must reconcile requirements, distinguish reference vs final physical parts, and explicitly retain/revise/remove E01 P2 and F01 requirements; no silent assumptions.

## R36-03 — scoped evidence assessment (PM only, not professional independent QA)

Preserve existing reported 3,160 screened pairs, 500 Boolean checks, zero volume above 1e-5 mm³, 16 nominal face contacts (8 upper, 8 lower); FCStd readback 72 features and STEP 80 solids. Static BREP checks concern final positions and numerical threshold only; no proof of toleranced fit, continuity of assembly path, retention or strength. STEP fingerprint compares volumes/bounds, not complete per-part contour identity. Historical R18-A-FIX [delivery](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/DELIVERY_HE.md) reports 24/32 approach failures in that arrangement, not a candidate rerun or proof of impossibility. R21 carried these forward; no union or joint redesign. Candidate motion/assembly sequence NOT_RUN, physical validation NOT_RUN.

Qualified independent reviewer must review this exact baseline and confirm scope, BOM exceptions/requirements, intended physical grouping and whether any missing components block the bounded digital baseline. Then issue GO/REVISE/BLOCKED with evidence and applicable QA score (>=90 and no in-scope critical findings for GO). Outstanding digital checks for subsequent authorized R37: feasible continuous assembly sequence/insertion paths (including previous approach failure modes), component/contour identity, dimensional/fit/tolerance checks against approved requirements, provisional diaphragms and locking/disc interface disposition. Do not routinely repeat prior static tests; recheck only affected scope if requirements/geometry changes. No professional reviewer available in this session. No independent score assigned, no merge or release.

R36 correction cycles: 0 geometry, 0 report correction cycles at initial delivery; one alternate retrieval route for STEP, not a geometry correction. Prior candidate reported one software correction, zero geometry corrections; not R36. No new CAD tests run, no new geometry failure claimed. Known requirements gaps and independent review remain BLOCKED; G3/G4 remain blocked. No machine-ready SVG, nesting release or occupant use.

## R36-CLOSE — targeted requirements closure and reviewer handoff (2026-11-30)

Authority: [PM instruction](https://github.com/mataniar0/assembl-lab-engineering/pull/144#issuecomment-7278802805), [owner decision R18-B](https://github.com/mataniar0/assembl-lab-engineering/issues/126#issuecomment-7154969222), [R18-C review](https://github.com/mataniar0/assembl-lab-engineering/issues/126#issuecomment-7155023070). Same #137 / draft #144; pinned CAD 6454fbd unchanged. R36-01 PASS accepted by PM; R36-02 evidence accepted, requirement closure remains partial; R36-03 NOT_RUN. This is worker documentation, not an independent professional decision.

| Requirement | Disposition / evidence |
|---|---|
| Product configuration | Owner-approved permanent assembly; repeated disassembly not required; adhesive is permitted as an option; EB/FJ principles retained. Permission does not demonstrate adequate retention, bonding or joint integrity. |
| F01 (8 components, 16 placeholder layers) | No-F01 variant preferred for review only. Keep all F01 requirements in controlled historical BOM (60 components/104 layers); current CAD excludes the proxies. Qualified reviewer must decide whether separate locks may be removed and document retention/joint-integrity rationale. BLOCKED; no final omission approved. |
| E01 P2 (8 real historical gusset layers) | Retain in controlled BOM pending professional disposition. Current review geometry contains P1 only, not a final deletion or single-layer design approval. Qualified reviewer must retain/revise/remove P2 with evidence and specify final E01/B01 relationship and layer grouping. BLOCKED. |
| A03 diaphragms | Three per leg (12 total) provisionally retained per owner; four middle positions remain provisional and require review. No position changes. |
| Layer/component grouping | 80 review solids / 72 CAD features, 68 singles + four three-solid upper compounds; compounds are not unions. Historical groups and exceptions remain traceable; final physical component grouping and bonding/retention acceptance BLOCKED. |
| Body geometry and stock | Owner-confirmed 400 mm body reference and 50x50 mm horizontal section; nominal 4 mm stock, 4+4 laminations where specified, 900x450 mm stock reference from #126. No new measurements. Actual stock thickness, kerf, physical fit and physical performance remain G3 evidence; not established by R36. |
| Top/disc and total height | Current body-only reference has no X, upper plate or seat; owner discussions specify body-only 400 mm and disc added later. Earlier [R09 evidence](https://github.com/mataniar0/assembl-lab-engineering/issues/122#issuecomment-7129339817) records D01 support plate Ø250 x 4 mm and historical overall height 440 mm, not an approved wood-disc thickness or current interface. Prior conversational design target of 400 mm overall must be reconciled with the explicitly retained 400 mm body reference; do not equate them. Confirm final total height, intended support plate vs actual disc diameter/thickness, body independence requirement and attachment/retention interface in a controlled owner record. No new dimension adopted; BLOCKED. |

R37 risk register (carry forward only, not new candidate test failures): [R20 diagnostic classification](https://github.com/mataniar0/assembl-lab-engineering/issues/126#issuecomment-7155928752) documents 24 historical approach failures: 8 E01-only, 12 A01/A02-only, 4 A01/A02+A03; no F01 blocker. Existing static candidate results preserved unchanged. Review required for continuous assembly sequence, component/contour identity, local interfaces and toleranced digital fit; historical approach results do not prove all alternative sequences impossible. No routine static reruns.

Independent qualified reviewer: identity and qualifications NOT AVAILABLE; exact review scope to be the pinned CAD, existing static evidence, BOM exceptions, joint/layer/diaphragm requirements and remaining digital verification scope. Professional QA NOT_RUN, score NOT_ASSIGNED; GO requires documented qualified independent decision, applicable QA >=90/100 and zero in-scope critical findings. Owner must resolve disc/finished-height/interface requirements; qualified reviewer must resolve E01/F01/grouping/diaphragm and acceptance criteria. Worker recommendation: PARTIAL / REVISE / INDEPENDENT_QA_PENDING; #139 remains BLOCKED_BY_PREDECESSOR until scoped PM GO. No new issue, no geometry redesign, no new CAD tests, no merge, no physical validation or manufacturing release. Closure delta: one documentation update cycle, zero geometry/software correction cycles; no new geometry failures observed because no new geometry tests run. Codex NOT_NEEDED for documentation. G3/G4 remain blocked.
