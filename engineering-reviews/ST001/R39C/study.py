#!/usr/bin/env python3
"""Build and check the inscribed perpendicular-profile CR-01 review candidate."""
import argparse
from collections import Counter
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import types

import FreeCAD as App
import Import
import Part

ROOT = "engineering-reviews/ST001"
CAD = "6454fbd54ef8417ad61887ca4a919b2662bb9b5d"
R39B = "8e64e779014635a0b2760a8dacda1e4b6990d1fd"
R37D = "9bf917c69276eefdb522f22902da2fb4fd3efbd4"
B1 = "465875cfe06a6c5db5520e23edd17d5a439005c2"
STEM = "ST001_R39C_CR01_CANDIDATE_DESIGN_ONLY"
SCOPE = "DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE"
EPS = 1e-6
VOL = 1e-5
AREA = 1e-5
V = App.Vector
Z = V(0, 0, 1)


def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def blob(sha, path):
    return subprocess.check_output(["git", "cat-file", "blob", f"{sha}:{path}"],
                                   cwd=Path(__file__).resolve().parent)


def module(sha, stage):
    path = f"{ROOT}/{stage}/study.py"
    code = types.ModuleType(stage)
    code.__file__ = __file__
    exec(compile(blob(sha, path), path, "exec"), code.__dict__)
    return code


def face2(points):
    return Part.Face(Part.makePolygon([*(V(x, y, 0) for x, y in points), V(*points[0], 0)]))


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def convex_hull(points):
    points = sorted(set(tuple(p) for p in points))
    hull = []
    for seq in (points, list(reversed(points))):
        half = []
        for p in seq:
            while len(half) >= 2 and cross(half[-2], half[-1], p) <= 1e-8:
                half.pop()
            half.append(p)
        hull.extend(half[:-1])
    return hull


def common_profile(points, displacement):
    """Remove all boundary strips swept by the source's in-plane section drift."""
    dx, dy = displacement
    strips = []
    for a, b in zip(points, points[1:]+points[:1]):
        c, d = (b[0]+dx, b[1]+dy), (a[0]+dx, a[1]+dy)
        if abs(cross(a, b, c)) > 1e-8:
            strips.append(face2([a, b, c, d]))
    return face2(points).cut(tuple(strips)).removeSplitter() if strips else face2(points)


def largest_face_at(shape, n, depth):
    faces = faces_at(shape, n, depth)
    need(bool(faces), "no face on expected stock support")
    return max(faces, key=lambda f: f.Area)


def faces_at(shape, n, depth):
    return [f for f in shape.Faces if all(abs(v.Point.dot(n)-depth) <= EPS for v in f.Vertexes)]


def limits(shape, n):
    points = [v.Point.dot(n) for v in shape.Vertexes]
    return min(points), max(points)


def candidate_member(source, profile, prior):
    key = profile["id"]
    u, w, n = (V(*profile[k]) for k in ("u", "w", "normal"))
    lo, hi = limits(source, n)
    need(abs(hi-lo-4) <= EPS and (u.cross(w)-n).Length <= EPS, f"stock frame mismatch: {key}")
    origin = u*profile["projectedOrigin"][0]+w*profile["projectedOrigin"][1]+n*lo
    placement = App.Placement(origin, App.Rotation(u, w, n, "ZXY"))
    low, = profile["lower"]
    outline, = [x["p"] for x in low["loops"] if x["type"] == "outer"]
    planar = common_profile(outline, prior["outerTranslation"])
    holes = []
    interiors = {f["fid"]: f["loops"][0]["p"] for f in profile["interior"]}
    for opening in (x["p"] for x in low["loops"] if x["type"] == "hole"):
        cx = sum(p[0] for p in opening)/len(opening)
        cy = sum(p[1] for p in opening)/len(opening)
        floor_id = min(interiors, key=lambda i: math.dist(
            (cx, cy), tuple(sum(p[j] for p in interiors[i])/len(interiors[i]) for j in range(2))))
        floor = interiors.pop(floor_id)
        hull = convex_hull(opening+floor)
        hole = face2(hull)
        planar = planar.cut(hole).removeSplitter()
        prism = hole.extrude(V(0, 0, 4))
        prism.Placement = placement
        holes.append({"floor_entity": floor_id, "slot_area_mm2": hole.Area,
                      "opening_area_mm2": face2(opening).Area, "volume": prism})
    need(not interiors and len(holes) == len(prior["pockets"]), f"pocket mapping mismatch: {key}")
    need(len(planar.Faces) == 1 and planar.isValid() and
         len(planar.Faces[0].Wires) == len(holes)+1, f"invalid profile result: {key}")
    solid = planar.Faces[0].extrude(V(0, 0, 4))
    solid.Placement = placement
    need(solid.isValid() and solid.isClosed() and len(solid.Solids) == 1, f"invalid solid: {key}")
    return solid, sorted(holes, key=lambda hole: hole["volume"].CenterOfMass.z)


