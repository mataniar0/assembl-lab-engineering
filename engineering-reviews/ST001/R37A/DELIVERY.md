# ST-001 R37-A — read-only CAD diagnostics
2026-11-30 | #139 | P0 | DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE
**Diagnostic delivery COMPLETE within the stated STEP analytic scope; design disposition REVISE / full R37 BLOCKED / INDEPENDENT_QA_PENDING.** No qualified independent review claimed.

## Authority and input
[PM bounded authorization](https://github.com/mataniar0/assembl-lab-engineering/pull/144#issuecomment-7279165139) and [#139](https://github.com/mataniar0/assembl-lab-engineering/issues/139). CAD pinned at 6454fbd54ef8417ad61887ca4a919b2662bb9b5d; report branch stacked on R36 head 8a4f886483c0f44468113b518dc5a287edac7299. Exact [STEP](https://github.com/mataniar0/assembl-lab-engineering/blob/6454fbd54ef8417ad61887ca4a919b2662bb9b5d/engineering-reviews/ST001/NATIVE_CAD_CANDIDATE/ST001_NATIVE_CAD_CANDIDATE_DESIGN_ONLY.step) obtained directly from Git blob fd569cb9828dd5556ec5c77c7ecbca586d5c9429, ASCII length 1658575 matching R36 verified size; R36 SHA-256 7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e carried forward, not recomputed. No source CAD rewritten. FCStd kernel readback NOT_RUN (no accessible direct file bridge to local kernel); this report analyzes the actual STEP geometry, not recreated geometry or previous QA values. FreeCAD export header: OCCT STEP processor 7.8; calculation tool: JavaScript V8 runtime (exact runtime version not exposed), direct AP214 entity parser, no CAD kernel execution.

Parsed 33,596 STEP entities; confirmed 72 assembly item transformations identity, millimetre length units. Follow PRODUCT → PRODUCT_DEFINITION_FORMATION → PRODUCT_DEFINITION → PRODUCT_DEFINITION_SHAPE → SHAPE_DEFINITION_REPRESENTATION → MANIFOLD_SOLID_BREP → CLOSED_SHELL → ADVANCED_FACE → FACE_BOUND → EDGE_LOOP → ORIENTED_EDGE → EDGE_CURVE → VERTEX_POINT → CARTESIAN_POINT. Relevant faces PLANEs, edges LINEs. Groups mapped by product label and solid order/vertical bounds (B01 high solid, E01 low solids at matching endpoints); all four groups preserve three separate solids. Prior static checks and hashes not rerun.

## A — body and B01 height, direct measurement
32 A01/A02 wall solids: Zmin=0, Zmax=400 mm in every case. Four B01 solids: Zmin=337.901, Zmax=398.602 mm. Delta 1.398 mm on all four sides. STEP vertex extrema exact to exported precision, as all relevant edges and faces planar/linear. Owner body-only 400 mm target confirmed; no statement on disc actual contact or overall height because disc is not modeled. Flat underside at Z=400 would be above B01 by 1.398 mm where their footprints coincide. This is a nominal support-interface discrepancy for reviewer/owner disposition, not an approved adjustment.

## B — eight direct E01 P1–B01 interfaces
Horizontal B01 bottom / E01 top faces at Z=337.901. Planar XY polygon intersection (Sutherland–Hodgman convex clipping, shoelace area); projected area equals actual planar area. Zero plane gap, positive common area, zero positive-volume intersection from nonoverlapping interior Z intervals. No tolerance/strength acceptance implied. Face IDs below are STEP entity identifiers, not FreeCAD face indices. Areas rounded to 6 decimals.

| Side/end | B01 solid | E01 solid | B01/E01 face IDs | gap mm | area mm² | volume overlap mm³ |
|---|---:|---:|---|---:|---:|---:|
| 1/1 | 31993 | 32143 | 31995 / 32185 | 0 | 236.936210 | 0 |
| 1/2 | 31993 | 32260 | 31995 / 32302 | 0 | 236.936210 | 0 |
| 2/1 | 32396 | 32546 | 32398 / 32588 | 0 | 236.936210 | 0 |
| 2/2 | 32396 | 32663 | 32398 / 32705 | 0 | 236.936210 | 0 |
| 3/1 | 32799 | 32949 | 32801 / 32991 | 0 | 236.936210 | 0 |
| 3/2 | 32799 | 33066 | 32801 / 33108 | 0 | 236.936210 | 0 |
| 4/1 | 33202 | 33352 | 33204 / 33394 | 0 | 236.936210 | 0 |
| 4/2 | 33202 | 33469 | 33204 / 33511 | 0 | 236.936210 | 0 |

Each gusset top area approximately 236.936229 mm²; tiny clipped difference ~0.0000195 mm² due to exported coordinates. Separate previously reported gusset-to-leg area ~198.727 mm² is not this interface. Direct nominal contact confirmed 8/8; no union, no authorization to omit E01 P2, no new joint design.

## C — assembly risks, direct STEP interior-witness diagnostic
Historical source [R18 QA](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/evidence/QA.json) and [sweep implementation](https://github.com/mataniar0/assembl-lab-engineering/blob/f6d732ecf589eda71853d0c3f54d7ae65bcdbed2/engineering-reviews/ST001/R18A_FIX/qa.py). R18 tested swept hulls, not endpoints alone. Current method is not a sweep-volume calculation: diagnostic virtual translations of B01 alone or C01 side members, with remaining named leg walls/diaphragms and E01 (for B01) fixed in final positions. No CAD file/geometry modification. AABB intersection grid, strict interior point test using odd/even ray crossings through STEP planar face polygons (holes via parity); reject near planes/bounds or duplicate crossing parameters at 1e-5 mm. Ray (1,0.371390676,0.217328312). Grid fractions 0.5,0.25,0.75,0.125,0.375,0.625,0.875 per axis. A positive witness shows the two interiors intersect at that translation; absence of witness does not establish clearance. Not exhaustive, no Boolean overlap volume, no arbitrary-order path claim.

All four sides have direct positive witnesses at each local offset:
| side | B01 down 12: E01 witness XYZ mm | B01 up 12: wall witness | C01 up 12: wall witness |
|---|---|---|---|
| 1 | (37.040354,-103.649854,331.901) | (17.267689,-123.086410,374.9505) | (142.783344,-18.582054,180.95075) |
| 2 | (103.649854,37.040354,331.901) | (123.086410,17.267689,374.9505) | (18.582054,142.783344,180.95075) |
| 3 | (-37.040354,103.649854,331.901) | (-17.267689,123.086410,374.9505) | (-142.783344,18.582054,180.95075) |
| 4 | (-103.649854,-37.040354,331.901) | (-123.086410,-17.267689,374.9505) | (-18.582054,-142.783344,180.95075) |

Witness names: B01_SIDEi_1_P1 vs E01_SIDEi_END1_P1 (down); B01_SIDEi_1_P1 vs A01_LEGi_POS_P1 (up); C01_SIDEi_1_P2 vs A02_LEG(next i)_POS_P1 (up). Each side local diagnostics found 2 E01, 2 wall and 5 C01/wall member-pair witnesses respectively (36 total member-pair witnesses; not additional independent path tests).

All 12 corresponding extended straight vertical paths also include the obstructed +/-12 mm sample (historical offsets -336.901, +63.099, +277.575 mm). Extended endpoint samples alone yielded no witness and do not establish clearance. Thus **24/24 historical failed straight approach configurations are corroborated as obstructed in the selected CAD under the fixed-final-neighbor assumption**: 12 direct local configurations and 12 containing those local obstructions. No assertion that a different assembly order, group insertion, rotation or path is impossible.

### A03 HIGH vs MID — supplemental current CAD diagnostics
All 12 A03 Z ranges directly read: LOW 123..127, MID 198..202, HIGH 273..277 mm, four each. For each side, 4 C01 layers × 2 adjacent diaphragms at each level; sample translations centered at equal mid-Z, plus/minus 15 and 25 mm, within historical extended upper approach. Grid XY fractions as above plus 0.0625,0.9375; Z fractions 0.5,0.25,0.75. Interior tests required parity agreement for both rays (1,0.371390676,0.217328312) and (-0.218384,1,0.417312).

HIGH: 32/32 member/adjacent-diaphragm pairs produced positive interior witnesses, 40 attempted offsets total (10 per side). E.g. side 1 C01_SIDE1_1_P1 vs A03_LEG1_HIGH_P1 at dz=121.2245, point (21.515435,-147.414864,274). Other side examples for the same pair pattern: side 2 (147.414864,21.515435,274), side 3 (-21.515435,147.414864,274), side 4 (-147.414864,-21.515435,274). Some C01_SIDEi_2_P1 vs adjacent next-leg HIGH witnesses occur at +136.2245. HIGH risk independently corroborated on 4/4 sides, within the extended C01 configurations already counted.
MID: 0 positive witnesses among 160 sampled member-pair/offset attempts (40 per side), not an exhaustive test. Four MID position/clearance assessments remain INCONCLUSIVE, not PASS. Retain 12 A03 provisionally. HIGH/MID distinction preserved; no removal/movement.

## D — counts, limits, disposition
Primary reporting units (not a new global QA suite): 36 height measurements + 8 direct interface checks successful; 24 straight-path risk cases obstructed (12 direct local, 12 by inclusion of local sample), 4 MID side assessments inconclusive = 72 units. HIGH supplemental 4/4 side risk corroboration and 32 member-pair witnesses not counted again in 72. A03 12 height ranges supplemental. Endpoint samples are diagnostic only. No repeated R35 global static checks. No new source geometry corrections, no software in repository changed; one calculation-script correction cycle (initial parser rejected a line break before closing STEP entity parenthesis; corrected whitespace parsing and reran only unfinished diagnostic). Zero geometry correction cycles. No formal QA score assigned; qualified independent QA NOT_RUN. Continuous complete assembly sequence, alternative insertion/rotation paths, full collision sweep volumes, FCStd kernel comparison, fit/kerf, physical validation NOT_RUN; G1/G2 not released; G3/G4 blocked.

Recommended: preserve current CAD; owner/reviewer resolve disc support/reference and 1.398 mm discrepancy; qualified reviewer disposition E01 P2 and F01 retention, confirm A03 positions/grouping. Subsequent authorized R37 to check continuous alternative assembly sequence with intermediate states and local toleranced interfaces, no static full sweep repetition. Codex NOT_NEEDED for completed STEP diagnostics; use only if exact CAD-kernel sweep/FCStd comparison is required and unavailable directly. No redesign, no SVG/nesting, no merge or downstream R38 start. R36 and full R37 remain blocked.
