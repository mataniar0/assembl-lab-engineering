#!/usr/bin/env python3
"""Verify one continuous nominal assembly trajectory for the 80 pinned body solids."""
import argparse
from collections import Counter
import contextlib
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import types

ROOT = "engineering-reviews/ST001"
B_COMMIT = "96961eb1d8f6e2beb228486ffc8700fe0ba97d01"
B1_COMMIT = "465875cfe06a6c5db5520e23edd17d5a439005c2"
B2_COMMIT = "89518dbf90ea1796b3985527e9b1b0f43f3f688b"
PRIOR = {
    "R37B": (B_COMMIT, "9d8bab4c433c0efeb708e1e40a09852db0395ae13f8d97b5b5a5de9dbfeb2644"),
    "R37C_B1": (B1_COMMIT, "8e4552e22fd8360240596cef911081901b9f3279179c8d4147b2c35e9ebd9bbd"),
    "R37C_B2": (B2_COMMIT, "0ac7c3c917d2e34cdf41ea1521d9bb1f4a49bf5628e537f8a83a208539a924d4"),
}
SWEEP_SHA256 = "6a51aaf2662ed35e5adae3580ef0a328141ee34278e7f2f69d7c93a0ea27c1ec"
SOURCES = ("FCStd", "step")
LEGS = ("L1", "L2", "L3", "L4")
SIDES = ("S1", "S2", "S3", "S4")
GROUPS = (*LEGS, *SIDES)
XYZ_ROUND_GUARD = 1e-11  # mm on the B certificate's 500 mm source-frame calculation
SIDE_PARK_MM = (1400, 1050, 700, 350)


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def load_prior():
    path = Path(__file__).resolve().parent.parent / "R37C_B1" / "study.py"
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == SWEEP_SHA256, "B1 kernel code hash mismatch")
    oc = types.ModuleType("r37c_b1")
    oc.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), oc.__dict__)
    prior = {}
    for name, (commit, sha) in PRIOR.items():
        raw = oc.git_blob(commit, f"{ROOT}/{name}/EVIDENCE.json")
        need(hashlib.sha256(raw).hexdigest() == sha, f"{name} evidence hash mismatch")
        prior[name] = json.loads(raw)
    b, b1, b2 = prior.values()
    for doc in (b1, b2):
        need(doc["cad_commit"] == oc.CAD_COMMIT and
             doc["thresholds"] == {"geometry_mm": oc.GEOMETRY_EPS, "volume_mm3": oc.VOLUME_EPS,
                                   "thin_face_sweep_thickness_mm": oc.TANGENT_THICKNESS},
             "C certificate source/tolerance mismatch")
    need(b1["decision"] == "GO" and all(b2["legs"][leg]["decision"] == "GO" for leg in LEGS[1:]),
         "missing isolated-leg GO")
    need(len(b["controls"]) == 4 and all(x["actual"] == x["expected"] for x in b["controls"]) and
         len(b1["controls"]) == 6 and all(x["status"] == "PASS" for x in b1["controls"].values()) and
         len(b2["adapter_controls"]) == 2 and
         all(x["status"] == "PASS" for x in b2["adapter_controls"].values()), "prior control failure")
    return oc, b, b1, b2


