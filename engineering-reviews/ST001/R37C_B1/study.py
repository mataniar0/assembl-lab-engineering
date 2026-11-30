#!/usr/bin/env python3
"""Read pinned L1 B-reps and check nominal rigid translational assembly paths."""
import argparse
from collections import Counter
import contextlib
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

import FreeCAD as App
import Import
import Part

CAD_COMMIT = "6454fbd54ef8417ad61887ca4a919b2662bb9b5d"
EVIDENCE_COMMIT = "96961eb1d8f6e2beb228486ffc8700fe0ba97d01"
PRIOR_EVIDENCE = "engineering-reviews/ST001/R37B/EVIDENCE.json"
SOURCE_DIR = "engineering-reviews/ST001/NATIVE_CAD_CANDIDATE"
STEM = "ST001_NATIVE_CAD_CANDIDATE_DESIGN_ONLY"
SOURCES = {
    "FCStd": (278466, "9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a",
              "82db287302c20656ee3f01280c0c32e7ef7ced6d"),
    "step": (1658575, "7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e",
             "fd569cb9828dd5556ec5c77c7ecbca586d5c9429"),
}

V = App.Vector
ZERO = V()
VOLUME_EPS = 1e-5  # mm³, nominal pair threshold carried from R36
GEOMETRY_EPS = 1e-6  # mm, readback and AABB guard
TANGENT_THICKNESS = 1e-8  # mm; include skipped face-prism volumes in the bound
WALL_DIRECTION = {
    "A01_LEG1_NEG": V(-1, -1, 0).normalize(),
    "A01_LEG1_POS": V(1, 1, 0).normalize(),
    "A02_LEG1_NEG": V(1, -1, 0).normalize(),
    "A02_LEG1_POS": V(-1, 1, 0).normalize(),
}
WALLS = {side + "_P" + str(ply): direction
         for side, direction in WALL_DIRECTION.items() for ply in (1, 2)}
DIAPHRAGMS = tuple("A03_LEG1_" + height + "_P1" for height in ("HIGH", "LOW", "MID"))
CAPS = ("A04_LEG1_P1", "A04_LEG1_P2")
MEMBERS = sorted([*WALLS, *DIAPHRAGMS, *CAPS])
PAIRS = list(combinations(MEMBERS, 2))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def vec(v):
    return [v.x, v.y, v.z]


def git_blob(commit, path):
    return subprocess.check_output(["git", "cat-file", "blob", commit + ":" + path],
                                   cwd=Path(__file__).resolve().parent)


def verified_sources(folder):
    sources = {}
    for ext, expected in SOURCES.items():
        filename = STEM + "." + ext
        repo_path = SOURCE_DIR + "/" + filename
        data = git_blob(CAD_COMMIT, repo_path)
        sha256 = hashlib.sha256(data).hexdigest()
        blob_id = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require((len(data), sha256, blob_id) == expected, f"R36 input mismatch: {repo_path}")
        (folder / filename).write_bytes(data)
        sources[ext] = {"path": repo_path, "bytes": len(data), "sha256": sha256,
                        "git_blob": blob_id}
    return sources


def read_prior_evidence():
    prior = json.loads(git_blob(EVIDENCE_COMMIT, PRIOR_EVIDENCE))
    l1 = next(r for r in prior["internalResults"] if r["name"] == "L1")
    require(sorted(l1["remaining"]) == MEMBERS and not l1["steps"],
            "R37-B L1 inventory or closure status differs")
    return {"commit": EVIDENCE_COMMIT, "path": PRIOR_EVIDENCE,
            "l1_remaining": l1["remaining"], "l1_uncertified_trials": l1["failedDirections"],
            "all_legs_uncertified_trials": sum(r["failedDirections"]
                                                for r in prior["internalResults"]
                                                if r["name"].startswith("L")),
            "prior_single_direction_trials_repeated": 0}


