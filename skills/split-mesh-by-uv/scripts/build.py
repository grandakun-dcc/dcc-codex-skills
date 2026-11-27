import json
import math
import re
import unicodedata
from collections import defaultdict
from itertools import accumulate
from pathlib import Path

import bpy
from mathutils import Euler, Vector


ROOT = Path(__file__).parent
DEST = ROOT / 'delivery'
FBX = DEST / 'fbx'
SOURCE = json.loads((ROOT / 'cases.json').read_text(encoding='utf-8'))
TEXTURES = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))['textures']
FBX.mkdir(parents=True, exist_ok=True)


def point(p, up):
    return tuple(x * .01 for x in normal(p, up))


def normal(p, up):
    x, y, z = p
    return (x, -z, y) if up == 'y' else (x, y, z)


IMAGES = {}


def file_image(source, color_space):
    path = ROOT / TEXTURES[source]
    key = (path, color_space)
    if key in IMAGES:
        return IMAGES[key]
    image = bpy.data.images.load(str(path), check_existing=False)
    image.colorspace_settings.name = color_space
    image.pack()
    image.filepath = '//textures/' + path.name
    IMAGES[key] = image
    return image


MATERIALS = {}


def set_custom_normals(mesh, normals, name, collapsed_loops):
    def mismatches():
        failed = []
        for index, (loop, expected) in enumerate(zip(mesh.corner_normals, normals)):
            reference = Vector(expected)
            if reference.length < 1e-6:
                continue
            actual = Vector(loop.vector)
            if actual.length < 1e-6 or actual.normalized().dot(reference.normalized()) <= .998:
                failed.append(index)
        return failed

    mesh.normals_split_custom_set(normals)
    mesh.update()
    failed = mismatches()
    if not failed:
        return
    for edge in mesh.edges:
        edge.use_edge_sharp = True
    mesh.update()
    mesh.normals_split_custom_set(normals)
    mesh.update()
    failed = mismatches()
    assert set(failed) <= collapsed_loops, (name, failed)
    if failed:
        print(f'WARNING: {name}: {len(failed)} corner normals on collapsed edges use Blender fallback normals.', flush=True)
    print(f'WARNING: {name}: marked all split-part edges sharp to preserve Maya custom normals.', flush=True)


def read_material(name, info):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*info['color'], 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = .6
    info = {k: (v if v in TEXTURES else None) if k in {'base', 'normal', 'alpha', 'specular'} else v
            for k, v in info.items()}

    def image_node(key, colorspace, y):
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.label = key.capitalize()
        tex.location = (-600, y)
        tex.image = file_image(info[key], colorspace)
        return tex

    if info['normal']:
        tex = image_node('normal', 'Non-Color', -300)
        node = tree.nodes.new('ShaderNodeNormalMap')
        node.location = (-260, -260)
        node.inputs['Strength'].default_value = info['normal_strength']
        tree.links.new(tex.outputs['Color'], node.inputs['Color'])
        tree.links.new(node.outputs['Normal'], shader.inputs['Normal'])
    if info['specular']:
        tex = image_node('specular', 'Non-Color', -650)
        tree.links.new(tex.outputs['Color'], shader.inputs['Specular IOR Level'])
    if info['base']:
        tex = image_node('base', 'sRGB', 60)
        tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
        if info['alpha'] == info['base']:
            tree.links.new(tex.outputs['Alpha'], shader.inputs['Alpha'])
        tree.nodes.active = tex
    if info['alpha'] and info['alpha'] != info['base']:
        tex = image_node('alpha', 'sRGB', -1000)
        tree.links.new(tex.outputs['Alpha'], shader.inputs['Alpha'])
    mat['maya_material'] = name
    MATERIALS[name] = mat
    return mat


def collection(name, parent):
    item = bpy.data.collections.new(name)
    parent.children.link(item)
    return item


