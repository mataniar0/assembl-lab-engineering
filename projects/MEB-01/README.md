# MEB-01 — Megillat Esther Box / Kופסת מגילת אסתר
**Stage:** MEB-000 source-reference verification complete / G0 REVIEW_REQUIRED · **Release:** DESIGN_ONLY

This project migrates the historical V8.2.2 Megillat Esther case into the reusable [Engineering Playbook](../../engineering-process/PLAYBOOK_HE.md) and [Codex Skill](../../.agents/skills/assembl-lab-product-engineering/SKILL.md). Do not silently replace the old CAD with drawings inferred from renders.

- Tracking: [Issue #16](https://github.com/mataniar0/assembl-lab-engineering/issues/16).
- Immutable legacy source: [site repo at pinned commit](https://github.com/mataniar0/assembl-lab-site/tree/ebeefe308efaf80329e16e42a84d51557878fd58/megillat_esther_box/v8_2_2).
- All 14 nominal per-part DXFs, 2 legacy cutting sheets, and 1 fit coupon remain in the source repository; all were retrieved and parsed without modifying source. This PR adds measured coordinate-reference reconstruction and independent QA, **not** a validated high-level parametric CAD kernel.
- G0 source of truth: `specifications/MEB-000/`.
- Records: [brief](BRIEF.md) · [status](STATUS.md) · [decisions](DECISIONS.md) · [legacy QA intake](specifications/MEB-000/QA_INTAKE.md) · [Codex handoff](specifications/MEB-000/CODEX_HANDOFF.md).

Do not confuse **source-reported 56 passing checks** with a newly completed independent QA. G1/G2/G3/G4 are not authorized by this intake.

## New verification
Owner requirements: HEIGHT800 × WIDTH440mm stock,110deg opening. See [delivery](reports/MEB-000-DELIVERY.md), [independent QA](reports/MEB-000-INDEPENDENT-QA.md), [run instructions](tools/README.md) and [proposed reference frame](proposals/G0-reference/FRAME_AND_LIMITS.md). Full G0 remains subject to lead review; G1/G2/G3/G4 are not authorized.

## Current engineering candidate — MEB-037-R1 B / MEB-040 R2 (2026-11-30)

**DESIGN_ONLY / OWNER_APPROVAL_REPORTED / PARTIAL_ARCHIVE / INDEPENDENT_QA_PENDING.**

- [Current status](STATUS.md) · [candidate archive](MEB-037/R1_LOCAL_STUDY/README_HE.md) · [artifact manifest](MEB-037/R1_LOCAL_STUDY/ARTIFACT_MANIFEST.json).
- The revised lid skin and two lid ends are the three changed parts. The other 17 product parts are retained. Exported STEP readback records 20 valid solids and 190 checked pairs with no positive-volume intersection above the stated threshold. See [MEB-039](MEB-039/STEP_READBACK_QA.json).
- [MEB-040 review handoff](MEB-040/README_HE.md) · [owner approval report](MEB-040/OWNER_APPROVAL_REPORT.json) · [R2 handoff manifest](MEB-040/R2_HANDOFF_MANIFEST.json).
- The owner reports physical verification including updated slits and approval. Independent evidence and specimen traceability remain pending; this report does not replace measured QA.
- The original CAD ZIP was locally rechecked (CRC and SHA-256 match). Its STEP/GLB/PNG binaries and ZIP have not been uploaded. Historical layouts remain unchanged and are not validated for the current candidate; see [nesting compatibility](MEB-040/NESTING_COMPATIBILITY_HE.md).
- [Issue #125](https://github.com/mataniar0/assembl-lab-engineering/issues/125) · [Draft PR #128](https://github.com/mataniar0/assembl-lab-engineering/pull/128). No production release, merge or site update.
