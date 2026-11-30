# MEB-01 — current development status (30 Nov 2026)

**Current CAD candidate:** MEB-037-R1 B  
**Latest review handoff:** MEB-040 R2  
**Status:** DESIGN_ONLY / OWNER_APPROVAL_REPORTED / PARTIAL_ARCHIVE / INDEPENDENT_QA_PENDING  
**Tracking:** [Issue #125](https://github.com/mataniar0/assembl-lab-engineering/issues/125) · [Draft PR #128](https://github.com/mataniar0/assembl-lab-engineering/pull/128)

| Deliverable | State |
|---|---|
| CAD | 20 nominal product parts; lid skin and both lid ends changed, 17 retained |
| Static exported STEP | 20 valid solids; 190 pairs checked, zero positive-volume intersections above 0.0001 mm³; 20 named GLB bounding-box matches |
| Motion and assembly | Prior nominal rigid-body 0–110° screen and 26 path checks; documented limitations |
| Jig | Nominal curvature match PASS_BOUNDED; physical support not independently tested |
| Bending and physical verification | Owner reported successful bending including updated slits and subsequently reported approval and full verification; no specimen traceability or independent inspection evidence supplied |
| Independent QA | PENDING |
| Archive | Original 28-entry CAD ZIP rechecked locally on 30 Nov: CRC PASS, SHA-256 matches archived manifest; R2 ZIP SHA-256 matches its manifest |
| Repository completeness | Original binaries not uploaded; 7 original entries confirmed byte-identical in existing manifest, 4 other entries present but not byte-verified, 17 absent at last inventory |
| Nesting | Historical MEB-033 layout retained; not validated for R1 B. Later lid file differs from virtual R6 review record (42 vs 40 changed segments reported), equivalence not established |
| Release | No new production release; G4 BLOCKED |

## Current entry points

- [Candidate reconstruction and study](MEB-037/R1_LOCAL_STUDY/README_HE.md)
- [Candidate archive manifest](MEB-037/R1_LOCAL_STUDY/ARTIFACT_MANIFEST.json)
- [MEB-038 contact QA](MEB-038/MEB038_CONTACT_QA.json) and [jig QA](MEB-038/MEB038_JIG_CURVATURE_QA.json)
- [MEB-039 STEP readback](MEB-039/STEP_READBACK_QA.json)
- [MEB-040 handoff](MEB-040/README_HE.md), [owner report](MEB-040/OWNER_APPROVAL_REPORT.json), [R2 manifest](MEB-040/R2_HANDOFF_MANIFEST.json), [nesting compatibility](MEB-040/NESTING_COMPATIBILITY_HE.md)

This update records the current design and evidence only. No geometry changes, new layout, manufacturing exports, merge or site changes.

The following older status is retained for provenance; it is not the current assessment.

---

# MEB-01 status
**Source:** V8.2.2 at ebeefe308efaf80329e16e42a84d51557878fd58
**Task:** Issue16 / Draft PR17 · **Stage:** G0 REVIEW_REQUIRED (full approval BLOCKED) · **Production:** NOT_APPROVED

| Workstream | State | Evidence / next action |
|---|---|---|
| Source provenance | VERIFIED20/20 pinned blobs | reports/MEB-000-geometry.json; independent raw QA |
| Original DXF inspection | PARSED17/17, unitsmm | 14part definitions,2sheets,1coupon |
| MEB-000 contract | v0.2 REVIEW_REQUIRED |3owner-approved requirements, other geometry provisional |
| Coordinate-reference reconstruction |14DXF/SVG pairs, DESIGN_ONLY | Single measured-vertex model; not a high-level generative kernel |
| Owner target stock | FROZEN HEIGHT800×WIDTH440mm | Explicit chat decision2026-10-20 |
| Required opening | FROZEN110deg | Requirement only; continuous3D motion NOT_RUN |
| Existing6mm sheet versus target | FAIL,822×348mm | MEB-B01; new packing needed before G4 |
| Existing4mm sheet bbox versus target | PASS bounds only | No margins/kerf/manufacturing approval |
| Independent QA | COMPLETE for bounded reference evidence,94/100 | Separate raw reader63cases plus14SVG checks; full G0 approval withheld |
| Parametric design kernel | NOT_IMPLEMENTED | G1 separately authorized after G0 review |
| Measured thickness/kerf/bend/bond | NOT_RUN | G3 |
| Full solid assembly/motion | NOT_RUN | G2 |
| Manufacture/commercial release | NOT_APPROVED | G4/G5 |

**Historical56indices:**49scoped2D/intakePASS,7NOT_RUN, not56newPASS.
**New risk:** MEB-B12,~0.09975mm exterior web at3lid-skin slots.
**Open issues:** MEB-B01..MEB-B12. Requirements for B01/B02 resolved by owner;
remaining packing/motion evidence is still open. B09 datum/finished envelope needs
lead review. All11interface statuses remain OPEN;2D evidence does not promote gates.

**Next authorized action:** engineering lead reviews Draft PR17, proposed datum,
reference-evidence boundaries and B12. Propose scoped component tasks afterwards;
no automatic G1 start, merge, cutting or production approval.