class Case:
    def __init__(self, data, key):
        self.data = data
        self.name = key
        title = re.search(r'_([^_]+?)[0-9]+_(?:UpBody|LowBody)_HD$', key)
        self.title = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', title[1] if title else key.replace('_', ' ')).upper()
        self.pos = [point(p, data['up_axis']) for p in data['verts']]
        self.normals = [normal(p, data['up_axis']) for p in data['normals']]
        self.offsets = [0, *accumulate(data['counts'])]
        self.sharp = {tuple(sorted(e)) for e in data['sharp_edges']}
        self.face_ids = list(range(len(data['counts'])))
        self.corners = data['corners']
        self.materials = [read_material(name, info) for name, info in data['materials'].items()]
        self.uvs = data['uvs']
        self.active_uv = data['active_uv']
        edge_uvs = defaultdict(set)
        active_ids = self.uvs[self.active_uv]['ids']
        self.shells = defaultdict(list)
        for f in self.face_ids:
            self.shells[data['face_shells'][f]].append(f)
            start, stop = self.offsets[f:f+2]
            for a in range(start, stop):
                b = start if a + 1 == stop else a + 1
                if self.corners[a] < self.corners[b]:
                    edge_uvs[self.corners[a], self.corners[b]].add((active_ids[a], active_ids[b]))
                else:
                    edge_uvs[self.corners[b], self.corners[a]].add((active_ids[b], active_ids[a]))
        self.seams = {edge for edge, pairs in edge_uvs.items() if len(pairs) > 1}

    def make_mesh(self, name, ids, parent, island=None):
        runs = [range(self.offsets[f], self.offsets[f+1]) for f in ids]
        vertices = list(range(len(self.pos))) if island is None else sorted({self.corners[i] for run in runs for i in run})
        remap = {old: new for new, old in enumerate(vertices)}
        verts = [self.pos[i] for i in vertices]
        faces = [tuple(remap[self.corners[i]] for i in run) for run in runs]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces, shade_flat=False)
        mesh.update()
        assert not mesh.validate(clean_customdata=False), name
        assert len(mesh.polygons) == len(ids), name
        for poly, face in zip(mesh.polygons, faces):
            assert tuple(poly.vertices) == face, (name, poly.index)
        for edge in mesh.edges:
            edge_id = tuple(sorted(vertices[i] for i in edge.vertices))
            edge.use_edge_sharp = edge_id in self.sharp
            edge.use_seam = edge_id in self.seams
        used_mats = sorted({self.data['face_materials'][f] for f in ids})
        for index in used_mats:
            mesh.materials.append(self.materials[index])
        material_indices = {old: new for new, old in enumerate(used_mats)}
        mesh.polygons.foreach_set('material_index', [material_indices[self.data['face_materials'][f]] for f in ids])
        loop_ids = [i for run in runs for i in run]
        collapsed_loops = set()
        cursor = 0
        for run in runs:
            positions = defaultdict(list)
            for local, source_loop in enumerate(run):
                positions[tuple(self.pos[self.corners[source_loop]])].append(cursor + local)
            for matches in positions.values():
                if len(matches) > 1:
                    collapsed_loops.update(matches)
            cursor += len(run)
        for uv_name, uv_set in self.uvs.items():
            uv = mesh.uv_layers.new(name=uv_name, do_init=False)
            uv_ids = uv_set['ids']
            coords = uv_set['coords']
            mapped = [uv_ids[i] >= 0 for i in loop_ids]
            uv.uv.foreach_set('vector', [x for i in loop_ids for x in (coords[uv_ids[i]] if uv_ids[i] >= 0 else (0, 0))])
            if not all(mapped):
                mask = mesh.attributes.new('maya_' + uv_name + '_assigned', 'BOOLEAN', 'CORNER')
                mask.data.foreach_set('value', mapped)
        mesh.uv_layers.active = mesh.uv_layers[self.active_uv]
        mesh.uv_layers[self.data['render_uv']].active_render = True
        normals = [self.normals[self.data['normal_ids'][i]] for i in loop_ids]
        set_custom_normals(mesh, normals, name, collapsed_loops)
        obj = bpy.data.objects.new(name, mesh)
        obj['maya_mesh'] = self.data['shape']
        if island is not None:
            obj['maya_uv_shell_id'] = island
            obj['uv_set'] = self.active_uv
        parent.objects.link(obj)
        return obj


def box(object):
    return ([min(v.co[i] for v in object.data.vertices) for i in range(3)],
            [max(v.co[i] for v in object.data.vertices) for i in range(3)])


