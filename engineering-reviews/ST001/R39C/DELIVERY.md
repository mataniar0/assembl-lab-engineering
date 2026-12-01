# ST-001 R39-C / CR-01 — perpendicular-profile CAD candidate

2026-12-01 · P0 · LEAN TASK PLANNING v2.0 · DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE

Assignment `ST001-R39C-CR01-A01`, attempt 01 · **REVISE / AWAITING_PM_REVIEW / INDEPENDENT_QA_PENDING**

**The CAD candidate preserves the 400 mm body height, all 48 rail/wall face contacts and the nominal continuous assembly trajectory. It loses the A03 shoulder seats, the planar bearing at the wall ends, and other local face contacts.** The result is a review candidate with measured blockers. [Issue #141](https://github.com/mataniar0/assembl-lab-engineering/issues/141) · [PM specification](https://github.com/mataniar0/assembl-lab-engineering/pull/147#issuecomment-7292605609) · [Owner approval](https://github.com/mataniar0/assembl-lab-engineering/issues/141#issuecomment-7292799562) · [RUNNING](https://github.com/mataniar0/assembl-lab-engineering/issues/141#issuecomment-7303512928)

## Source and method

Immutable reference `6454fbd54ef8417ad61887ca4a919b2662bb9b5d`, R39-B parent `8e64e779014635a0b2760a8dacda1e4b6990d1fd`, and R37-D trajectory `9bf917c69276eefdb522f22902da2fb4fd3efbd4`. The script verified the exact input byte counts and hashes from R36, read both sources in FreeCAD 1.0.0 / Open CASCADE 7.8.1, and mapped all 80 member IDs to the R39-A STEP inventory. The `members` section of [EVIDENCE.json](EVIDENCE.json) is the per-member change manifest, with source entity, feature, group, dimensions, volumes and two-format material deltas. The reference files remain in their original commit. [R39-B study](../R39B/DELIVERY.md) · [R37-D delivery](https://github.com/mataniar0/assembl-lab-engineering/blob/9bf917c69276eefdb522f22902da2fb4fd3efbd4/engineering-reviews/ST001/R37D/DELIVERY.md)

Each changed ply uses its existing stock frame and broad support planes. Its outer profile is the material common to the translated source contours across thickness. In 2D, the construction removes the bands swept by the edges of the starting section as it translates to the opposite face. A point lost from the starting polygon at any depth must cross that swept boundary. The selected profile is extruded 4 mm along the existing stock normal. For the 12 original blind pockets, the through-slot is the planar hull of the existing entrance and floor profiles. The source pocket sections translate between those convex outlines, so this preserves the full original void and makes it through-cut without moving the tab. This candidate choice prioritizes the existing external interfaces and staying inside the reference solids. It introduces no kerf allowance or fit tolerance.

## Measured acceptance

| Obligation | Result |
| --- | --- |
| C01 · Identity / BOM | 80/80 solids and 52 part groups. 52 changed A01–A04 layers and 28 frozen B01/C01/E01 members. |
| C02 · Perpendicular through-cut geometry | 80/80 in native and 80/80 in STEP. Each matched both cap profiles after a normal translation. Lateral normal dot against the stock normal was at most `3.40e-14`. Four A01 POS P2 plies have three through-holes each. All other plies have zero holes. |
| C03 · Frozen 28 | 28/28 matched in each format by member ID and vertex positions. Both directions of each geometry difference returned zero volume. |
| C04 · Body dimensions and bearing | Each leg spans nominal Z=0 to 400 mm within `4e-12 mm`. The 20 sampled horizontal sections measure 50 × 50 mm in the leg frame within `5e-11 mm`. The 12 A03 centers remain at 125/200/275 mm. Horizontal body envelope contracts by about 0.050 mm in each of X and Y. Planar floor contact per leg drops from 2,500.000 to 1,135.568 mm² and is carried by the A04 bottom ply. Planar wall contact at Z=0 and Z=400 falls from 1,346.409 mm² to zero per leg. **REVISE for end bearing.** Frozen B01 stays at its reference pose. |
| C05 · Backed through-slots | 12/12 fully backed by intact adjacent P1. The through-opening grows from 56.375 to 58.288 mm² to cover the translated recess. Each tab engages about 1.996 mm along the wall stock axis, with about 2.004 mm to the backing and 87.665 mm³ of tab inside the slot envelope. The nominal shoulder face falls from 86.048 mm² to zero at every interface and no planar tab/slot face contact was measured. **REVISE for seating and lateral retention.** |
| C06 · Local interfaces | 312 leg-internal pairs, all four legs, no candidate volumetric interference. 164 pairs lost or reduced face area, including 144 that lost positive face area entirely. All 64 A01/A02 corner layer-pair contacts lost planar face area. The 16 wall-lamination and four cap-lamination pairs still have face contact at reduced area. The ledger gives gaps and both areas for each pair. **REVISE for fit and bonding geometry.** |
| C07 · Rail/wall delta | 48/48 verified contacts are unchanged at working precision: 8 B01, 32 C01 and 8 E01 P1. Zero volumetric interference in these pairs. The frozen rail/E01 geometry retains its source relation. |
| C08 · Affected continuous trajectories | PASS for nominal clearance of the review model. OCCT material differences returned zero added volume at working precision for all 80 members in both readbacks. Of 69,520 pair–intervals per source, 61,204 involving changed members were re-evaluated by the containment bound below. The other 8,316 involve two frozen members. No unresolved intervals. Initial staging still has at least approximately 20 mm separation. |
| C09 · Export and readback | FCStd and STEP both reopened and matched to all 80 independently identified kernel solids. The evidence records output SHA-256 digests. |
| C10 · Controls and repairs | Four synthetic controls passed: common section, slot sweep, contact without penetration, and protrusion detection. One software validation correction and one preview correction, zero geometry correction cycles. |
| C11–C13 | Qualified independent QA pending. Physical tests, measured kerf/adhesive/load and production tolerances NOT_RUN. Full-body nesting and manufacturing release remain blocked. |

The C08 argument uses the same member translations and exact final poses as R37-D. For each pair and any time, the candidate intersection is contained within the baseline intersection plus any added material from the two members. The script recalculated each affected upper bound as the reference bound plus the two OCCT addition volumes for that format. The largest evaluated bound is `9.205e-6 mm³` in FCStd and `2.629e-6 mm³` in STEP against `1e-5 mm³` per pair. Source containment also preserves the lower bound on start separation. This conclusion is nominal at the working precision of the kernel and its source certificates. It addresses interference and applies independently of contact or retention. No existing isolated-leg or full-body trajectory sweep was repeated.

In native CAD, the design removes approximately 6,176.144 mm³ across the changed members. Minimum sampled horizontal section width and maximum height refer to geometry only. Positive engagement volume and backing coverage establish where material lies. They support neither structural adequacy nor a verified glue load path. The loss of shoulder and bearing is the reason for REVISE.

## Reproduce and review

```sh
git fetch origin review/st001-r37a-readonly-139
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 \
  engineering-reviews/ST001/R39C/study.py --out /tmp/st001-r39c
```

The script requires access to the pinned CAD, R39-B, R37-C B1 and R37-D commit objects. The first invocation generated and reopened both CAD files, then stopped when the dimension routine did not receive its stock-frame input. After supplying that argument the validation completed. The comparison preview was corrected to clear its headings and was rendered locally for review. **Two software correction cycles total, zero geometry correction cycles.** The delivered CAD is the validated geometry. [Study](study.py) · [FCStd review candidate](ST001_R39C_CR01_CANDIDATE_DESIGN_ONLY.FCStd) · [STEP review candidate](ST001_R39C_CR01_CANDIDATE_DESIGN_ONLY.step) · [Comparison preview](COMPARISON_REVIEW.svg) · [Evidence and manifest](EVIDENCE.json)

**PM decision required.** Decide whether to retain the reference geometry with secondary processing or authorize a focused change to the affected shoulder, corner and bearing interfaces. The combination of a tilted stock normal and perpendicular extrusion leaves the wall footprint without a horizontal contact face at its extreme Z in this candidate, even when total height stays 400 mm. Retaining the original horizontal end-bearing surfaces would require a separate interface or processing decision. The assignment stops at this draft. No gate release, merge or manufacturing authorization.