def step_supports(oc, source):
    """Read world vertices with the same product and upper-compound IDs as R37-B."""
    entities = {int(i): v for i, v in re.findall(r"#(\d+)\s*=\s*([^;]+);", source)}
    ref_re = re.compile(r"#(\d+)")

    def refs(v):
        return [int(x) for x in ref_re.findall(v)]

    def point(i):
        return tuple(map(float, entities[i].rsplit("(", 1)[1].split(")", 1)[0].split(",")))

    transforms = [refs(v) for v in entities.values() if v.startswith("ITEM_DEFINED_TRANSFORMATION(")]
    need(len(transforms) == 72 and all(len(t) == 2 and
         [point(i) for i in refs(entities[t[0]])] == [point(i) for i in refs(entities[t[1]])]
         for t in transforms) and "SI_UNIT(.MILLI.,.METRE.)" in source,
         "R37-B source coordinate or unit precondition failed")

    features, vertices, solid_ids = {}, {}, {}
    for value in entities.values():
        if not value.startswith("SHAPE_DEFINITION_REPRESENTATION("):
            continue
        product_shape, representation = refs(value)
        definition = refs(entities[product_shape])[0]
        formation = refs(entities[definition])[0]
        product = refs(entities[formation])[0]
        name = entities[product].split("'")[1]
        if not re.match(r"^A0[1-4]_LEG|^C01_SIDE|^R21_Upper_Visual_Group_", name):
            continue
        ids = [i for i in refs(entities[representation])
               if entities[i].startswith("MANIFOLD_SOLID_BREP(")]
        if name.startswith("R21"):
            side = name.rsplit("_", 1)[1]
            keys = (f"B01_SIDE{side}_1_P1", f"E01_SIDE{side}_END1_P1", f"E01_SIDE{side}_END2_P1")
        else:
            keys = (name,)
        need(len(keys) == len(ids) and name not in features, f"source feature mismatch: {name}")
        features[name] = keys
        for key, solid_id in zip(keys, ids):
            used = set()
            shell, = refs(entities[solid_id])
            for face in refs(entities[shell]):
                *bounds, surface = refs(entities[face])
                need(entities[surface].startswith("PLANE("), f"nonplanar source: {key}")
                for bound in bounds:
                    loop, = refs(entities[bound])
                    for edge in refs(entities[loop]):
                        curve_id, = refs(entities[edge])
                        a, b, curve = refs(entities[curve_id])
                        need(entities[curve].startswith("LINE("), f"nonlinear source: {key}")
                        used.update((a, b))
            xyz = {point(refs(entities[p])[0]) for p in used}
            need(key not in vertices and xyz, f"duplicate/missing STEP support: {key}")
            vertices[key] = [oc.V(*p) for p in sorted(xyz)]
            solid_ids[key] = solid_id
    need(len(features) == 72 and len(vertices) == 80 and len(set(solid_ids.values())) == 80,
         "raw STEP inventory mismatch")
    return features, vertices, solid_ids, len(entities)


def read_format(oc, path, features, raw_vertices):
    native = path.suffix == ".FCStd"
    doc = oc.App.openDocument(str(path)) if native else oc.App.newDocument("R37D_STEP")
    try:
        if not native:
            oc.Import.insert(str(path), doc.Name)
        leaves = [o for o in doc.Objects if o.TypeId == "Part::Feature"]
        need(len(leaves) == (72 if native else 80), "kernel feature inventory mismatch")
        entries, solids = {}, {}
        for feature, keys in features.items():
            if not native and len(keys) == 3:
                obj = doc.getObject(feature)
                need(obj is not None and obj.TypeId == "App::Part" and len(obj.Group) == 3,
                     f"missing STEP compound children: {feature}")
            else:
                matches = [o for o in leaves if o.Label == feature]
                need(len(matches) == 1, f"CAD feature is missing or duplicated: {feature}")
                obj = matches[0]
            if native:
                need(tuple(obj.SourceMembers) == keys, f"FCStd member IDs mismatch: {feature}")
            unassigned = list(obj.Shape.Solids)
            need(len(unassigned) == len(keys), f"kernel solid count mismatch for {feature}")
            for key in keys:
                distances = [oc.vertex_delta(oc.vertex_coords(shape), raw_vertices[key])
                             for shape in unassigned]
                matches = [i for i, delta in enumerate(distances) if delta <= oc.GEOMETRY_EPS]
                need(len(matches) == 1, f"nonunique global geometry match: {key}")
                index, = matches
                shape = unassigned.pop(index)
                need(shape.isClosed() and math.isfinite(shape.Volume) and shape.Volume > 0 and
                     all(isinstance(f.Surface, oc.Part.Plane) for f in shape.Faces) and
                     all(isinstance(e.Curve, oc.Part.Line) for e in shape.Edges),
                     f"sweep geometry precondition failed: {key}")
                solids[key] = shape.copy()
                entries[key] = {"feature": feature, "feature_object": obj.Name,
                                "raw_vertex_delta_mm": distances[index], "bounds_mm": oc.bounds(shape),
                                "volume_mm3": shape.Volume, "shape_location_xyz_mm": oc.vec(shape.Placement.Base),
                                "shape_quaternion_xyzw": list(shape.Placement.Rotation.Q)}
        return solids, entries
    finally:
        oc.App.closeDocument(doc.Name)