def read_breps(path):
    if path.suffix == ".FCStd":
        doc = App.openDocument(str(path))
    else:
        doc = App.newDocument("R37C_STEP")
    try:
        if path.suffix == ".step":
            Import.insert(str(path), doc.Name)
        members = {}
        for obj in doc.Objects:
            if not hasattr(obj, "Shape") or not obj.Label.startswith(
                    ("A01_LEG1_", "A02_LEG1_", "A03_LEG1_", "A04_LEG1_")):
                continue
            require(obj.Label not in members, f"duplicate label: {obj.Label}")
            if path.suffix == ".FCStd":
                require(list(obj.SourceMembers) == [obj.Label], f"bad provenance: {obj.Label}")
            shape = obj.Shape.copy()
            require(len(shape.Solids) == 1 and shape.isClosed() and shape.isValid() and
                    shape.Volume > 0, f"invalid input solid: {obj.Label}")
            require(all(isinstance(face.Surface, Part.Plane) for face in shape.Faces) and
                    all(isinstance(edge.Curve, Part.Line) for edge in shape.Edges),
                    f"non-polyhedral input: {obj.Label}")
            members[obj.Label] = shape
        require(sorted(members) == MEMBERS, f"L1 inventory mismatch: {path.suffix}")
        return members
    finally:
        App.closeDocument(doc.Name)


def vertex_coords(shape):
    return [vertex.Point for vertex in shape.Vertexes]


def vertex_delta(a, b):
    return max(max(min((p-q).Length for q in right) for p in left)
               for left, right in ((a, b), (b, a)))


def wire_matches(a, b):
    if len(a.Edges) != len(b.Edges):
        return False
    return all(any(vertex_delta(vertex_coords(e), vertex_coords(f)) <= GEOMETRY_EPS
                   for f in b.Edges) for e in a.Edges)


def face_matches(a, b):
    if len(a.Wires) != len(b.Wires) or len(a.Vertexes) != len(b.Vertexes):
        return False
    if vertex_delta(vertex_coords(a), vertex_coords(b)) > GEOMETRY_EPS:
        return False
    unmatched = list(b.Wires)
    for wire in a.Wires:
        match = next((i for i, other in enumerate(unmatched) if wire_matches(wire, other)), None)
        if match is None:
            return False
        unmatched.pop(match)
    return True


def compare_readbacks(native, step):
    evidence = {}
    for key in MEMBERS:
        a, b = native[key], step[key]
        require(len(a.Vertexes) == len(b.Vertexes) and len(a.Faces) == len(b.Faces) and
                len(a.Edges) == len(b.Edges), f"topology count mismatch: {key}")
        delta = vertex_delta(vertex_coords(a), vertex_coords(b))
        dv = abs(a.Volume - b.Volume)
        require(delta <= GEOMETRY_EPS and dv <= VOLUME_EPS, f"readback mismatch: {key}")
        unmatched = list(b.Faces)
        for face in a.Faces:
            match = next((i for i, other in enumerate(unmatched) if face_matches(face, other)), None)
            require(match is not None, f"missing matching planar face/wires: {key}")
            unmatched.pop(match)
        evidence[key] = {
            "faces": len(a.Faces), "edges": len(a.Edges), "vertices": len(a.Vertexes),
            "volume_fcstd_mm3": a.Volume, "volume_step_mm3": b.Volume,
            "max_vertex_delta_mm": delta, "bounds_xyzxyz_mm": bounds(a),
            "fcstd_placement": {"translation_xyz_mm": vec(a.Placement.Base),
                                "rotation_xyzw": list(a.Placement.Rotation.Q)},
            "step_placement": {"translation_xyz_mm": vec(b.Placement.Base),
                               "rotation_xyzw": list(b.Placement.Rotation.Q)},
        }
    return evidence


def translated(shape, delta):
    placed = shape.copy()
    if delta.Length:
        placed.translate(delta)
    return placed


def bounds(shape):
    box = shape.BoundBox
    return (box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)


def swept_bounds(box, delta):
    return tuple(box[i] + min(0, delta[i]) for i in range(3)) + tuple(
        box[i+3] + max(0, delta[i]) for i in range(3))


def aabb_gap(a, b):
    """Lower bound for Euclidean distance, zero for touching or overlapping boxes."""
    return math.hypot(*(max(0, a[i]-b[i+3], b[i]-a[i+3]) for i in range(3)))


def overlap_volume(a, b, counts):
    counts["boolean_common"] += 1
    intersection = a.common(b)
    if intersection.isNull():
        return 0.0
    require(intersection.isValid(), "OCCT returned an invalid common")
    volumes = [solid.Volume for solid in intersection.Solids]
    require(all(math.isfinite(v) and v >= 0 for v in volumes), "invalid common volume")
    return math.fsum(volumes)


