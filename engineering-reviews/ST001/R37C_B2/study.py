#!/usr/bin/env python3
"""Extend the pinned B1 swept-volume method to isolated legs L2, L3 and L4."""
import argparse
from collections import Counter
import contextlib
import hashlib
import importlib.util
from itertools import combinations
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

B1_COMMIT = "465875cfe06a6c5db5520e23edd17d5a439005c2"
B1_DIR = "engineering-reviews/ST001/R37C_B1"
B1_EVIDENCE = B1_DIR + "/EVIDENCE.json"
B1_SHA256 = {
    "study.py": "6a51aaf2662ed35e5adae3580ef0a328141ee34278e7f2f69d7c93a0ea27c1ec",
    "EVIDENCE.json": "8e4552e22fd8360240596cef911081901b9f3279179c8d4147b2c35e9ebd9bbd",
}
LEGS = ("L2", "L3", "L4")
LABEL_RE = re.compile(r"^A0[1-4]_LEG([234])_")
WALLS = ("A01_NEG", "A01_POS", "A02_NEG", "A02_POS")
SOURCES = ("FCStd", "step")
DIRECTION_EPS = 1e-6
CANDIDATE_MOTION_SAMPLES = (0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0)


def load_b1():
    # Load the unchanged sibling study after verifying the exact approved bytes.
    path = Path(__file__).resolve().parent.parent / "R37C_B1" / "study.py"
    b1_source = path.read_bytes()
    if hashlib.sha256(b1_source).hexdigest() != B1_SHA256["study.py"]:
        raise RuntimeError("B1 study checksum mismatch")
    # Compile these verified bytes directly so a cached module cannot substitute for them.
    spec = importlib.util.spec_from_file_location("r37c_b1", path)
    b1 = importlib.util.module_from_spec(spec)
    exec(compile(b1_source, str(path), "exec"), b1.__dict__)
    raw = b1.git_blob(B1_COMMIT, B1_EVIDENCE)
    b1.require(hashlib.sha256(raw).hexdigest() == B1_SHA256["EVIDENCE.json"],
               "B1 evidence checksum mismatch")
    evidence = json.loads(raw)
    b1.require(evidence["decision"] == "GO" and evidence["cad_commit"] == b1.CAD_COMMIT and
               evidence["thresholds"] == thresholds(b1) and len(evidence["controls"]) == 6 and
               all(control["status"] == "PASS" for control in evidence["controls"].values()),
               "B1 evidence prerequisites did not pass")
    return b1, evidence


def thresholds(b1):
    return {"volume_mm3": b1.VOLUME_EPS, "geometry_mm": b1.GEOMETRY_EPS,
            "thin_face_sweep_thickness_mm": b1.TANGENT_THICKNESS}


def leg_member(reference_label, leg):
    return reference_label.replace("_LEG1_", "_LEG" + leg[1:] + "_", 1)


def wall_member(side, leg):
    family, sign = side.split("_")
    return f"{family}_LEG{leg[1:]}_{sign}"


def read_source(b1, path):
    native = path.suffix == ".FCStd"
    doc = b1.App.openDocument(str(path)) if native else b1.App.newDocument("R37C_B2_STEP")
    try:
        if not native:
            b1.Import.insert(str(path), doc.Name)
        members = {leg: {} for leg in LEGS}
        for obj in doc.Objects:
            match = LABEL_RE.match(obj.Label)
            if not match:
                continue
            leg = "L" + match[1]
            entry = {"object_name": obj.Name, "id": obj.Label,
                     "source_members": list(getattr(obj, "SourceMembers", [])),
                     "shape": obj.Shape.copy() if hasattr(obj, "Shape") else None}
            members[leg].setdefault(obj.Label, []).append(entry)
        return members
    finally:
        b1.App.closeDocument(doc.Name)


def placement(b1, shape):
    return {"translation_xyz_mm": b1.vec(shape.Placement.Base),
            "rotation_xyzw": list(shape.Placement.Rotation.Q)}