def contact_area(a, b, a_only=None):
    total = 0.0
    faces_a = a_only if a_only is not None else a.Faces
    for fa in faces_a:
        normal = fa.normalAt(0, 0)
        depth = fa.Vertexes[0].Point.dot(normal)
        for fb in b.Faces:
            if (normal+fb.normalAt(0, 0)).Length <= EPS and all(
               abs(v.Point.dot(normal)-depth) <= EPS for v in fb.Vertexes):
                total += fa.common(fb).Area
    return total


def contact(oc, a, b):
    if oc.aabb_gap(oc.bounds(a), oc.bounds(b)) > EPS:
        return {"common_volume_mm3": 0.0, "face_contact_mm2": 0.0,
                "gap_mm": a.distToShape(b)[0]}
    return {"common_volume_mm3": oc.pose_overlap(a, b, oc.ZERO),
            "face_contact_mm2": contact_area(a, b),
            "gap_mm": a.distToShape(b)[0]}


def through_cut(oc, shape, n):
    lo, hi = limits(shape, n)
    lower = largest_face_at(shape, n, lo)
    upper = largest_face_at(shape, n, hi)
    shifted = oc.translated(lower, n*(hi-lo))
    lateral = [f for f in shape.Faces if abs(f.normalAt(0, 0).dot(n)) < 0.5]
    angular = max(abs(f.normalAt(0, 0).dot(n)) for f in lateral)
    ok = (shape.isValid() and len(shape.Solids) == 1 and abs(hi-lo-4) <= EPS and
          len(shape.Faces) == len(lateral)+2 and
          all(isinstance(f.Surface, Part.Plane) for f in shape.Faces) and
          all(isinstance(e.Curve, Part.Line) for e in shape.Edges) and
          angular <= EPS and oc.face_matches(shifted, upper) and
          abs(lower.Area*(hi-lo)-shape.Volume) <= VOL)
    return {"status": "PASS" if ok else "FAIL", "thickness_mm": hi-lo,
            "holes": len(lower.Wires)-1, "max_lateral_normal_dot": angular,
            "cap_area_mm2": lower.Area, "volume_mm3": shape.Volume}


def leg_pairs(keys, leg):
    return list(combinations(sorted(k for k in keys if f"_LEG{leg}_" in k), 2))


def local_checks(oc, before, after):
    result = []
    for leg in range(1, 5):
        for a, b in leg_pairs(before, leg):
            old, new = contact(oc, before[a], before[b]), contact(oc, after[a], after[b])
            result.append({"pair": [a, b], "baseline": old, "candidate": new})
    return result


def diaphragm_checks(oc, before, after, profiles, slots):
    result = []
    for key, items in slots.items():
        leg = key.split("_")[1][3:]
        backing = key[:-1]+"1"
        n = V(*profiles[key]["normal"])
        lo, hi = limits(after[key], n)
        back_lo, back_hi = limits(after[backing], n)
        back_face = largest_face_at(after[backing], n, back_lo)
        for level, item in zip(("LOW", "MID", "HIGH"), items):
            tab = f"A03_LEG{leg}_{level}_P1"
            hole = item["volume"]
            far_face = largest_face_at(hole, n, hi)
            engaged = hole.common(after[tab])
            tongue_max = limits(engaged, n)[1] if engaged.Vertexes else lo
            tongue_min = limits(engaged, n)[0] if engaged.Vertexes else lo
            candidate_shoulder = contact_area(after[key], after[tab], faces_at(after[key], n, lo))
            baseline_shoulder = contact_area(before[key], before[tab], faces_at(
                before[key], n, limits(before[key], n)[0]))
            result.append({
                "wall": key, "intact_backing": backing, "tab": tab, "source_floor": item["floor_entity"],
                "original_opening_mm2": item["opening_area_mm2"], "slot_mm2": item["slot_area_mm2"],
                "backing_gap_mm": back_lo-hi, "backing_stock_mm": back_hi-back_lo,
                "backing_coverage_mm2": far_face.common(back_face).Area,
                "baseline_shoulder_mm2": baseline_shoulder, "candidate_shoulder_mm2": candidate_shoulder,
                "engagement_span_stock_axis_mm": tongue_max-tongue_min,
                "engaged_volume_mm3": engaged.Volume, "tongue_to_backing_mm": back_lo-tongue_max,
                "tab_to_slot_coplanar_contact_mm2": contact_area(after[key], after[tab]),
                "retention_geometry_verified": candidate_shoulder > AREA and engaged.Volume > VOL,
            })
    return result