def pair_sweep(a, b, delta, counts):
    """Upper bound from the initial solid and prisms swept by its planar faces."""
    box_a, box_b = bounds(a), bounds(b)
    sweep_gap = aabb_gap(swept_bounds(box_a, vec(delta)), box_b)
    if sweep_gap > GEOMETRY_EPS:
        counts["swept_aabb_clear"] += 1
        return {"upper_mm3": 0.0, "swept_aabb_gap_mm": sweep_gap}

    initial = overlap_volume(a, b, counts) if aabb_gap(box_a, box_b) <= GEOMETRY_EPS else 0.0
    if not delta.Length:
        counts["constant_relative_pose"] += 1
        return {"upper_mm3": initial, "initial_mm3": initial}

    checks = []
    tangent_bounds = []
    for face_number, face in enumerate(a.Faces, 1):
        if aabb_gap(swept_bounds(bounds(face), vec(delta)), box_b) > GEOMETRY_EPS:
            counts["face_prism_aabb_clear"] += 1
            continue
        thickness = abs(face.normalAt(0, 0).dot(delta))
        prism_volume = face.Area * thickness
        if thickness <= TANGENT_THICKNESS:
            counts["tangent_or_thin_face"] += 1
            tangent_bounds.append(prism_volume)
            continue
        prism = face.extrude(delta)
        counts["made_face_prism"] += 1
        require(len(prism.Solids) == 1 and prism.isClosed() and prism.isValid() and
                math.isclose(prism.Volume, prism_volume, rel_tol=2e-7, abs_tol=1e-8),
                f"invalid swept prism for face {face_number}")
        v = overlap_volume(prism, b, counts)
        if v:
            checks.append({"moving_face": face_number, "prism_common_mm3": v})
    omitted = math.fsum(tangent_bounds)
    return {"upper_mm3": math.fsum([initial, omitted, *(x["prism_common_mm3"] for x in checks)]),
            "initial_mm3": initial, "thin_face_bound_mm3": omitted, "positive_prisms": checks}


def pose_shapes(solids, offsets):
    return {name: translated(solids[name], offsets.get(name, ZERO)) for name in MEMBERS}


def screen_path(solids, increments, start_offsets=None, times=(0.01, 0.1, 0.5, 1.0)):
    start_offsets = start_offsets or {}
    evidence = []
    for t in times:
        offsets = {name: start_offsets.get(name, ZERO) + increments.get(name, ZERO)*t
                   for name in MEMBERS}
        at_pose = pose_shapes(solids, offsets)
        boxes = {name: bounds(shape) for name, shape in at_pose.items()}
        counts, collisions = Counter(), []
        max_overlap = 0.0
        for a, b in PAIRS:
            if (increments.get(a, ZERO) - increments.get(b, ZERO)).Length == 0:
                continue
            counts["relative_pairs"] += 1
            if aabb_gap(boxes[a], boxes[b]) > GEOMETRY_EPS:
                counts["pose_aabb_clear"] += 1
                continue
            overlap = overlap_volume(at_pose[a], at_pose[b], counts)
            max_overlap = max(max_overlap, overlap)
            if overlap > VOLUME_EPS:
                collisions.append({"pair": [a, b], "common_mm3": overlap})
        evidence.append({"t": t, "counts": dict(counts), "collisions": collisions,
                         "max_common_mm3": max_overlap})
    return {"increments_xyz_mm": {name: vec(v) for name, v in increments.items()},
            "poses": evidence, "status": "FAIL" if any(p["collisions"] for p in evidence)
            else "SAMPLED_CLEAR"}


def motion_segment(solids, start_offsets, increments):
    placed = pose_shapes(solids, start_offsets)
    counts, checks = Counter(), []
    for a, b in PAIRS:
        delta = increments.get(a, ZERO) - increments.get(b, ZERO)
        if delta.Length:
            counts["moving_relative_pairs"] += 1
        try:
            check = pair_sweep(placed[a], placed[b], delta, counts)
        except (RuntimeError, Part.OCCError) as e:
            check = {"status": "UNRESOLVED", "error": str(e)}
        else:
            check["status"] = ("CONTINUOUS_CLEAR" if check["upper_mm3"] <= VOLUME_EPS
                               else "UNRESOLVED_OR_OBSTRUCTED")
        checks.append({"pair": [a, b], "relative_translation_xyz_mm": vec(delta), **check})
    return {
        "start_offsets_xyz_mm": {name: vec(start_offsets[name]) for name in MEMBERS},
        "increment_xyz_mm": {name: vec(increments.get(name, ZERO)) for name in MEMBERS},
        "counts": dict(counts), "pairs": checks,
        "status": "CONTINUOUS_CLEAR" if all(k["status"] == "CONTINUOUS_CLEAR" for k in checks)
        else "UNRESOLVED_OR_OBSTRUCTED",
    }


