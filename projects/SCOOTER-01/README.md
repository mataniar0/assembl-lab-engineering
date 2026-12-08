# SCOOTER-01 — Retro pine-wood scooter

**Engineering archive status: DESIGN_ONLY / NO_CUT_RELEASE / NO_OCCUPANT_USE.**

This project preserves the user's latest engineering work for the stationary, learning/display wood scooter. Current integration: **V21.6**. The comprehensive engineering source package is stored in [archives/V21_6](archives/V21_6/).

## Components

- **A01** — two-part pine base with four integrated caster wings; center finger-joint seam; V21.3 width relief at narrow portions.
- **A02** — top structural bridge spanning the base seam, four bottom fingers; V21.6 revised web with nominal minimum 37.8 mm above base top and 60 mm at seam.
- **B01-L / B01-R** — two parallel curving body sides, each cut in multiple parts, deep step-through recess, raised/level seat pad, four fingers to base per side.
- **C01 / C02** — rounded solid-pine seat, hidden mortises and four loose tenons.
- **D01** — short front panel (129.2×33.6×20 mm).
- **D02** — rear seat panel (116.9×33.6×20 mm).
- **D03** — long front panel (320×33.6×20 mm); **physical interference/fit not confirmed**.
- **E01** — Ø22.3 mm wooden handlebar dowel.
- Four off-the-shelf casters nominally 70 mm tall (hole patterns and mounting plates not confirmed), decorative lamp.

## Stock and constraints

Pine boards: **300×180×20 mm** (10 known) and **340×80×20 mm** (2 known); solid wood only. No plywood. This is not an approved load-bearing seat or ride-on product.

## Source precedence

The archive contains 109 original files: a 34-solid STEP assembly, GLB preview, per-part CAD, SVG/DXF sheets and parts, QA and previews. Later revisions override only specified earlier parts: `V21_3_BASE_FIT` replaces A01 from V21.2; `V21_6_A02` replaces A02. **No unified post-patch nesting QA has been completed.** Do not send the archived sheet files directly to a laser/CNC machine without reconciliation, measured stock thickness, kerf/tool fit testing and independent QA.

The packaged full STEP is a visualization/design record; schematic wheels/lamp and the provisional D03 fitting do not prove physical manufacturability.

## Next engineering task

Rebuild one consistent V21.6 cut/nesting package with the latest A01/A02 patches, complete B01 finger-joinery QA, D03 clearance check and measured caster holes. Independent QA should follow before design release.
