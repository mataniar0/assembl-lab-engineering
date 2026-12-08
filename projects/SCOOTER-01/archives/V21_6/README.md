# V21.6 engineering archive — restore instructions

The archive is split into 7 **binary pieces** only to accommodate upload limits. All byte sequences were checked against their original Git blob hashes before commit.

## Recover the complete archive

Run from a checkout of this directory:

```sh
python3 RESTORE.py
```

This writes `SCOOTER_V21_6_ENGINEERING_BUNDLE.zip` in the same folder and verifies its SHA-256:

`ca8464ee7833c8c33eb1daefe7bf5938bf3c7f6b6acbac8efa37e9f708ad7a6a`

The ZIP contains 109 engineering source and supporting files, including the complete STEP assembly, GLB, SVG/DXF per part, nesting baselines, later revisions, reports and manifest.

**Important:** `cutting/reference_V21_2_UNPATCHED` is historical. Use the A01 patch in `cutting/patches/V21_3_BASE_FIT` and A02 patch in `cutting/patches/V21_6_A02`. Rebuild/validate a unified sheet layout before manufacture. The D03 panel is provisional and caster mounts have no verified bolt-patterns.

Status: **DESIGN_ONLY / NO_CUT_RELEASE / INDEPENDENT_QA_PENDING**.