def endpoint_separation(solids, offsets):
    placed = pose_shapes(solids, offsets)
    boxes = {name: bounds(shape) for name, shape in placed.items()}
    checks = []
    for a, b in PAIRS:
        gap = aabb_gap(boxes[a], boxes[b])
        if gap > GEOMETRY_EPS:
            method = "AABB_lower_bound"
        else:
            gap = placed[a].distToShape(placed[b])[0]
            method = "OCCT_shape_distance"
        checks.append({"pair": [a, b], "distance_lower_bound_mm": gap, "method": method})
    require(all(math.isfinite(check["distance_lower_bound_mm"]) for check in checks),
            "invalid endpoint separation")
    return {"pairs": checks, "minimum_lower_bound_mm": min(
        check["distance_lower_bound_mm"] for check in checks)}


def pose_overlap(a, b, d):
    return overlap_volume(translated(a, d), b, Counter())


def controls():
    a = Part.makeBox(1, 1, 1)
    apart = Part.makeBox(1, 1, 1, V(2, 0, 0))
    contact = Part.makeBox(1, 1, 1, V(1, 0, 0))
    overlapping = Part.makeBox(1, 1, 1, V(0.5, 0, 0))
    frame = Part.makeBox(1, 3, 3, V(2, -1, -1)).cut(
        Part.makeBox(3, 1.5, 1.5, V(1, -0.25, -0.25)))
    require(frame.isValid() and len(frame.Solids) == 1, "invalid hollow frame control")
    cases = [
        ("clear translating sweep", apart, V(-1, 0, 0), True, None),
        ("retreat from face contact", contact, V(-1, 0, 0), True, None),
        ("persistent sliding face contact", contact, V(0, 0.5, 0), True, None),
        ("interior crossing with clear endpoints", apart, V(4, 0, 0), False, 0.5),
        ("initial penetration at constant pose", overlapping, ZERO, False, 0),
        ("continuous passage through a nonconvex frame", frame, V(4, 0, 0), True, None),
    ]
    result = {}
    for name, b, d, expected_clear, witness_t in cases:
        sweep = pair_sweep(a, b, d, Counter())
        start, end = pose_overlap(a, b, ZERO), pose_overlap(a, b, d)
        witness = None if witness_t is None else pose_overlap(a, b, d*witness_t)
        clear = sweep["upper_mm3"] <= VOLUME_EPS
        require(clear == expected_clear and (witness is None or witness > VOLUME_EPS) and
                (name != "interior crossing with clear endpoints" or
                 (start <= VOLUME_EPS and end <= VOLUME_EPS)), f"control failed: {name}")
        result[name] = {"sweep": sweep, "start_common_mm3": start, "end_common_mm3": end,
                        "witness_t": witness_t, "witness_common_mm3": witness, "status": "PASS"}
    return result


def verify_motion(native, step, motions):
    offsets = dict.fromkeys(MEMBERS, ZERO)
    segment_evidence = {}
    parked = []
    for name, increments in motions:
        formats = {}
        for ext, solids in (("FCStd", native), ("step", step)):
            formats[ext] = motion_segment(solids, offsets, increments)
        # Direct B-rep pose check of the candidate in STEP, distinct from its sweep.
        formats["step"]["intermediate_pose_check"] = screen_path(
            step, increments, offsets, times=(0.25,))["poses"][0]
        segment_evidence[name] = formats
        parked.append(dict(offsets))
        offsets = {key: offsets[key] + increments.get(key, ZERO) for key in MEMBERS}

    endpoints = {ext: endpoint_separation(solids, offsets)
                 for ext, solids in (("FCStd", native), ("step", step))}
    assembly_vertices = [offsets, *reversed(parked)]
    matches = []
    for i, ((name, increments), assembly_from, assembly_to) in enumerate(
            zip(reversed(motions), assembly_vertices, assembly_vertices[1:]), 1):
        error = max((assembly_from[key] - increments.get(key, ZERO) - assembly_to[key]).Length
                    for key in MEMBERS)
        matches.append({"assembly_stage": i, "reverse_of": name, "max_offset_error_mm": error})
    require(all(m["max_offset_error_mm"] <= GEOMETRY_EPS for m in matches) and
            all(assembly_vertices[-1][name].Length == 0 for name in MEMBERS),
            "reversed sequence does not return to the immutable final placements")
    return {"disassembly_segment_order": [name for name, _ in motions],
            "segments": segment_evidence, "separated_offsets_xyz_mm": {k: vec(v) for k, v in offsets.items()},
            "endpoints_separated": endpoints, "reverse_assembly_pose_consistency": matches}