def prior_leg_stages(b1, b2):
    first = b1["continuous_candidate"]
    return {
        "L1": [{"name": name, "start_offsets_xyz_mm": first["segments"][name]["FCStd"]["start_offsets_xyz_mm"],
                "increment_xyz_mm": first["segments"][name]["FCStd"]["increment_xyz_mm"],
                "readbacks": first["segments"][name]} for name in first["disassembly_segment_order"]],
        **{leg: b2["legs"][leg]["segments_in_disassembly_order"] for leg in LEGS[1:]},
    }


def b_pairs(record):
    keys = {tuple(sorted((a, b))) for a in record["moving"] for b in record["fixed"]}
    need(not record["unresolved"] and record["counts"][0] == 0 and
         len(keys) == sum(record["counts"]), "incomplete B pair certificate")
    return keys


def build_path(oc, b, b1, b2, keys):
    outer = {x["name"]: x for x in b["outer"]}
    groups = {g: set(outer[g]["moving"]) for g in GROUPS}
    group_of = {key: g for g in GROUPS for key in groups[g]}
    need(set(group_of) == set(keys) and sum(map(len, groups.values())) == 80 and
         all(len(groups[g]) == (13 if g in LEGS else 7) for g in GROUPS),
         "stage group inventory mismatch")
    group_pos, local = dict.fromkeys(GROUPS, oc.ZERO), dict.fromkeys(keys, oc.ZERO)
    stages = []

    def add(name, gmove=None, lmove=None, reused_b=None, reused_c=None):
        gmove, lmove = gmove or {}, lmove or {}
        start = {k: group_pos[group_of[k]] + local[k] for k in keys}
        inc = {k: gmove.get(group_of[k], oc.ZERO) + lmove.get(k, oc.ZERO) for k in keys}
        for g, v in gmove.items():
            group_pos[g] = group_pos[g] + v
        for k, v in lmove.items():
            local[k] = local[k] + v
        end = {k: group_pos[group_of[k]] + local[k] for k in keys}
        junction_error = max((start[k] + inc[k] - end[k]).Length for k in keys)
        need(junction_error <= XYZ_ROUND_GUARD, f"discontinuous stage junction: {name}")
        stages.append({"name": name, "start": start, "inc": inc, "end": end,
                       "reuse_B": reused_b or {}, "reuse_C": reused_c or {},
                       "junction_error_mm": junction_error})

    later = set(keys)
    for g in GROUPS:
        entry = outer[g]
        later -= groups[g]
        need(set(entry["fixed"]) == later and all(not group_pos[group_of[k]].Length for k in later | groups[g]),
             f"R37-B outer rigid transform mismatch: {g}")
        add("outer_" + g, gmove={g: oc.V(*entry["d"])},
            reused_b={pair: (f"outer/{g}", entry["minGap"]) for pair in b_pairs(entry)})

    # Parallel radial relocation separates bays before operating inside them.
    add("relocate_eight_groups_to_bays", gmove={g: oc.V(*outer[g]["d"])*5 for g in GROUPS})

    leg_steps = prior_leg_stages(b1, b2)
    for i in range(3):
        moves, reuse = {}, {}
        for leg in LEGS:
            s = leg_steps[leg][i]
            inc = {k: oc.V(*v) for k, v in s["increment_xyz_mm"].items()}
            need(set(inc) == groups[leg] and
                 all(oc.vec(local[k]) == s["start_offsets_xyz_mm"][k] for k in inc),
                 f"isolated leg stage basis mismatch: {leg}")
            expected = set(itertools.combinations(sorted(inc), 2))
            source_pairs = {}
            for ext, row in s["readbacks"].items():
                if "start_offsets_xyz_mm" in row:
                    need(row["start_offsets_xyz_mm"] == s["start_offsets_xyz_mm"] and
                         row["increment_xyz_mm"] == s["increment_xyz_mm"], "B1 readback pose mismatch")
                checks = {tuple(x["pair"]): x for x in row["pairs"]}
                need(row["status"] == "CONTINUOUS_CLEAR" and set(checks) == expected, "C coverage mismatch")
                for (a, k), x in checks.items():
                    need(x["status"] == "CONTINUOUS_CLEAR" and 0 <= x["upper_mm3"] <= oc.VOLUME_EPS and
                         x["relative_translation_xyz_mm"] == oc.vec(inc[a] - inc[k]), "C pair path mismatch")
                source_pairs[ext] = checks
            need(set(source_pairs) == set(SOURCES), "missing C readback")
            for pair in expected:
                reuse[pair] = (f"{leg}/{s['name']}", {ext: source_pairs[ext][pair]["upper_mm3"]
                                                       for ext in SOURCES})
            moves.update(inc)
        add(f"leg_internal_{i+1}", lmove=moves, reused_c=reuse)

    prior_ends = {"L1": (b1["continuous_candidate"]["separated_offsets_xyz_mm"],
                         b1["continuous_candidate"]["endpoints_separated"])}
    prior_ends.update({leg: (b2["legs"][leg]["separated_offsets_xyz_mm"],
                             b2["legs"][leg]["separated_scene"]) for leg in LEGS[1:]})
    reused_ends = {}
    for leg, (offsets, data) in prior_ends.items():
        need(set(offsets) == groups[leg] and all(oc.vec(local[k]) == v for k, v in offsets.items()),
             f"C separated pose mismatch: {leg}")
        expected = set(itertools.combinations(sorted(groups[leg]), 2))
        per_source = {ext: {tuple(x["pair"]): x["distance_lower_bound_mm"] for x in data[ext]["pairs"]}
                      for ext in SOURCES}
        for ends in per_source.values():
            need(set(ends) == expected and min(ends.values()) > oc.GEOMETRY_EPS,
                 f"C separated coverage mismatch: {leg}")
        reused_ends.update({pair: {ext: per_source[ext][pair] for ext in SOURCES} for pair in expected})

    side_steps = {s["name"]: s for s in b["internalResults"] if s["name"] in SIDES}
    existing = {g: set(groups[g]) for g in SIDES}
    for i in range(6):
        moves, reuse, moving_key = {}, {}, {}
        for g in SIDES:
            prior = side_steps[g]["steps"][i]
            k, = prior["moving"]
            moving_key[g] = k
            existing[g].remove(k)
            need(set(prior["fixed"]) == existing[g] and
                 all(not local[p].Length for p in existing[g] | {k}),
                 f"R37-B side rigid transform mismatch: {g}/{i+1}")
            moves[k] = oc.V(*prior["d"])
            reuse.update({pair: (f"internal/{g}/{i+1}", prior["minGap"]) for pair in b_pairs(prior)})
        add(f"side_internal_{i+1}", lmove=moves, reused_b=reuse)
        if i < len(SIDE_PARK_MM):
            add(f"side_C01_parking_{i+1}", lmove={
                k: oc.V(*outer[g]["d"]).normalize()*SIDE_PARK_MM[i]
                for g, k in moving_key.items()})
    need(all(existing[g] == set(side_steps[g]["remaining"]) for g in SIDES),
         "R37-B side remainder identity mismatch")
    return stages, groups, reused_ends


