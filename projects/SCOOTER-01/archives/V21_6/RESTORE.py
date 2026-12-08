#!/usr/bin/env python3
"""Reconstruct V21.6 engineering ZIP from repository-stored binary parts."""
from pathlib import Path
import hashlib
import zipfile

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "SCOOTER_V21_6_ENGINEERING_BUNDLE.zip"
EXPECTED_SIZE = 4658167
EXPECTED_SHA256 = "ca8464ee7833c8c33eb1daefe7bf5938bf3c7f6b6acbac8efa37e9f708ad7a6a"
PARTS = [HERE / f"SCOOTER_V21_6_ENGINEERING_BUNDLE.zip.part{i:02d}" for i in range(1, 8)]

missing = [str(p) for p in PARTS if not p.is_file()]
if missing:
    raise FileNotFoundError("Missing archive pieces: " + ", ".join(missing))

with OUTPUT.open("wb") as out:
    for part in PARTS:
        with part.open("rb") as src:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                out.write(chunk)

if OUTPUT.stat().st_size != EXPECTED_SIZE:
    OUTPUT.unlink(missing_ok=True)
    raise ValueError("ZIP size mismatch")

digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
if digest != EXPECTED_SHA256:
    OUTPUT.unlink(missing_ok=True)
    raise ValueError(f"SHA256 mismatch: {digest}")

with zipfile.ZipFile(OUTPUT, "r") as archive:
    bad = archive.testzip()
    if bad:
        raise ValueError(f"ZIP integrity error in {bad}")
    print(f"Verified {len(archive.namelist())} entries")
print(f"Verified archive: {OUTPUT}")