def compare_readbacks(b1, expected, readbacks):
    solids = {ext: {} for ext in SOURCES}
    inventory = {}
    for ext in SOURCES:
        actual = readbacks[ext]
        b1.require(set(actual) == expected,
                   f"{ext} inventory mismatch. Missing {sorted(expected - set(actual))}, "
                   f"unexpected {sorted(set(actual) - expected)}")
        for key in sorted(expected):
            b1.require(len(actual[key]) == 1, f"{ext} duplicate member: {key}")
            entry = actual[key][0]
            wrapper = entry["shape"]
            b1.require(ext != "FCStd" or entry["source_members"] == [key],
                       f"{ext} source member mismatch: {key}")
            b1.require(wrapper is not None and len(wrapper.Solids) == 1 and wrapper.isValid(),
                       f"{ext} invalid or missing solid: {key}")
            # A CAD feature can wrap its sole solid in a Compound without CenterOfMass.
            # A FreeCAD subshape retains the wrapper's accumulated world placement.
            shape = wrapper.Solids[0]
            b1.require(shape.isClosed() and shape.isValid() and math.isfinite(shape.Volume) and
                       shape.Volume > 0 and all(len(getattr(shape, k)) == len(getattr(wrapper, k))
                                                for k in ("Faces", "Edges", "Vertexes")),
                       f"{ext} not a complete single closed solid: {key}")
            b1.require(all(isinstance(face.Surface, b1.Part.Plane) for face in shape.Faces) and
                       all(isinstance(edge.Curve, b1.Part.Line) for edge in shape.Edges),
                       f"{ext} unsupported sweep geometry: {key}")
            solids[ext][key] = shape
            inventory.setdefault(key, {})[ext] = {
                "object_name": entry["object_name"], "source_members": entry["source_members"],
                "faces": len(shape.Faces), "edges": len(shape.Edges), "vertices": len(shape.Vertexes),
                "volume_mm3": shape.Volume, "bounds_xyzxyz_mm": b1.bounds(shape),
                "source_wrapper_type": wrapper.ShapeType, "source_wrapper_placement": placement(b1, wrapper),
                "source_placement": placement(b1, shape),
            }

    for key in sorted(expected):
        a, b = (solids[ext][key] for ext in SOURCES)
        record = inventory[key]
        b1.require(all(record["FCStd"][k] == record["step"][k]
                       for k in ("faces", "edges", "vertices")), f"topology count mismatch: {key}")
        vertex_delta = b1.vertex_delta(b1.vertex_coords(a), b1.vertex_coords(b))
        volume_delta = abs(a.Volume - b.Volume)
        b1.require(vertex_delta <= b1.GEOMETRY_EPS and volume_delta <= b1.VOLUME_EPS,
                   f"source geometry/pose mismatch: {key}, dXYZ={vertex_delta}, dV={volume_delta}")
        unmatched = list(b.Faces)
        for face in a.Faces:
            match = next((i for i, other in enumerate(unmatched) if b1.face_matches(face, other)), None)
            b1.require(match is not None, f"unmatched face wires at source pose: {key}")
            unmatched.pop(match)
        record["max_global_vertex_delta_mm"] = vertex_delta
        record["volume_delta_mm3"] = volume_delta
    return solids, inventory


def projected_range(b1, shape, axis):
    coords = [p.dot(axis) for p in b1.vertex_coords(shape)]
    return min(coords), max(coords)


def derive_wall_directions(b1, leg, solids):
    directions, evidence = {}, {}
    core = solids[leg_member("A03_LEG1_MID_P1", leg)].CenterOfMass
    for side in WALLS:
        wall = wall_member(side, leg)
        p1, p2 = (solids[wall + "_P" + ply] for ply in ("1", "2"))
        n1, n2 = (max(s.Faces, key=lambda f: f.Area).normalAt(0, 0) for s in (p1, p2))
        b1.require(n1.cross(n2).Length <= DIRECTION_EPS, f"nonparallel wall plies: {wall}")
        if n1.dot(p1.CenterOfMass - p2.CenterOfMass) < 0:
            n1 = -n1
        p1_range, p2_range = (projected_range(b1, s, n1) for s in (p1, p2))
        b1.require(abs(p1_range[0] - p2_range[1]) <= b1.GEOMETRY_EPS and
                   p2_range[0] - core.dot(n1) > b1.GEOMETRY_EPS,
                   f"wall layer order or outward direction unresolved: {wall}")
        horizontal = b1.V(n1.x, n1.y, 0)
        b1.require(horizontal.Length > DIRECTION_EPS, f"undefined horizontal direction: {wall}")
        directions[side] = horizontal.normalize()
        evidence[side] = {"members": [wall + "_P1", wall + "_P2"],
                          "outward_plane_normal": b1.vec(n1),
                          "outward_horizontal_unit_vector": b1.vec(directions[side]),
                          "ply_projected_intervals_mm": [p1_range, p2_range],
                          "core_projection_mm": core.dot(n1),
                          "ply_normal_cross_length": n1.cross(n2).Length}
    return directions, evidence, core