def affine_aabb(a, b, start, end):
    # One oriented world coordinate axis must separate over the whole interval.
    gaps = []
    for i in range(3):
        low, high = min(start[i], end[i]), max(start[i], end[i])
        gaps.extend(((b[i] - a[i+3] - high, i+1), (a[i] - b[i+3] + low, -i-1)))
    return max(gaps)


def projected_area_limit(box):
    x, y, z = (box[i+3] - box[i] for i in range(3))
    return math.hypot(y*z, x*z, x*y)


def reused_b_bound(gap, error_a, error_b, area):
    # For each old pair there exists some fixed unit separating axis. Correct the
    # worst recorded gap for support drift and bound a possible overlap slab.
    return max(0.0, -gap + error_a + error_b + XYZ_ROUND_GUARD)*area


def controls(oc):
    a = (0, 0, 0, 1, 1, 1)
    b = (2, 0, 0, 3, 1, 1)
    zero = (0, 0, 0)
    crossing, _ = affine_aabb(a, b, zero, (4, 0, 0))
    clear, _ = affine_aabb(a, b, zero, (-2, 0, 0))
    slab = reused_b_bound(0, 1e-7, 2e-7, 100)
    need(crossing < 0 and clear > 0 and slab > oc.VOLUME_EPS, "R37-D proof adapter control failed")
    return {"clear_sweep": {"axis_gap_mm": clear},
            "mid_interval_crossing_rejected": {"axis_gap_mm": crossing},
            "reject_transfer_exceeding_volume_threshold": {"upper_mm3": slab}}