def move(obj, bbox, x, z):
    lo, hi = bbox
    obj.location = (x - (lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, z - (lo[2] + hi[2]) / 2)


def label(text, x, z, size, color, parent):
    curve = bpy.data.curves.new(text, 'FONT')
    curve.body = text
    curve.align_x = 'CENTER'
    curve.size = min(size, 2.58 / max(1, len(text) * .64))
    curve.materials.append(color)
    obj = bpy.data.objects.new(text, curve)
    obj.location = (x, -.8, z)
    obj.rotation_euler = (math.pi / 2, 0, 0)
    obj.hide_select = True
    parent.objects.link(obj)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'UV Island Comparison'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'CENTIMETERS'
scene.render.engine = 'BLENDER_WORKBENCH'
scene.view_settings.view_transform = 'Standard'
scene['layout'] = 'One row per case. Original at left; UV islands ordered by descending face count.'
scene['export'] = 'FBX files contain only split meshes in their source assembly positions.'
scene['partial_uvs'] = 'Unassigned secondary UV corners use (0, 0). The maya_uvSet_assigned corner attribute marks valid values.'
annotations = collection('00  Overview and labels', scene.collection)
title_ink = bpy.data.materials.new('Heading | Porcelain')
title_ink.diffuse_color = (.88, .92, .97, 1)
sub_ink = bpy.data.materials.new('Subheading | Cool Gray')
sub_ink.diffuse_color = (.36, .5, .62, 1)
rows = []
manifest = {}

for index, data in enumerate(SOURCE, 1):
    ascii_name = unicodedata.normalize('NFKD', data['name']).encode('ascii', 'ignore').decode('ascii')
    base = re.sub('[^a-zA-Z0-9_-]+', '_', ascii_name).strip('_-')[:42] or f'Case_{index:02d}'
    key = base
    existing = {name.casefold() for name in manifest}
    suffix = 1
    while key.casefold() in existing:
        suffix += 1
        key = f'{base}_{suffix}'
    case = Case(data, key)
    row = collection(f'{index:02d}  {case.title}', scene.collection)
    original = case.make_mesh(case.name + '__Original', case.face_ids, row)
    parts = []
    island_ids = sorted(case.shells, key=lambda island: (-len(case.shells[island]), island))
    assert sorted(f for island in island_ids for f in case.shells[island]) == case.face_ids
    for part_no, island in enumerate(island_ids, 1):
        obj = case.make_mesh(f'{case.name}__UV_{part_no:03d}', case.shells[island], row, island)
        parts.append(obj)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    result = bpy.ops.export_scene.fbx(
        filepath=str(FBX / (case.name + '__UV_Parts.fbx')),
        use_selection=True, object_types={'MESH'}, use_mesh_modifiers=False,
        use_triangles=False, mesh_smooth_type='OFF', bake_anim=False,
        axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
        path_mode='COPY', embed_textures=True, use_custom_props=True,
    )
    assert result == {'FINISHED'}, result
    for obj in parts:
        obj.select_set(False)
    rows.append((case, original, box(original), [(obj, box(obj)) for obj in parts]))
    manifest[case.name] = {obj.name: case.shells[obj['maya_uv_shell_id']] for obj in parts}
    print(f'{case.name}: {len(parts)} parts, {len(case.face_ids)} faces', flush=True)

origin_width = max(bounds[1][0] - bounds[0][0] for _, _, bounds, _ in rows)
right_start = origin_width / 2 + .34
max_x, top = right_start, 0.0
for no, (case, original, bounds, parts) in enumerate(rows, 1):
    height = max(hi[2] - lo[2] for lo, hi in [bounds] + [b for _, b in parts])
    center = top - .28 - height / 2
    label(f'{no:02d}  {case.title}', 0, top - .085, .102, title_ink, annotations)
    label(f'ORIGINAL  /  {len(parts)} UV ISLANDS', 0, top - .192, .065, sub_ink, annotations)
    move(original, bounds, 0, center)
    cursor = right_start
    for obj, bounds in parts:
        width = bounds[1][0] - bounds[0][0]
        slot = max(width, .058)
        move(obj, bounds, cursor + slot / 2, center)
        cursor += slot + .065
    max_x = max(max_x, cursor)
    top = center - height / 2 - .29

label('UV ISLANDS  /  CASE COMPARISON', 0, .32, .15, title_ink, annotations)
label('ORIGINAL MESHES AT LEFT', 0, .14, .071, sub_ink, annotations)
left, right, bottom, upper = -max(origin_width / 2 + .26, 1.45), max_x + .24, top + .06, .65
mid_x, mid_z = (left + right) / 2, (bottom + upper) / 2
width, height = right - left, upper - bottom
camera_data = bpy.data.cameras.new('Overview')
camera_data.type = 'ORTHO'
camera_data.ortho_scale = max(width, height)
camera = bpy.data.objects.new('Overview Camera', camera_data)
camera.location = (mid_x, -25, mid_z)
camera.rotation_euler = (math.pi / 2, 0, 0)
camera.hide_select = True
annotations.objects.link(camera)
scene.camera = camera


def configure_shading(shading):
    shading.type = 'SOLID'
    shading.light = 'STUDIO'
    shading.color_type = 'TEXTURE'
    shading.background_type = 'WORLD'
    shading.show_shadows = False
    shading.show_cavity = True
    shading.cavity_type = 'WORLD'
    shading.cavity_ridge_factor = 1.1
    shading.cavity_valley_factor = .7


if not scene.world:
    scene.world = bpy.data.worlds.new('Ink Background')
scene.world.color = (.025, .033, .046)
configure_shading(scene.display.shading)
scene.render.resolution_x = round(4200 * width / max(width, height))
scene.render.resolution_y = round(4200 * height / max(width, height))
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = '//UV_Island_Overview.png'
bpy.context.view_layer.objects.active = None
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            configure_shading(space.shading)
            space.overlay.show_floor = False
            space.overlay.show_axis_x = False
            space.overlay.show_axis_y = False
            space.overlay.show_cursor = False
            space.overlay.show_extras = False
            space.region_3d.view_rotation = Euler((math.pi / 2, 0, 0)).to_quaternion()
            space.region_3d.view_distance = max(width, height) * 1.13
            space.region_3d.view_location = Vector((mid_x, 0, mid_z))
            space.region_3d.view_perspective = 'ORTHO'

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(DEST / 'UV_Island_Comparison.blend'), compress=True)
(ROOT / 'manifest.json').write_text(json.dumps(manifest, separators=(',', ':')), encoding='utf-8')
scene.render.filepath = str(DEST / 'UV_Island_Overview.png')
bpy.ops.render.render(write_still=True)