def checked_basis(b1, directions):
    x, y, z = directions["A01_POS"], directions["A02_POS"], b1.V(0, 0, 1)
    determinant = x.cross(y).dot(z)
    b1.require(all(abs(v.Length - 1) <= DIRECTION_EPS for v in (x, y)) and
               abs(x.dot(y)) <= DIRECTION_EPS and
               (x + directions["A01_NEG"]).Length <= DIRECTION_EPS and
               (y + directions["A02_NEG"]).Length <= DIRECTION_EPS and
               abs(determinant - 1) <= DIRECTION_EPS,
               f"wall axes are not an orthonormal right-handed basis, determinant {determinant}")
    return (x, y, z), determinant


def transport(vector, reference, target):
    return sum((axis * vector.dot(old) for old, axis in zip(reference, target)), target[0]*0)


def adapter_controls(b1):
    target = {"A01_POS": b1.V(0, 1, 0), "A01_NEG": b1.V(0, -1, 0),
              "A02_POS": b1.V(-1, 0, 0), "A02_NEG": b1.V(1, 0, 0)}
    identity = (b1.V(1, 0, 0), b1.V(0, 1, 0), b1.V(0, 0, 1))
    axes, det = checked_basis(b1, target)
    mapped = transport(b1.V(2, 3, 4), identity, axes)
    b1.require((mapped - b1.V(-3, 2, 4)).Length <= DIRECTION_EPS,
               "signed rotation control failed")
    target["A02_POS"], target["A02_NEG"] = target["A02_NEG"], target["A02_POS"]
    try:
        checked_basis(b1, target)
    except RuntimeError as exc:
        mirror = str(exc)
    else:
        raise RuntimeError("reflected frame control was accepted")
    return {"signed_rotation": {"status": "PASS", "determinant": det, "mapped": b1.vec(mapped)},
            "reflected_frame": {"status": "PASS", "rejection": mirror}}


def candidate(b1, b1_evidence, leg, solids):
    proof = b1_evidence["continuous_candidate"]
    order = proof["disassembly_segment_order"]
    ref_moves = proof["segments"][order[0]]["FCStd"]["increment_xyz_mm"]
    ref_directions = {side: b1.V(*ref_moves[wall_member(side, "L1") + "_P1"]).normalize()
                      for side in WALLS}
    reference, _ = checked_basis(b1, ref_directions)

    directions, axes, metadata = {}, {}, {}
    for ext in SOURCES:
        directions[ext], wall_record, core = derive_wall_directions(b1, leg, solids[ext])
        axes[ext], determinant = checked_basis(b1, directions[ext])
        metadata[ext] = {"basis_columns_XYZ": [b1.vec(v) for v in axes[ext]],
                         "determinant": determinant, "reference_point_xyz_mm": b1.vec(core),
                         "walls": wall_record}
    max_delta = max((directions["FCStd"][key] - directions["step"][key]).Length for key in WALLS)
    b1.require(max_delta <= DIRECTION_EPS, f"source frame mismatch: {max_delta}")
    delta_from_native = max((transport(ref_directions[key], reference, axes["FCStd"]) -
                             directions["FCStd"][key]).Length for key in WALLS)
    b1.require(delta_from_native <= DIRECTION_EPS, "transported path does not follow actual walls")

    moves = []
    for stage in order:
        prior = proof["segments"][stage]
        b1.require(all(prior[ext]["status"] == "CONTINUOUS_CLEAR" for ext in SOURCES) and
                   prior["FCStd"]["increment_xyz_mm"] == prior["step"]["increment_xyz_mm"],
                   f"conflicting B1 trajectory evidence: {stage}")
        increments = {leg_member(key, leg): transport(b1.V(*d), reference, axes["FCStd"])
                      for key, d in prior["FCStd"]["increment_xyz_mm"].items()}
        moves.append((stage, increments))
    metadata["max_direction_delta_between_sources"] = max_delta
    metadata["max_transported_delta_from_actual_native_wall"] = delta_from_native
    return moves, metadata