def certify(oc, ext, solids, entries, stages, pairs, reused_ends):
    boxes = {name: data["bounds_mm"] for name, data in entries.items()}
    areas = {name: projected_area_limit(box) for name, box in boxes.items()}
    coverage = []
    endpoint = []
    for i, pair in enumerate(pairs):
        a, b = pair
        d = stages[-1]["end"][a] - stages[-1]["end"][b]
        if pair in reused_ends:
            row = [i, "C", reused_ends[pair][ext]]
        else:
            try:
                gap, axis = affine_aabb(boxes[a], boxes[b], d, d)
                if gap > oc.GEOMETRY_EPS:
                    row = [i, "AABB", gap, axis]
                else:
                    placed = oc.translated(solids[a], d)
                    distance = placed.distToShape(solids[b])[0]
                    overlap = oc.pose_overlap(placed, solids[b], oc.ZERO)
                    row = [i, "OCCT" if distance > oc.GEOMETRY_EPS and overlap <= oc.VOLUME_EPS
                           else "FAIL", distance, overlap]
            except RuntimeError as exc:
                row = [i, "UNRESOLVED", str(exc)]
        endpoint.append(row)

    # Track proof references at stationary intervals without calling CAD on unchanged poses.
    last_dynamic = [None]*len(pairs)
    waiting = [[] for _ in pairs]
    unresolved = []
    for index, s in enumerate(stages):
        counters, rows, references, counts = Counter(), [], {}, Counter()
        for i, pair in enumerate(pairs):
            a, b = pair
            relative_start = s["start"][a] - s["start"][b]
            delta = s["inc"][a] - s["inc"][b]
            if pair in s["reuse_C"]:
                ref, upper = s["reuse_C"][pair]
                row = [i, "C", upper[ext]]
                references.setdefault(ref, []).append(i)
            elif not delta.Length:
                waiting[i].append(index)
                continue
            elif pair in s["reuse_B"]:
                ref, gap = s["reuse_B"][pair]
                bound = reused_b_bound(gap, entries[a]["raw_vertex_delta_mm"],
                                       entries[b]["raw_vertex_delta_mm"], min(areas[a], areas[b]))
                row = [i, "B", bound]
                references.setdefault(ref, []).append(i)
                if bound > oc.VOLUME_EPS:
                    row = None  # targeted kernel fallback on a transferred near-contact bound
            else:
                gap, axis = affine_aabb(boxes[a], boxes[b], relative_start, relative_start + delta)
                row = [i, "AABB", gap, axis] if gap > oc.GEOMETRY_EPS else None

            if row is None:
                try:
                    check = oc.pair_sweep(oc.translated(solids[a], relative_start),
                                          solids[b], delta, counts)
                    if check["upper_mm3"] > oc.VOLUME_EPS:
                        sample = [{"t": t, "common_mm3": oc.pose_overlap(
                            solids[a], solids[b], relative_start + delta*t)}
                            for t in (0, 0.01, 0.1, 0.25, 0.5, 0.75, 1)]
                        check["diagnostic_poses"] = sample
                        row = [i, "FAIL" if any(p["common_mm3"] > oc.VOLUME_EPS for p in sample)
                               else "UNRESOLVED", check]
                    else:
                        row = [i, "OCCT", check]
                except RuntimeError as exc:
                    row = [i, "UNRESOLVED", str(exc)]

            passed = row[1] not in ("FAIL", "UNRESOLVED")
            if not passed:
                unresolved.append({"stage": index, "detail": row})
            for previous in waiting[i]:
                stationary_record = coverage[previous]
                proof = last_dynamic[i] if last_dynamic[i] is not None else (index if passed else None)
                stationary_record["stationary_proof"][i] = proof
            waiting[i].clear()
            last_dynamic[i] = index if passed else None
            counters[row[1]] += 1
            rows.append(row)
        coverage.append({"evaluated_pairs": rows, "counts": counters,
                         "stationary_proof": {}, "prior_refs": references,
                         "new_kernel_operations": counts})

    for i, pending in enumerate(waiting):
        for index in pending:
            ref = last_dynamic[i]
            if ref is None and endpoint[i][1] not in ("FAIL", "UNRESOLVED"):
                ref = "SEPARATED_ENDPOINT"
            coverage[index]["stationary_proof"][i] = ref
    for index, row in enumerate(coverage):
        inherited = row["stationary_proof"]
        need(len(row["evaluated_pairs"]) + len(inherited) == len(pairs), "pair interval coverage mismatch")
        row["counts"]["stationary"] = len(inherited)
        unresolved.extend({"stage": index, "pair_index": i, "reason": "stationary proof unavailable"}
                          for i, ref in inherited.items() if ref is None)
        # Encode per-stage stationary coverage by proof stage, compactly preserving each pair.
        by_stage = {}
        for i, ref in sorted(inherited.items()):
            by_stage.setdefault(str(ref), []).append(i)
        row["stationary_proof"] = by_stage

    return {"coverage": coverage, "separated_endpoint": endpoint, "unresolved_intervals": unresolved,
            "endpoint_failures": [r for r in endpoint if r[1] in ("FAIL", "UNRESOLVED")]}


