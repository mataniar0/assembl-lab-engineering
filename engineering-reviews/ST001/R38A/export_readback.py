#!/usr/bin/env python3
"""Tessellate the pinned STEP and verify the actual GLB against both CAD files."""
import argparse
from base64 import b64decode, b64encode
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import chain
import json
from math import isfinite
from pathlib import Path
import re
from struct import pack, unpack_from

import FreeCAD as App
import Part


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'NATIVE_CAD_CANDIDATE'
COMMIT = '6454fbd54ef8417ad61887ca4a919b2662bb9b5d'
STEM = 'ST001_NATIVE_CAD_CANDIDATE_DESIGN_ONLY'
MODEL = 'ST001_R38A_BODY_DESIGN_ONLY.glb'
VIEWER = 'VIEW_3D_DESIGN_ONLY.html'
SCOPE = 'DESIGN_ONLY / NO_CUT / NO_OCCUPANT_USE'
PINS = {
    f'{STEM}.FCStd': '9d2ab5ab16f7e165a10c057fd7ee09cfeb30146c85451282199771474b50451a',
    f'{STEM}.step': '7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e',
    'QA.json': '29c4807605dbaf8561092857a028f519eb9b7d1645e2ab43815d1cd29d07fa60',
}
VIEWER_PAYLOAD = re.compile(rb'(?<=id="glb-data">)[A-Za-z0-9+/=]*(?=</script>)')
CAD_EPS = 1e-6  # mm, STEP decimal readback against native corner positions
GLB_EPS = 5e-5  # mm, allowance for metre Float32 serialization
DEFLECTION = 0.01  # mm, kernel tessellation; pinned source is entirely planar and linear
FAMILIES = {
    'A01': (16, (.70, .47, .26)), 'A02': (16, (.70, .47, .26)),
    'A03': (12, (.84, .62, .39)), 'A04': (8, (.55, .33, .18)),
    'B01': (4, (.68, .43, .24)), 'C01': (16, (.62, .38, .20)),
    'E01': (8, (.80, .56, .32)),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def file_info(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def points(shape):
    return [v.Point for v in shape.Vertexes]


def nearest(points_, point, tolerance):
    hits = [i for i, candidate in enumerate(points_) if (point - candidate).Length <= tolerance]
    require(len(hits) == 1, f'corner does not map uniquely within {tolerance:g} mm: {tuple(point)}')
    return hits[0]


def edge_key(a, b):
    return min(a, b), max(a, b)


def face_edges(face, corners):
    edges = []
    for wire in face.Wires:
        require(wire.isClosed(), 'open source face wire')
        for edge in wire.Edges:
            require(isinstance(edge.Curve, Part.Line) and len(edge.Vertexes) == 2, 'nonlinear source edge')
            a, b = (nearest(corners, point, CAD_EPS) for point in points(edge))
            edges.append(edge_key(a, b))
    return tuple(sorted(edges))


def face_signature(shape, corners):
    return Counter(face_edges(face, corners) for face in shape.Faces)


def bounds(points_):
    return [[float(f(p[i] for p in points_)) for i in range(3)] for f in (min, max)]


def step_products(source, features):
    """Follow the pinned AP214 product labels to their actual B-rep entities and vertices."""
    entities = {int(i): v for i, v in re.findall(r'#(\d+)\s*=\s*([^;]+);', source)}

    def refs(value):
        return [int(i) for i in re.findall(r'#(\d+)', value)]

    def point(entity):
        return App.Vector(*map(float, entities[entity].rsplit('(', 1)[1].split(')', 1)[0].split(',')))

    transforms = [refs(v) for v in entities.values() if v.startswith('ITEM_DEFINED_TRANSFORMATION(')]
    require('SI_UNIT(.MILLI.,.METRE.)' in source and len(transforms) == 72, 'STEP units or transform count')
    require(all(len(t) == 2 and [point(i) for i in refs(entities[t[0]])] ==
                [point(i) for i in refs(entities[t[1]])] for t in transforms), 'STEP placement is not identity')
    mapped = {}
    seen = set()
    for value in entities.values():
        if not value.startswith('SHAPE_DEFINITION_REPRESENTATION('):
            continue
        product_shape, representation = refs(value)
        definition = refs(entities[product_shape])[0]
        formation = refs(entities[definition])[0]
        product = refs(entities[formation])[0]
        label = entities[product].split("'")[1]
        if label not in features:
            continue
        ids = [i for i in refs(entities[representation]) if entities[i].startswith('MANIFOLD_SOLID_BREP(')]
        names = features[label]
        require(label not in seen and len(ids) == len(names), f'STEP product cardinality: {label}')
        seen.add(label)
        for name, solid_id in zip(names, ids):
            shell, = refs(entities[solid_id])
            used = set()
            for face in refs(entities[shell]):
                *wires, surface = refs(entities[face])
                require(entities[surface].startswith('PLANE('), f'nonplanar STEP face {name}')
                for wire in wires:
                    loop, = refs(entities[wire])
                    for edge in refs(entities[loop]):
                        curve, = refs(entities[edge])
                        a, b, line = refs(entities[curve])
                        require(entities[line].startswith('LINE('), f'nonlinear STEP edge {name}')
                        used.update((a, b))
            require(used and name not in mapped, f'missing or duplicate STEP product member {name}')
            mapped[name] = (solid_id, [point(refs(entities[i])[0]) for i in sorted(used)])
    require(seen == set(features) and len(mapped) == len({v[0] for v in mapped.values()}) == 80,
            'STEP product inventory incomplete')
    return mapped


def load_source():
    info = {name: file_info(SOURCE / name) for name in PINS}
    require(all(info[name]['sha256'] == digest for name, digest in PINS.items()), 'pinned CAD digest mismatch')
    qa = json.loads((SOURCE / 'QA.json').read_bytes())
    doc = App.openDocument(str(SOURCE / f'{STEM}.FCStd'))
    features = {o.Label: list(o.SourceMembers) for o in doc.Objects if o.TypeId == 'Part::Feature'}
    sizes = Counter(map(len, features.values()))
    require(len(doc.Objects) == len(features) == 72 and sizes == {1: 68, 3: 4}, 'FCStd feature inventory')
    names = list(chain.from_iterable(features.values()))
    require(len(names) == len(set(names)) == 80 and set(names) == set(qa['members']), 'FCStd/BOM member inventory')
    require(all(qa['members'][name]['feature'] == feature for feature, members in features.items() for name in members),
            'FCStd/BOM feature linkage')
    require(Counter(n.split('_')[0] for n in names) == {k: v[0] for k, v in FAMILIES.items()}, 'BOM family counts')
    step = SOURCE / f'{STEM}.step'
    mapped = step_products(step.read_text('ascii'), features)
    step_solids = Part.read(str(step)).Solids
    require(len(step_solids) == 80, 'kernel STEP inventory count')
    step_points = [points(solid) for solid in step_solids]
    native = {}
    for obj in doc.Objects:
        solids = obj.Shape.Solids
        require(len(obj.SourceMembers) == len(solids), f'FCStd member count {obj.Label}')
        native.update(zip(obj.SourceMembers, solids))
    require(set(native) == set(mapped), 'CAD/STEP identity sets differ')
    remaining = set(range(len(step_solids)))
    indexed = {}
    native_corner_error = 0.0
    for name, (entity, labelled_points) in mapped.items():
        raw_box = bounds(labelled_points)
        possible = [i for i in remaining if max(abs(a - b) for a, b in zip(chain(*raw_box),
                    chain(*bounds(step_points[i])))) <= CAD_EPS]
        require(len(possible) == 1, f'STEP world envelope does not map uniquely: {name}')
        index, = possible
        remaining.remove(index)
        solid, corners = step_solids[index], step_points[index]
        require(len({nearest(corners, p, CAD_EPS) for p in labelled_points}) == len(corners), f'STEP corner loss {name}')
        ref = native[name]
        ids = [nearest(corners, p, CAD_EPS) for p in points(ref)]
        require(len(ids) == len(set(ids)) == len(corners), f'FCStd corner inventory {name}')
        native_corner_error = max(native_corner_error, *((p - corners[i]).Length for i, p in zip(ids, points(ref))))
        require(face_signature(ref, corners) == face_signature(solid, corners), f'FCStd/STEP contour mismatch {name}')
        require(solid.isClosed() and solid.Volume > 0, f'STEP shell unsuitable for display {name}')
        indexed[name] = (solid, corners, entity)
    require(not remaining, 'unmapped STEP solids')
    App.closeDocument(doc.Name)
    return qa, indexed, info, native_corner_error


def to_gltf(p):
    return p.x * .001, p.z * .001, -p.y * .001


def from_gltf(p):
    x, y, z = p
    return App.Vector(x * 1000, -z * 1000, y * 1000)


def flat_normal(face):
    return face.normalAt(*face.Surface.parameter(face.CenterOfMass))


def export_glb(indexed, qa):
    binary = bytearray()
    scene = {'asset': {'version': '2.0', 'generator': 'ST-001 R38-A FreeCAD/OCCT STEP tessellation',
                      'extras': {'scope': SCOPE, 'source_commit': COMMIT, 'source_units': 'mm', 'units': 'm',
                                 'axis_map': ["+X", "+Z", "-Y"], 'source_origin_preserved': True}},
             'scene': 0, 'scenes': [{'name': 'ST-001 body', 'nodes': []}], 'nodes': [], 'meshes': [],
             'accessors': [], 'bufferViews': [], 'buffers': [], 'materials': []}
    for family, (_, color) in FAMILIES.items():
        scene['materials'].append({'name': family, 'pbrMetallicRoughness': {'baseColorFactor': [*color, 1],
                                    'metallicFactor': 0, 'roughnessFactor': .82}})

    def accessor(rows, type_, component, width, target):
        index = len(scene['accessors'])
        scene['bufferViews'].append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(rows) * width,
                                     'target': target})
        result = {'bufferView': index, 'componentType': component, 'count': len(rows), 'type': type_}
        if type_ == 'VEC3':
            result['min'], result['max'] = bounds(rows)
        scene['accessors'].append(result)
        for row in rows:
            binary.extend(pack('<3f', *row) if type_ == 'VEC3' else pack('<I', row))
        return index

    for name in sorted(indexed):
        solid, _, entity = indexed[name]
        positions, normals, indices = [], [], []
        for face in solid.Faces:
            require(isinstance(face.Surface, Part.Plane), f'nonplanar kernel face {name}')
            vertices, triangles = face.tessellate(DEFLECTION)
            normal = flat_normal(face)
            offset = len(positions)
            # Bounds are derived from the exact serialized Float32 values.
            positions.extend(unpack_from('<3f', pack('<3f', *to_gltf(p))) for p in vertices)
            normals.extend([unpack_from('<3f', pack('<3f', normal.x, normal.z, -normal.y))] * len(vertices))
            for a, b, c in triangles:
                if (vertices[b] - vertices[a]).cross(vertices[c] - vertices[a]).dot(normal) < 0:
                    b, c = c, b
                indices.extend(offset + i for i in (a, b, c))
        attrs = {'POSITION': accessor(positions, 'VEC3', 5126, 12, 34962),
                 'NORMAL': accessor(normals, 'VEC3', 5126, 12, 34962)}
        primitive = {'attributes': attrs, 'indices': accessor(indices, 'SCALAR', 5125, 4, 34963), 'mode': 4,
                     'material': list(FAMILIES).index(name.split('_')[0])}
        mesh = len(scene['meshes'])
        scene['meshes'].append({'name': name, 'primitives': [primitive]})
        scene['scenes'][0]['nodes'].append(mesh)
        scene['nodes'].append({'name': name, 'mesh': mesh, 'extras': {
            'source_feature': qa['members'][name]['feature'], 'step_manifold_solid_brep': entity}})
    scene['buffers'].append({'byteLength': len(binary)})
    return encode_glb(scene, binary)


