import itertools
import json
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).parent
DEST = ROOT / 'delivery'
cases = json.loads((ROOT / 'cases.json').read_text(encoding='utf-8'))
manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
textures = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))['textures']


def close(a, b, eps=3e-6):
    return all(abs(x - y) <= eps for x, y in zip(a, b))


def check(data, obj, face_ids, world):
    mesh = obj.data
    assert mesh.has_custom_normals and len(mesh.polygons) == len(face_ids), obj.name
    assert set(mesh.uv_layers.keys()) == set(data['uvs']), (obj.name, mesh.uv_layers.keys())
    offsets = [0, *itertools.accumulate(data['counts'])]
    y_up = data['up_axis'] == 'y'
    verts = [(x * .01, (-z if y_up else y) * .01, (y if y_up else z) * .01) for x, y, z in data['verts']]
    coords = [obj.matrix_world @ v.co if world else v.co for v in mesh.vertices]
    source_materials = list(data['materials'])
    for f, poly in zip(face_ids, mesh.polygons):
        indices = range(offsets[f], offsets[f+1])
        loops = tuple(poly.loop_indices)
        assert len(loops) == len(indices), (obj.name, f, len(loops), len(indices))
        corners = [verts[data['corners'][i]] for i in indices]
        face = [coords[i] for i in poly.vertices]
        match = next((i for i in range(len(face)) if all(close(a, b) for a, b in zip(face[i:] + face[:i], corners))), None)
        assert match is not None, (obj.name, f, face, corners)
        loops = loops[match:] + loops[:match]
        mat = mesh.materials[poly.material_index]
        assert mat['maya_material'] == source_materials[data['face_materials'][f]], (obj.name, f, mat.name)
        for layer in mesh.uv_layers:
            source_uv = data['uvs'][layer.name]
            for actual, expected in zip(loops, indices):
                uid = source_uv['ids'][expected]
                expected_uv = source_uv['coords'][uid] if uid >= 0 else (0, 0)
                assert close(layer.uv[actual].vector, expected_uv), (obj.name, f, layer.name, actual, expected_uv)
                if not world:
                    mask = mesh.attributes.get('maya_' + layer.name + '_assigned')
                    assert (mask is None and uid >= 0) or (mask is not None and mask.data[actual].value == (uid >= 0)), (obj.name, f, layer.name)
        collapsed = {i for i, a in enumerate(corners) if any(i != j and close(a, b) for j, b in enumerate(corners))}
        for corner, (actual, expected) in enumerate(zip(loops, indices)):
            x, y, z = data['normals'][data['normal_ids'][expected]]
            ref = Vector((x, -z, y) if y_up else (x, y, z))
            if ref.length < 1e-6:
                continue
            got = Vector(mesh.corner_normals[actual].vector)
            if world:
                got = obj.matrix_world.to_3x3() @ got
            if got.length >= 1e-6 and got.normalized().dot(ref.normalized()) > .998:
                continue
            assert corner in collapsed, (obj.name, f, actual, got, ref)


def bounds(obj, axis):
    coords = [(obj.matrix_world @ v.co)[axis] for v in obj.data.vertices]
    return min(coords), max(coords)


def check_materials(data):
    for mat in bpy.data.materials:
        name = mat.get('maya_material')
        if name not in data['materials']:
            continue
        info = data['materials'][name]
        nodes = [node for node in mat.node_tree.nodes if node.type == 'TEX_IMAGE']
        for key in ('base', 'normal', 'alpha', 'specular'):
            if info[key] not in textures:
                continue
            stem = Path(textures[info[key]]).stem.lower()
            assert any(n.image and Path(bpy.path.basename(n.image.filepath)).stem.lower() == stem and n.image.packed_file for n in nodes), (data['name'], name, key, info[key], [n.image.filepath for n in nodes if n.image])


bpy.ops.wm.open_mainfile(filepath=str(DEST / 'UV_Island_Comparison.blend'))
assert sum(o.type == 'MESH' for o in bpy.context.scene.objects) == len(cases) + sum(map(len, manifest.values()))
assert all(i.packed_file for i in bpy.data.images if i.users and i.source == 'FILE')
prev_bottom = float('inf')
for name, data in zip(manifest, cases):
    original = bpy.data.objects[name + '__Original']
    check(data, original, list(range(len(data['counts']))), world=False)
    parts = manifest[name]
    assert Counter(itertools.chain.from_iterable(parts.values())) == Counter(range(len(data['counts'])))
    lo, hi = bounds(original, 0)
    assert abs(lo + hi) < 1e-6, name
    prev_right = hi
    zlo, zhi = bounds(original, 2)
    assert zhi < prev_bottom, name
    prev_bottom = zlo
    for part_name, faces in parts.items():
        part = bpy.data.objects[part_name]
        assert set(data['face_shells'][f] for f in faces) == {part['maya_uv_shell_id']}
        check(data, part, faces, world=False)
        lo, hi = bounds(part, 0)
        assert lo > prev_right, part_name
        prev_right = hi
        part_zlo, part_zhi = bounds(part, 2)
        assert abs((part_zlo + part_zhi) - (zlo + zhi)) < 3e-6, part_name
        prev_bottom = min(prev_bottom, part_zlo)
    check_materials(data)
print('BLEND: source geometry, layout, packed textures, split normals, and all UV corners OK', flush=True)

parts_total = faces_total = 0
for name, data in zip(manifest, cases):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.fbx(filepath=str(DEST / 'fbx' / (name + '__UV_Parts.fbx')), use_image_search=False)
    assert result == {'FINISHED'}, result
    objects = dict(bpy.context.scene.objects.items())
    assert set(objects) == set(manifest[name]), (name, set(objects) ^ set(manifest[name]))
    for part, ids in manifest[name].items():
        check(data, objects[part], ids, world=True)
    check_materials(data)
    faces = sum(len(o.data.polygons) for o in objects.values())
    assert faces == len(data['counts'])
    print(f'FBX: {name}: {len(objects)} meshes; {faces} faces; geometry, normals, UVs and materials OK', flush=True)
    parts_total += len(objects)
    faces_total += faces
print(f'VERIFIED: {len(cases)} cases, {parts_total} parts, {faces_total} faces.', flush=True)