def run():
    result = {"scope": "ST-001 R37-D / nominal assembly of 80 modeled body solids",
              "prior": PRIOR, "sweep_script_sha256": SWEEP_SHA256,
              "correction_cycles": {"software": 0, "geometry": 0, "environment": 0},
              "prior_suites_rerun": {"leg_internal": 0, "B_search_trials": 0, "static_body": 0}}
    try:
        oc, b, b1, b2 = load_prior()
        with tempfile.TemporaryDirectory(prefix="st001-r37d-") as tmp:
            folder = Path(tmp)
            result["inputs"] = oc.verified_sources(folder)
            path = folder / (oc.STEM + ".step")
            features, raw, ids, count = step_supports(oc, path.read_text(encoding="ascii"))
            need(b["source"]["length"] == result["inputs"]["step"]["bytes"] and
                 b["source"]["eps"] == oc.GEOMETRY_EPS and b["source"]["transforms"] == 72 and
                 b["source"]["entities"] == count and b["source"]["solids"] == len(raw),
                 "R37-B source metadata mismatch")
            readbacks = {ext: read_format(oc, folder / (oc.STEM + "." + ext), features, raw)
                         for ext in SOURCES}
    except (ImportError, OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return {**result, "decision": "BLOCKED", "error": str(exc)}

    result["kernel"] = {"FreeCAD": oc.App.Version(), "OCCT": oc.Part.OCC_VERSION,
                        "Python": platform.python_version()}
    result["thresholds"] = {"nominal_pair_volume_mm3": oc.VOLUME_EPS, "geometry_mm": oc.GEOMETRY_EPS,
                            "tangent_prism_mm": oc.TANGENT_THICKNESS,
                            "B_support_round_guard_mm": XYZ_ROUND_GUARD}
    result["units"] = {"length": "mm", "volume": "mm^3", "frame": "source global XYZ, +Z up"}
    result["controls"] = controls(oc)
    result["retained_controls_no_rerun"] = {"R37B": 4, "R37C_B1": 6, "R37C_B2": 2}
    result["inventory"] = {key: {"step_entity": ids[key], **{ext: readbacks[ext][1][key]
                                                          for ext in SOURCES}} for key in sorted(raw)}
    keys = sorted(raw)
    pairs = list(itertools.combinations(keys, 2))
    stages, groups, reused_ends = build_path(oc, b, b1, b2, keys)
    need(len(pairs) == 3160 and all(not v.Length for v in stages[0]["start"].values()) and
         all(left["end"] == right["start"] for left, right in zip(stages, stages[1:])),
         "full trajectory inventory or junction mismatch")
    result["member_order"] = keys
    result["group_members"] = {g: sorted(keys) for g, keys in groups.items()}
    result["disassembly_stages"] = [
        {"name": s["name"], "start_offsets_xyz_mm": [oc.vec(s["start"][key]) for key in keys],
         "increments_xyz_mm": [oc.vec(s["inc"][key]) for key in keys],
         "end_offsets_xyz_mm": [oc.vec(s["end"][key]) for key in keys],
         "junction_error_mm": s["junction_error_mm"]} for s in stages]
    result["assembly_order"] = [s["name"] for s in reversed(stages)]
    result["trajectory_definition"] = (
        "Disassembly starts at the zero source offsets. At each stage add t times the recorded "
        "increments to the cumulative sum of previous increments, for 0 <= t <= 1. "
        "Start and end arrays are rounded evaluations of the cumulative offsets. "
        "Assembly reverses the same affine segments, without removing any member."
    )
    result["final_assembly_offsets_xyz_mm"] = [oc.vec(stages[0]["start"][k]) for k in keys]
    result["pair_index_definition"] = "Zero-based index into combinations(member_order, 2)."
    result["pair_columns"] = {
        "AABB": "[index, method, signed separation lower bound mm, oriented axis ±1/±2/±3]",
        "B/C": "[index, method, worst nominal overlap bound mm^3 (distance mm for C endpoint)]",
        "OCCT": "[index, method, sweep details (or distance mm and common mm^3 for endpoint)]",
        "stationary_proof": "Stage indices are zero-based. For each reference the listed pair "
                            "indices derive clearance at the identical relative pose from its "
                            "adjacent tested stage, or the separated endpoint.",
    }
    result["readbacks"] = {ext: certify(oc, ext, *readbacks[ext], stages, pairs, reused_ends)
                           for ext in SOURCES}
    result["decision"] = "GO" if all(not r["endpoint_failures"] and not r["unresolved_intervals"]
                                   for r in result["readbacks"].values()) else "REVISE"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        evidence = run()
    args.out.write_text(json.dumps(evidence, separators=(",", ":"), allow_nan=False) + "\n")
    print(evidence["decision"])


if __name__ == "__main__":
    main()