def encode_glb(scene, binary):
    document = json.dumps(scene, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
    document += b' ' * (-len(document) % 4)
    return (pack('<4sII', b'glTF', 2, 28 + len(document) + len(binary)) +
            pack('<I4s', len(document), b'JSON') + document + pack('<I4s', len(binary), b'BIN\0') + binary)


def read_glb(raw):
    require(len(raw) >= 28 and unpack_from('<4sII', raw) == (b'glTF', 2, len(raw)), 'GLB header/length')
    size, tag = unpack_from('<I4s', raw, 12)
    require(tag == b'JSON' and size % 4 == 0 and 0 < size <= len(raw) - 28, 'GLB JSON chunk')
    scene = json.loads(raw[20:20 + size])
    binary = raw[28 + size:]
    require(unpack_from('<I4s', raw, 20 + size) == (len(binary), b'BIN\0') and len(binary) % 4 == 0
            and scene['buffers'] == [{'byteLength': len(binary)}], 'GLB BIN chunk/length')
    return scene, binary


def verify_glb(raw, indexed, qa):
    scene, binary = read_glb(raw)
    extras = scene['asset']['extras']
    require(scene['asset']['version'] == '2.0' and extras == {
        'scope': SCOPE, 'source_commit': COMMIT, 'source_units': 'mm', 'units': 'm',
        'axis_map': ['+X', '+Z', '-Y'], 'source_origin_preserved': True}, 'GLB unit, axis or source metadata')
    nodes, meshes = scene['nodes'], scene['meshes']
    require(scene['scene'] == 0 and len(scene['scenes']) == 1 and len(nodes) == len(meshes) == len(indexed)
            and scene['scenes'][0]['nodes'] == list(range(len(nodes))), 'GLB scene inventory')
    require({n['name'] for n in nodes} == set(indexed) and sorted(n['mesh'] for n in nodes) == list(range(len(nodes))),
            'GLB missing or duplicate named member/mesh')
    require(len(scene['accessors']) == len(scene['bufferViews']) == len(nodes) * 3, 'GLB accessor inventory')
    used_views = {}
    used_accessors = set()

    def rows(index, type_, component, size, fmt, target):
        require(type(index) is int and 0 <= index < len(scene['accessors']) and index not in used_accessors,
                'GLB accessor reuse or invalid index')
        used_accessors.add(index)
        accessor = scene['accessors'][index]
        keys = {'bufferView', 'componentType', 'count', 'type'}
        require(set(accessor) == (keys | {'min', 'max'} if type_ == 'VEC3' else keys)
                and accessor['type'] == type_ and accessor['componentType'] == component, 'GLB accessor layout')
        vi = accessor['bufferView']
        require(type(vi) is int and 0 <= vi < len(scene['bufferViews']) and vi not in used_views, 'GLB bufferView reuse/index')
        view = scene['bufferViews'][vi]
        count = accessor['count']
        start = view['byteOffset']
        require(type(count) is int and count > 0 and type(start) is int and start % 4 == 0
                and 0 <= start < len(binary) and 0 < count * size <= len(binary) - start
                and view == {'buffer': 0, 'byteOffset': start, 'byteLength': count * size, 'target': target},
                'GLB bufferView bounds/layout')
        used_views[vi] = (start, start + count * size)
        result = [unpack_from(fmt, binary, start + i * size) for i in range(count)]
        if type_ == 'VEC3':
            require(all(isfinite(v) for row in result for v in row), 'GLB nonfinite attribute')
            require(bounds(result) == [accessor['min'], accessor['max']], 'GLB accessor min/max inconsistent with bytes')
        return result

    result = {'members': {}, 'triangles': 0, 'faces': 0, 'face_wires': 0, 'corner_records': 0,
              'max_corner_delta_mm': 0.0, 'max_envelope_delta_mm': 0.0,
              'max_face_area_delta_mm2': 0.0, 'max_centroid_delta_mm': 0.0, 'max_volume_delta_mm3': 0.0}
    step_world, mesh_world = [], []
    for node in nodes:
        name = node['name']
        solid, corners, entity = indexed[name]
        feature = qa['members'][name]['feature']
        require(set(node) == {'mesh', 'name', 'extras'} and node['extras'] == {
            'source_feature': feature, 'step_manifold_solid_brep': entity}, f'GLB actor/placement metadata {name}')
        mesh = meshes[node['mesh']]
        require(mesh['name'] == name and len(mesh['primitives']) == 1, f'GLB mesh label {name}')
        primitive, = mesh['primitives']
        attrs = primitive['attributes']
        require(set(attrs) == {'POSITION', 'NORMAL'} and primitive['mode'] == 4 and
                primitive['material'] == list(FAMILIES).index(name.split('_')[0]), f'GLB primitive {name}')
        mesh_points = [from_gltf(point) for point in rows(attrs['POSITION'], 'VEC3', 5126, 12, '<3f', 34962)]
        normals = rows(attrs['NORMAL'], 'VEC3', 5126, 12, '<3f', 34962)
        indices = [i for i, in rows(primitive['indices'], 'SCALAR', 5125, 4, '<I', 34963)]
        require(len(mesh_points) == len(normals) and len(indices) % 3 == 0
                and set(indices) == set(range(len(mesh_points))), f'GLB orphan/index topology {name}')
        corner_ids = [nearest(corners, p, GLB_EPS) for p in mesh_points]
        require(set(corner_ids) == set(range(len(corners))), f'GLB missed STEP corners {name}')
        step_world.extend(corners)
        mesh_world.extend(mesh_points)
        corner_delta = max((p - corners[i]).Length for p, i in zip(mesh_points, corner_ids))
        cad_box, mesh_box = bounds(corners), bounds(mesh_points)
        envelope_delta = max(abs(a - b) for a, b in zip(chain(*cad_box), chain(*mesh_box)))
        require(envelope_delta <= GLB_EPS, f'GLB envelope mismatch {name}')

        face_corners = [set(nearest(corners, p, CAD_EPS) for p in points(f)) for f in solid.Faces]
        face_normals = [flat_normal(f) for f in solid.Faces]
        face_triangles = defaultdict(list)
        seen_triangles = set()
        volume = 0.0
        moment = App.Vector()
        origin = solid.CenterOfMass
        for a, b, c in zip(indices[::3], indices[1::3], indices[2::3]):
            ids = (corner_ids[a], corner_ids[b], corner_ids[c])
            unique = tuple(sorted(ids))
            require(len(set(ids)) == 3 and unique not in seen_triangles, f'GLB repeated/degenerate triangle {name}')
            seen_triangles.add(unique)
            p, q, r = (mesh_points[i] for i in (a, b, c))
            cross = (q - p).cross(r - p)
            require(cross.Length > CAD_EPS, f'GLB zero-area triangle {name}')
            actual_normal = from_gltf(normals[a]) * .001
            candidates = [i for i, face in enumerate(face_corners) if set(ids) <= face and
                          actual_normal.dot(face_normals[i]) > .99999]
            require(len(candidates) == 1, f'GLB triangle lacks unique CAD face {name}')
            fi, = candidates
            require(cross.dot(face_normals[fi]) > 0 and all((from_gltf(normals[j]) * .001 -
                    face_normals[fi]).Length < 1e-6 for j in (a, b, c)), f'GLB winding/normals {name}')
            face = solid.Faces[fi]
            require(face.isInside((p + q + r) / 3, GLB_EPS, True), f'GLB triangle outside source face {name}')
            face_triangles[fi].append((ids, cross.Length / 2))
            dv = (p - origin).dot((q - origin).cross(r - origin)) / 6
            volume += dv
            moment += (origin + p + q + r) * (dv / 4)
        require(len(face_triangles) == len(solid.Faces), f'GLB missing faces {name}')
        num_wires = 0
        area_delta = 0.0
        for fi, face in enumerate(solid.Faces):
            edge_counts = Counter()
            for (a, b, c), _ in face_triangles[fi]:
                edge_counts.update((edge_key(a, b), edge_key(b, c), edge_key(c, a)))
            boundary = tuple(sorted(edge for edge, count in edge_counts.items() if count == 1))
            require(all(n in (1, 2) for n in edge_counts.values()) and boundary == face_edges(face, corners),
                    f'GLB contour differs from source (including inner wires) {name}, face {fi + 1}')
            face_delta = abs(sum(area for _, area in face_triangles[fi]) - face.Area)
            require(face_delta <= 2 * GLB_EPS * sum(e.Length for e in face.Edges), f'GLB face area mismatch {name}')
            area_delta = max(area_delta, face_delta)
            num_wires += len(face.Wires)
        volume_delta = abs(volume - solid.Volume)
        require(volume > 0 and volume_delta < GLB_EPS * solid.Area, f'GLB signed volume mismatch {name}')
        centroid = moment / volume
        centroid_delta = (centroid - origin).Length
        require(centroid_delta < 5 * GLB_EPS, f'GLB centroid mismatch {name}')
        result['triangles'] += len(indices) // 3
        result['faces'] += len(solid.Faces)
        result['face_wires'] += num_wires
        result['corner_records'] += len(mesh_points)
        for metric, value in (('corner_delta_mm', corner_delta), ('envelope_delta_mm', envelope_delta),
                              ('face_area_delta_mm2', area_delta), ('centroid_delta_mm', centroid_delta),
                              ('volume_delta_mm3', volume_delta)):
            result['max_' + metric] = max(value, result['max_' + metric])
        result['members'][name] = {'source_feature': feature, 'step_solid_entity': entity,
            'step_bounds_mm': cad_box, 'glb_bounds_in_cad_mm': mesh_box, 'step_centroid_mm': list(origin),
            'glb_centroid_in_cad_mm': list(centroid), 'cad_volume_mm3': solid.Volume, 'glb_volume_mm3': volume,
            'triangles': len(indices) // 3, 'faces': len(solid.Faces), 'face_wires': num_wires}
    cursor = 0
    for start, end in sorted(used_views.values()):
        require(start == cursor, 'GLB binary gaps or overlap')
        cursor = end
    require(cursor == len(binary), 'GLB trailing/unread binary bytes')
    result['step_bounds_mm'] = bounds(step_world)
    result['glb_bounds_in_cad_mm'] = bounds(mesh_world)
    height = result['step_bounds_mm'][1][2] - result['step_bounds_mm'][0][2]
    require(abs(height - 400) <= CAD_EPS, 'body height does not match 400 mm reference')
    return result


def negative_controls(raw, indexed, qa):
    for case, reason in (('missing_node', 'inventory'), ('duplicate_id', 'duplicate named'),
                         ('axis_metadata', 'axis or source'), ('shifted_vertex', 'corner does not map'),
                         ('flipped_triangle', 'winding/normals')):
        scene, data = read_glb(raw)
        data = bytearray(data)
        first = scene['meshes'][0]['primitives'][0]
        if case == 'missing_node':
            scene['nodes'].pop()
        elif case == 'duplicate_id':
            scene['nodes'][1]['name'] = scene['nodes'][0]['name']
        elif case == 'axis_metadata':
            scene['asset']['extras']['axis_map'] = ['+X', '+Y', '+Z']
        elif case == 'shifted_vertex':
            accessor = scene['accessors'][first['attributes']['POSITION']]
            offset = scene['bufferViews'][accessor['bufferView']]['byteOffset']
            x, = unpack_from('<f', data, offset)
            data[offset:offset + 4] = pack('<f', x + .0001)
            positions = [unpack_from('<3f', data, offset + i * 12) for i in range(accessor['count'])]
            accessor['min'], accessor['max'] = bounds(positions)
        else:
            accessor = scene['accessors'][first['indices']]
            offset = scene['bufferViews'][accessor['bufferView']]['byteOffset']
            data[offset + 4:offset + 12] = data[offset + 8:offset + 12] + data[offset + 4:offset + 8]
        try:
            verify_glb(encode_glb(scene, data), indexed, qa)
        except ValueError as error:
            require(reason in str(error), f'{case} rejected for unexpected reason: {error}')
            yield case
        else:
            raise ValueError(f'negative control incorrectly passed: {case}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=HERE)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    qa, indexed, inputs, native_error = load_source()
    model = args.out / MODEL
    raw = model.read_bytes() if args.verify_only else export_glb(indexed, qa)
    evidence = verify_glb(raw, indexed, qa)
    controls = list(negative_controls(raw, indexed, qa))
    viewer = args.out / VIEWER
    if not args.verify_only:
        model.write_bytes(raw)
        template = (HERE / VIEWER).read_bytes()
        filled, replacements = VIEWER_PAYLOAD.subn(b64encode(raw), template)
        require(replacements == 1, 'viewer model slot missing or ambiguous')
        viewer.write_bytes(filled)
    payloads = VIEWER_PAYLOAD.findall(viewer.read_bytes())
    require(len(payloads) == 1 and b64decode(payloads[0], validate=True) == raw, 'viewer GLB mismatch')
    evidence = {'scope': SCOPE, 'source_commit': COMMIT, 'source_files': inputs,
        'outputs': {path.name: file_info(path) for path in (model, viewer)},
        'tools': {'FreeCAD': '.'.join(App.Version()[:3]), 'OCCT': Part.OCC_VERSION},
        'units': {'CAD': 'mm', 'GLB': 'm'}, 'axis_map': ['+X', '+Z', '-Y'],
        'source_features': 72, 'source_solids': 80, 'max_fcstd_to_step_corner_delta_mm': native_error,
        'represented_family_counts': {k: v[0] for k, v in FAMILIES.items()},
        'not_represented': {'source_excluded_ids': qa['omitted_in_R21_scene'], 'disc': 'outside pinned source'},
        'tolerances_mm': {'FCStd_to_STEP': CAD_EPS, 'STEP_to_GLB': GLB_EPS, 'tessellation_deflection': DEFLECTION},
        'negative_controls_rejected': controls, **evidence}
    text = json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + '\n'
    if args.verify_only:
        require(text == (args.out / 'MANIFEST.json').read_text(), 'stored manifest differs from new readback')
    else:
        (args.out / 'MANIFEST.json').write_text(text)
    print(f'PASS · 72 source features / 80 GLB members · {evidence["triangles"]} triangles / '
          f'{evidence["faces"]} faces / {evidence["face_wires"]} wires · {len(controls)} negative controls')


if __name__ == '__main__':
    main()