def run():
    prior = read_prior_evidence()
    with tempfile.TemporaryDirectory(prefix="st001-r37c-b1-") as work:
        folder = Path(work)
        source_info = verified_sources(folder)
        native = read_breps(folder / (STEM + ".FCStd"))
        step = read_breps(folder / (STEM + ".step"))

    members = compare_readbacks(native, step)
    control_results = controls()
    open_walls = {name: d*90 for name, d in WALLS.items()}
    open_plies = {name: d*45 for name, d in WALLS.items() if name.endswith("_P1")}
    # The axial direction is the intersection of two nonparallel wall planes.
    # Scale to one mm of global Z so the axial screens retain their stated Z range.
    n1, n2 = (max(native[name].Faces, key=lambda face: face.Area).normalAt(0, 0)
              for name in ("A01_LEG1_NEG_P1", "A02_LEG1_POS_P1"))
    axis = n1.cross(n2)
    require(abs(axis.z) > 0.9, "unexpected orientation for the L1 axial alternatives")
    axis *= 1 / axis.z
    screens = {
        "simultaneous_four_wall_dilation": open_walls,
        "A01_opposed_pair_first": {k: d for k, d in open_walls.items() if k.startswith("A01")},
        "A02_opposed_pair_first": {k: d for k, d in open_walls.items() if k.startswith("A02")},
        "axial_up_all_inserts": {k: axis*40 for k in (*DIAPHRAGMS, *CAPS)},
        "axial_down_caps_only": {k: axis*(-30) for k in CAPS},
        "positive_corner_pair": {k: V(0, 90, 0) for k in WALLS if "_POS_" in k},
    }
    screen_results = {name: screen_path(native, increment) for name, increment in screens.items()}
    motions = [("open_four_wall_groups", open_walls), ("separate_four_outer_plies", open_plies),
               ("separate_bottom_cap_plies", {CAPS[0]: V(0, 0, -20)})]
    proof = verify_motion(native, step, motions)
    continuous = all(report["status"] == "CONTINUOUS_CLEAR"
                     for segment in proof["segments"].values() for report in segment.values())
    intermediate_clear = all(not segment["step"]["intermediate_pose_check"]["collisions"]
                             for segment in proof["segments"].values())
    separated = all(r["minimum_lower_bound_mm"] > GEOMETRY_EPS
                    for r in proof["endpoints_separated"].values())
    return {
        "decision": "GO" if continuous and intermediate_clear and separated else "REVISE",
        "scope": "ST-001 R37-C B1 / isolated L1 internal nominal digital assembly only",
        "cad_commit": CAD_COMMIT, "prior_evidence": prior,
        "kernel": {"FreeCAD": App.Version(), "OCCT": Part.OCC_VERSION,
                   "Python": platform.python_version()},
        "units": {"length": "mm", "volume": "mm^3", "frame": "source global XYZ; +Z up"},
        "thresholds": {"volume_mm3": VOLUME_EPS, "geometry_mm": GEOMETRY_EPS,
                       "thin_face_sweep_thickness_mm": TANGENT_THICKNESS},
        "inputs": source_info, "inventory": members, "controls": control_results,
        "cad_derived_axis_per_mm_z_xyz_mm": vec(axis),
        "r37c_correction_cycles": {"geometry": 0, "script": 1, "environment_workarounds": 1},
        "sampled_alternatives_fcstd": screen_results, "continuous_candidate": proof,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        result = run()
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(result["decision"])


if __name__ == "__main__":
    main()