def dimensional_checks(before, after, profiles):
    planes = (25, 125, 200, 275, 375)
    result = {}
    for label, shapes in (("baseline", before), ("candidate", after)):
        rows = []
        for leg in range(1, 5):
            walls = [k for k in shapes if f"_LEG{leg}_" in k and k.startswith(("A01", "A02"))]
            keys = [k for k in shapes if f"_LEG{leg}_" in k]
            axes = [V(*profiles[f"A0{f}_LEG{leg}_POS_P1"]["normal"]) for f in (1, 2)]
            axes = [V(a.x, a.y, 0).normalize() for a in axes]
            sections = []
            for z in planes:
                cutter = Part.makePlane(1000, 1000, V(-500, -500, z), Z)
                points = [v.Point for k in walls for v in shapes[k].section(cutter).Vertexes]
                need(bool(points), f"missing horizontal leg section {leg}/{z}")
                sections.append({"z_mm": z, "section_widths_mm": [
                    max(p.dot(a) for p in points)-min(p.dot(a) for p in points) for a in axes]})
            rows.append({"leg": leg, "bounds_z_mm": [min(shapes[k].BoundBox.ZMin for k in keys),
                                                      max(shapes[k].BoundBox.ZMax for k in keys)],
                         "floor_contact_area_mm2": sum(f.Area for k in keys for f in faces_at(shapes[k], Z, 0)),
                         "top_contact_area_mm2": sum(f.Area for k in keys for f in faces_at(shapes[k], Z, 400)),
                         "wall_floor_area_mm2": sum(f.Area for k in walls for f in faces_at(shapes[k], Z, 0)),
                         "sections": sections,
                         "diaphragm_center_z_mm": [(shapes[k].BoundBox.ZMin+shapes[k].BoundBox.ZMax)/2
                                                  for k in sorted(keys) if k.startswith("A03")]})
        result[label] = {"legs": rows, "bounds_xyzxyz_mm": [
            *(min(getattr(s.BoundBox, k) for s in shapes.values()) for k in ("XMin","YMin","ZMin")),
            *(max(getattr(s.BoundBox, k) for s in shapes.values()) for k in ("XMax","YMax","ZMax"))]}
    return result


def export_candidate(after, features, out):
    doc = App.newDocument("R39C_CR01_DESIGN_ONLY")
    doc.Label = f"ST-001 R39-C CR-01 | {SCOPE}"
    objects = []
    try:
        for feature, keys in features.items():
            obj = doc.addObject("Part::Feature", feature)
            obj.Label = feature
            obj.Shape = after[keys[0]] if len(keys) == 1 else Part.Compound([after[k] for k in keys])
            obj.addProperty("App::PropertyStringList", "SourceMembers", "Provenance")
            obj.SourceMembers = list(keys)
            obj.addProperty("App::PropertyString", "ReferenceCommit", "Provenance")
            obj.ReferenceCommit = CAD
            obj.addProperty("App::PropertyString", "ReviewScope", "Provenance")
            obj.ReviewScope = SCOPE
            objects.append(obj)
        doc.recompute()
        doc.saveAs(str(out / (STEM+".FCStd")))
        Import.export(objects, str(out / (STEM+".step")))
    finally:
        App.closeDocument(doc.Name)