def verify_segment(b1, solids, offsets, increments, spot_time):
    placed = {key: b1.translated(shape, offsets[key]) for key, shape in solids.items()}
    counts, checks, spots = Counter(), [], []
    for a, b in combinations(sorted(placed), 2):
        delta = increments[a] - increments[b]
        counts["moving_relative_pairs"] += bool(delta.Length)
        check = {"pair": [a, b], "relative_translation_xyz_mm": b1.vec(delta)}
        try:
            check.update(b1.pair_sweep(placed[a], placed[b], delta, counts))
            if check["upper_mm3"] <= b1.VOLUME_EPS:
                check["status"] = "CONTINUOUS_CLEAR"
            else:
                check["status"] = "UNRESOLVED_OR_OBSTRUCTED"
                check["pose_witnesses"] = []
                for t in CANDIDATE_MOTION_SAMPLES:
                    overlap = b1.pose_overlap(placed[a], placed[b], delta*t)
                    if overlap > b1.VOLUME_EPS:
                        check["pose_witnesses"].append({"t": t, "common_mm3": overlap})
                if check["pose_witnesses"] or check["initial_mm3"] > b1.VOLUME_EPS:
                    check["status"] = "FAIL_COLLISION"
        except (RuntimeError, b1.Part.OCCError) as exc:
            check.update(status="UNRESOLVED", error=str(exc))
        checks.append(check)
        if spot_time is not None and delta.Length:
            try:
                moving = b1.translated(placed[a], delta*spot_time)
                stationary = placed[b]
                gap = b1.aabb_gap(b1.bounds(moving), b1.bounds(stationary))
                common = b1.pose_overlap(moving, stationary, b1.ZERO) if gap <= b1.GEOMETRY_EPS else 0.0
                spots.append({"pair": [a, b], "common_mm3": common,
                              "method": "AABB" if gap > b1.GEOMETRY_EPS else "OCCT_common",
                              "status": "PASS" if common <= b1.VOLUME_EPS else "FAIL_COLLISION"})
            except (RuntimeError, b1.Part.OCCError) as exc:
                spots.append({"pair": [a, b], "status": "UNRESOLVED", "error": str(exc)})
    result = {"status": "CONTINUOUS_CLEAR" if all(c["status"] == "CONTINUOUS_CLEAR" for c in checks)
              else "UNRESOLVED_OR_OBSTRUCTED", "counts": dict(counts), "pairs": checks}
    if spot_time is not None:
        result["sampled_intermediate"] = {"t": spot_time, "pairs": spots, "status":
                                          "PASS" if all(s["status"] == "PASS" for s in spots)
                                          else "UNRESOLVED_OR_OBSTRUCTED"}
    return result


def check_separation(b1, solids, offsets):
    placed = {key: b1.translated(shape, offsets[key]) for key, shape in solids.items()}
    boxes = {key: b1.bounds(shape) for key, shape in placed.items()}
    checks = []
    for a, b in combinations(sorted(placed), 2):
        row = {"pair": [a, b]}
        gap = b1.aabb_gap(boxes[a], boxes[b])
        try:
            if gap > b1.GEOMETRY_EPS:
                row.update(distance_lower_bound_mm=gap, method="AABB")
            else:
                gap = placed[a].distToShape(placed[b])[0]
                common = b1.pose_overlap(placed[a], placed[b], b1.ZERO)
                row.update(distance_lower_bound_mm=gap, method="OCCT_distance_and_common",
                           common_mm3=common)
            b1.require(math.isfinite(gap), "nonfinite endpoint distance")
            row["status"] = ("PASS" if gap > b1.GEOMETRY_EPS and
                             row.get("common_mm3", 0.0) <= b1.VOLUME_EPS else "FAIL_CLOSE_OR_OVERLAP")
        except (RuntimeError, b1.Part.OCCError) as exc:
            row.update(status="UNRESOLVED", error=str(exc))
        checks.append(row)
    passed = all(row["status"] == "PASS" for row in checks)
    return {"pairs": checks, "status": "PASS" if passed else "UNRESOLVED_OR_OBSTRUCTED",
            "minimum_lower_bound_mm": min(row["distance_lower_bound_mm"] for row in checks)
            if passed else None}