def path_transfer(oc, optimized, baseline, candidate, changed, prior):
    differences = {}
    for ext in ("FCStd", "step"):
        differences[ext] = {}
        for k in candidate[ext]:
            a, b = candidate[ext][k], baseline[ext][k]
            added = a.cut(b).Volume
            removed = b.cut(a).Volume
            need(math.isfinite(added) and math.isfinite(removed) and added >= 0 and removed >= 0,
                 f"invalid difference volume {ext}/{k}")
            differences[ext][k] = {"added_mm3": added, "removed_mm3": removed}
    need(prior["decision"] == "GO" and prior["member_order"] == sorted(optimized) and
         len(prior["disassembly_stages"]) == 22, "baseline trajectory is not applicable")
    pair_list = list(combinations(prior["member_order"], 2))
    results = {}
    for ext, r in prior["readbacks"].items():
        diffs = differences[ext]
        worst = 0.0
        unresolved = []
        checks = Counter()
        for i, stage in enumerate(r["coverage"]):
            bounds = {}
            for idx, method, *v in stage["evaluated_pairs"]:
                need(method in ("AABB", "B", "C"), "unexpected baseline path result")
                bounds[idx] = 0.0 if method == "AABB" else v[0]
            for ref, indices in stage["stationary_proof"].items():
                if ref == "SEPARATED_ENDPOINT":
                    bounds.update(dict.fromkeys(indices, 0.0))
                else:
                    origin = {row[0]: (0.0 if row[1] == "AABB" else row[2])
                              for row in r["coverage"][int(ref)]["evaluated_pairs"]}
                    bounds.update({idx: origin[idx] for idx in indices})
            need(len(bounds) == len(pair_list), "baseline coverage mismatch")
            for idx, bound in bounds.items():
                a,b = pair_list[idx]
                affected = a in changed or b in changed
                if not affected:
                    checks["unchanged"] += 1
                    continue
                # An intersection outside the baseline pair intersection is contained in the
                # union of added material from the two candidate members, at any common pose.
                upper = bound + diffs[a]["added_mm3"] + diffs[b]["added_mm3"]
                worst = max(worst, upper)
                checks["changed_pair_interval"] += 1
                if upper > VOL:
                    unresolved.append({"stage": i, "pair": [a,b], "upper_mm3": upper})
        contained = all(d["added_mm3"] <= 1e-9 for d in diffs.values())
        results[ext] = {"status": "PASS" if contained and not unresolved else "UNRESOLVED",
                        "new_pair_interval_bound_max_mm3": worst, "counts": dict(checks),
                        "outside_volume_nominally_zero": contained, "unresolved": unresolved,
                        "source_stage_count": len(r["coverage"]),
                        "initial_separation_min_mm": min(x[2] for x in r["separated_endpoint"])
                        if contained else None}
    return results, differences


def preview(before, after, out):
    """Project B-rep edges into fixed SVG panels for human review."""
    def iso(v):
        return 0.83*v.x+0.55*v.y, -v.z+0.28*v.y-0.20*v.x
    def lines(shapes, color, tx):
        paths = []
        for key, shape in shapes.items():
            tint = color if key.startswith(("A01","A02","A03","A04")) else "#a5acb1"
            for e in shape.Edges:
                a, b = (iso(q.Point) for q in e.Vertexes)
                paths.append(f'<path stroke="{tint}" d="M {tx+0.72*a[0]:.3f} {456+0.72*a[1]:.3f} '
                             f'L {tx+0.72*b[0]:.3f} {456+0.72*b[1]:.3f}"/>')
        return "".join(paths)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="530" viewBox="0 0 1100 530">'
           '<rect width="1100" height="530" fill="#f6f7f8"/>'
           '<path stroke="#cad1d6" d="M550 80V485"/>'
           '<g font-family="sans-serif" fill="#23343e">'
           '<text x="34" y="38" font-size="22">ST-001 R39-C / CR-01 — body comparison</text>'
           '<text x="34" y="68" font-size="14">DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE</text>'
           '<text x="34" y="108" font-size="17">Pinned CAD 6454fbd</text>'
           '<text x="582" y="108" font-size="17">CR-01 perpendicular-profile candidate</text>'
           '<text x="34" y="505" font-size="14">Axonometric B-rep edges. Colored: A01–A04. Gray: frozen B01/C01/E01 members.</text></g>'
           '<g fill="none" stroke-width="0.9" opacity="0.78">'+lines(before,"#316177",275)
           +lines(after,"#b3411c",825)+'</g></svg>')
    (out/"COMPARISON_REVIEW.svg").write_text(svg+"\n")