def run_candidate(b1, solids, moves):
    keys = sorted(solids["FCStd"])
    offsets = dict.fromkeys(keys, b1.ZERO)
    vertices, segments = [offsets], []
    for name, increments in moves:
        b1.require(set(increments) == set(keys), f"incomplete segment inventory: {name}")
        segments.append({"name": name,
                         "start_offsets_xyz_mm": {k: b1.vec(v) for k, v in offsets.items()},
                         "increment_xyz_mm": {k: b1.vec(v) for k, v in increments.items()},
                         "readbacks": {
                             ext: verify_segment(b1, solids[ext], offsets, increments,
                                                 0.25 if ext == "step" else None)
                             for ext in SOURCES}})
        offsets = {k: offsets[k] + increments[k] for k in keys}
        vertices.append(offsets)
    endpoints = {ext: check_separation(b1, solids[ext], offsets) for ext in SOURCES}

    # Reverse the same continuous parameterization, with zero-offset as the exact final vertex.
    reverse_errors = []
    for start, end, (name, increments) in zip(reversed(vertices[1:]), reversed(vertices[:-1]),
                                               reversed(moves)):
        err = max((start[k] - increments[k] - end[k]).Length for k in keys)
        reverse_errors.append({"reverse_of": name, "max_offset_error_mm": err})
    final_offsets = vertices[0]
    final_error = max(v.Length for v in final_offsets.values())
    closure = all(test["max_offset_error_mm"] <= b1.GEOMETRY_EPS for test in reverse_errors)
    exact_final_pose = final_error == 0.0 and closure
    continuous = all(seg["readbacks"][ext]["status"] == "CONTINUOUS_CLEAR"
                     for seg in segments for ext in SOURCES)
    sampled_clear = all(seg["readbacks"]["step"]["sampled_intermediate"]["status"] == "PASS"
                        for seg in segments)
    return {"decision": "GO" if continuous and sampled_clear and exact_final_pose and
            all(r["status"] == "PASS" for r in endpoints.values()) else "REVISE",
            "segments_in_disassembly_order": segments, "separated_scene": endpoints,
            "separated_offsets_xyz_mm": {k: b1.vec(v) for k, v in offsets.items()},
            "assembly_reverse_pose_checks": reverse_errors,
            "final_pose_exact_zero_source_offset": exact_final_pose,
            "max_final_pose_offset_mm": final_error}


def run():
    result = {"scope": "ST-001 R37-C B2, isolated leg internals only", "legs": {},
              "prior_B1": {"commit": B1_COMMIT, "sha256": B1_SHA256,
                           "L1_runs": 0, "prior_direction_trials_repeated": 0},
              "b2_correction_cycles": {"software": 1, "geometry": 0, "environment": 0}}
    try:
        b1, b1_evidence = load_b1()
        result["prior_B1"]["retained_controls"] = sorted(b1_evidence["controls"])
        result["adapter_controls"] = adapter_controls(b1)
        result["kernel"] = {"FreeCAD": b1.App.Version(), "OCCT": b1.Part.OCC_VERSION,
                            "Python": platform.python_version()}
        result.update(cad_commit=b1.CAD_COMMIT, thresholds=thresholds(b1),
                      direction_epsilon=DIRECTION_EPS,
                      units={"length": "mm", "volume": "mm^3", "frame": "source global XYZ, +Z up"})
        prior = json.loads(b1.git_blob(b1.EVIDENCE_COMMIT, b1.PRIOR_EVIDENCE))
        old_inventories = {item["name"]: set(item["remaining"]) for item in prior["internalResults"]
                           if item["name"] in LEGS}
        with tempfile.TemporaryDirectory(prefix="st001-r37c-b2-") as tmp:
            folder = Path(tmp)
            result["inputs"] = b1.verified_sources(folder)
            readbacks = {ext: read_source(b1, folder / (b1.STEM + "." + ext)) for ext in SOURCES}
    except (ImportError, OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result["legs"] = dict.fromkeys(LEGS, {"decision": "BLOCKED", "error": str(exc)})
        return result

    for leg in LEGS:
        record = result["legs"][leg] = {}
        try:
            expected = {leg_member(key, leg) for key in b1_evidence["inventory"]}
            b1.require(len(expected) == 13 and expected == old_inventories[leg],
                       f"B1 role mapping differs from the R37-B inventory: {leg}")
            leg_readbacks = {ext: readbacks[ext][leg] for ext in SOURCES}
            solids, record["inventory"] = compare_readbacks(b1, expected, leg_readbacks)
            moves, record["frames"] = candidate(b1, b1_evidence, leg, solids)
            record.update(run_candidate(b1, solids, moves))
        except (RuntimeError, b1.Part.OCCError) as exc:
            record.update(decision="REVISE", error=str(exc))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        result = run()
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True, allow_nan=False) + "\n")
    print(" ".join(f"{leg}={r['decision']}" for leg, r in result["legs"].items()))


if __name__ == "__main__":
    main()