def controls(oc):
    square = [(0,0),(4,0),(4,4),(0,4)]
    need(abs(common_profile(square,(1,0)).Area-12) < EPS, "intersection control failed")
    moved = [(x+1,y) for x,y in square]
    need(abs(face2(convex_hull(square+moved)).Area-20) < EPS, "through slot union control failed")
    a,b=Part.makeBox(1,1,1),Part.makeBox(1,1,1,V(1,0,0))
    need(abs(contact_area(a,b)-1) < EPS and oc.pose_overlap(a,b,oc.ZERO) <= VOL,
         "coplanar contact control failed")
    need(abs(Part.makeBox(2,1,1).cut(a).Volume-1) < EPS, "protrusion detection control failed")
    return {"common_section": "PASS", "through_slot_sweep": "PASS",
            "contact_without_penetration": "PASS", "protrusion_detection": "PASS"}


def dump(path, data):
    path.write_text(json.dumps(data, indent=1, sort_keys=True, allow_nan=False)+"\n")


def run(out):
    oc, d = module(B1,"R37C_B1"), module(R37D,"R37D")
    prior = json.loads(blob(R37D, f"{ROOT}/R37D/EVIDENCE.json"))
    a_study = json.loads(blob(R39B,f"{ROOT}/R39A/PROFILES.json"))
    b_study = json.loads(blob(R39B,f"{ROOT}/R39B/EVIDENCE.json"))
    profiles = {m["id"]:m for m in a_study["members"]}
    changes = {m["id"]:m for m in b_study["rows"]}
    need(len(profiles) == 80 and len(changes) == 52 and
         set(changes) == {k for k,p in profiles.items() if p["status"] != "2D_COMPATIBLE"} and
         len({p["group"] for p in profiles.values()}) == 52, "baseline member/group mismatch")

    with tempfile.TemporaryDirectory(prefix="r39c-pinned-") as tmp:
        temp = Path(tmp)
        inputs = oc.verified_sources(temp)
        need(oc.CAD_COMMIT == CAD and inputs == prior["inputs"], "reference hash mismatch")
        step = temp/(oc.STEM+".step")
        features, points, entities, _ = d.step_supports(oc,step.read_text(encoding="ascii"))
        need(set(features) == {p["feature"] for p in json.loads(blob(CAD,
             f"{ROOT}/NATIVE_CAD_CANDIDATE/QA.json"))["members"].values()} and
             all(entities[k] == p["entity"] for k,p in profiles.items()), "source ID mismatch")
        baseline = {ext:d.read_format(oc,temp/(oc.STEM+"."+ext),features,points)[0]
                    for ext in ("FCStd","step")}

    evidence = {"scope": SCOPE,"inputs":inputs,"reference_cad":CAD,"r39b":R39B,"r37d":R37D,
                "kernel":{"FreeCAD":App.Version(),"OCCT":Part.OCC_VERSION},"controls":controls(oc),
                "thresholds":{"linear_mm":EPS,"volume_mm3":VOL,"area_mm2":AREA},
                "correction_cycles":{"software":2,"geometry":0}}
    before = baseline["FCStd"]
    after, all_slots = {}, {}
    for key in before:
        if key in changes:
            after[key], slots = candidate_member(before[key],profiles[key],changes[key])
            if slots:
                all_slots[key]=slots
        else:
            after[key]=before[key].copy()
    need(sum(map(len,all_slots.values())) == 12, "missing through-slots")
    export_candidate(after,features,out)
    preview(before,after,out)
    raw_candidate = {k:oc.vertex_coords(s) for k,s in after.items()}
    candidate = {ext:d.read_format(oc,out/(STEM+"."+ext),features,raw_candidate)[0]
                 for ext in ("FCStd","step")}
    print("CAD exported and read back",flush=True)
    evidence["through_cut"] = {ext:{k:through_cut(oc,s,V(*profiles[k]["normal"])) for k,s in solids.items()}
                               for ext,solids in candidate.items()}
    evidence["dimensions"] = dimensional_checks(before,candidate["FCStd"],profiles)
    evidence["rail_wall"] = [{"interface":x["interface"],"pair":[x["rail"],x["wall"]],
                              "baseline_area_mm2":x["area"],
                              "candidate":contact(oc,candidate["FCStd"][x["rail"]],
                                                   candidate["FCStd"][x["wall"]])}
                             for x in b_study["interfaces"]]
    evidence["internal_pairs"] = local_checks(oc,before,candidate["FCStd"])
    evidence["pockets"] = diaphragm_checks(oc,before,candidate["FCStd"],profiles,all_slots)
    print("Fit and dimensions checked",flush=True)
    evidence["trajectories"], differences = path_transfer(
        oc,after,baseline,candidate,set(changes),prior)
    evidence["members"] = {
        k:{"group":profiles[k]["group"],"feature":next(f for f,ids in features.items() if k in ids),
           "source_step_entity":entities[k],"changed": k in changes,
           "source_bounds_xyzxyz_mm":oc.bounds(before[k]),
           "candidate_bounds_xyzxyz_mm":oc.bounds(candidate["FCStd"][k]),
           "source_volume_mm3":before[k].Volume,"candidate_volume_mm3":candidate["FCStd"][k].Volume,
           "difference":{ext:diff[k] for ext,diff in differences.items()}}
        for k in sorted(after)
    }
    evidence["frozen_check"] = {ext:{k:{"max_vertex_delta_mm":oc.vertex_delta(
        oc.vertex_coords(candidate[ext][k]),oc.vertex_coords(baseline[ext][k])), **diff[k]}
        for k in sorted(after) if k not in changes} for ext,diff in differences.items()}
    evidence["outputs"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in (out/(STEM+".FCStd"),out/(STEM+".step"),out/"COMPARISON_REVIEW.svg")}
    issues=[]
    if any(c["status"]!="PASS" for x in evidence["through_cut"].values() for c in x.values()):
        issues.append("perpendicular profile readback")
    if any(x["max_vertex_delta_mm"]>EPS or x["added_mm3"]>VOL or x["removed_mm3"]>VOL
           for y in evidence["frozen_check"].values() for x in y.values()):
        issues.append("frozen member changed")
    if any(r["candidate"]["common_volume_mm3"]>VOL or r["candidate"]["face_contact_mm2"]+AREA<r["baseline_area_mm2"]
           for r in evidence["rail_wall"]):
        issues.append("rail/wall contact loss or interference")
    if any(p["candidate"]["common_volume_mm3"]>VOL or
           p["candidate"]["face_contact_mm2"]+AREA<p["baseline"]["face_contact_mm2"]
           for p in evidence["internal_pairs"]):
        issues.append("local corner / lamination / diaphragm / cap contact loss or interference")
    if any(not p["retention_geometry_verified"] or p["backing_coverage_mm2"]+AREA<p["slot_mm2"]
           for p in evidence["pockets"]):
        issues.append("diaphragm shoulder/retention or backing")
    if any(d["top_contact_area_mm2"]+AREA < b["top_contact_area_mm2"] or
           d["floor_contact_area_mm2"]+AREA < b["floor_contact_area_mm2"]
           for d,b in zip(evidence["dimensions"]["candidate"]["legs"],evidence["dimensions"]["baseline"]["legs"])):
        issues.append("top/floor planar bearing loss")
    if any(abs(d["bounds_z_mm"][0]) > EPS or abs(d["bounds_z_mm"][1]-400) > EPS or
           any(abs(v-50)>EPS for s in d["sections"] for v in s["section_widths_mm"]) or
           any(abs(v-w)>EPS for v,w in zip(sorted(d["diaphragm_center_z_mm"]), (125,200,275)))
           for d in evidence["dimensions"]["candidate"]["legs"]):
        issues.append("frozen body height, sampled section or diaphragm center mismatch")
    if any(t["status"]!="PASS" for t in evidence["trajectories"].values()):
        issues.append("affected assembly intervals")
    evidence["decision"] = "REVISE" if issues else "GO"
    evidence["review_findings"] = issues
    dump(out/"EVIDENCE.json", evidence)
    print(evidence["decision"],flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    run(args.out.resolve())
