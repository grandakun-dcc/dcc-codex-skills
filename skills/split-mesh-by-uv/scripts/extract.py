import json
import re
import shutil
from pathlib import Path

import maya.standalone

maya.standalone.initialize(name='python')
from maya import cmds
from maya.api import OpenMaya as om


ROOT = Path.cwd()
CONFIG = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))


def source(plug, kind):
    return next(iter(cmds.listConnections(plug, s=True, d=False, type=kind) or []), None)


def texture(plug):
    node = source(plug, 'file')
    return cmds.getAttr(node + '.fileTextureName') if node else None


def material(group):
    nodes = cmds.listConnections(group + '.surfaceShader', s=True, d=False) or [] if group else []
    if not nodes:
        return group or 'Unassigned', {'color': [.5, .5, .5], 'base': None, 'normal': None,
                                       'normal_strength': None, 'alpha': None, 'specular': None}
    name = nodes[0]
    kind = cmds.nodeType(name)
    if kind not in {'lambert', 'phong', 'phongE', 'blinn', 'standardSurface'}:
        print(f'WARNING: {name}: {kind} shader approximated with common material inputs.', flush=True)
    color = name + ('.baseColor' if cmds.objExists(name + '.baseColor') else '.color')
    normal = source(name + '.normalCamera', 'bump2d') if cmds.objExists(name + '.normalCamera') else None
    if normal and cmds.getAttr(normal + '.bumpInterp') != 1:
        print(f'WARNING: {name}: non-tangent bump/normal input cannot be reliably transferred to FBX.', flush=True)
        normal = None
    if cmds.objExists(color) and not texture(color) and cmds.connectionInfo(color, isDestination=True):
        print(f'WARNING: {name}: base color has no directly connected file texture.', flush=True)
    return name, {
        'color': list(cmds.getAttr(color)[0]) if cmds.objExists(color) else [.5, .5, .5],
        'base': texture(color) if cmds.objExists(color) else None,
        'normal': texture(normal + '.bumpValue') if normal else None,
        'normal_strength': cmds.getAttr(normal + '.bumpDepth') if normal else None,
        'alpha': texture(name + '.transparency') if cmds.objExists(name + '.transparency') else None,
        'specular': texture(name + '.specularColor') if cmds.objExists(name + '.specularColor') else None,
    }


def xyz(p):
    return [p.x, p.y, p.z]


def extract(shape, up_axis):
    selection = om.MSelectionList()
    selection.add(shape)
    path = selection.getDagPath(0)
    mesh = om.MFnMesh(path)
    counts, corners = mesh.getVertices()
    if not counts:
        raise ValueError(f'{shape}: mesh has no polygon faces.')
    normal_counts, normal_ids = mesh.getNormalIds()
    assert list(counts) == list(normal_counts), shape
    uv_sets = {}
    available = mesh.getUVSetNames()
    if not available:
        raise ValueError(f'{shape}: mesh has no UV sets.')
    render_uv = mesh.currentUVSetName(path.instanceNumber())
    active = CONFIG['uv_set'] or render_uv
    if active not in available:
        raise ValueError(f'{shape}: UV set {active!r} not found; available: {available}.')
    for uv_set in available:
        uc, uid = mesh.getAssignedUVs(uv_set)
        if list(uc) != list(counts):
            if uv_set == active:
                raise ValueError(f'{shape}: some faces have missing UVs in split set {uv_set!r}.')
            uv_ids = iter(uid)
            ids = []
            for expected, actual in zip(counts, uc):
                assert actual in (0, expected), (shape, uv_set, expected, actual)
                ids.extend(next(uv_ids) for _ in range(actual))
                ids.extend([-1] * (expected - actual))
            assert next(uv_ids, None) is None
        else:
            ids = list(uid)
        u, v = mesh.getUVs(uv_set)
        uv_sets[uv_set] = {'coords': list(zip(u, v)), 'ids': ids}
    _, shell_ids = mesh.getUvShellsIds(active)
    face_shells = []
    start = 0
    for count in counts:
        island = {shell_ids[uid] for uid in uv_sets[active]['ids'][start:start+count]}
        assert len(island) == 1, (shape, len(face_shells), island)
        face_shells.append(island.pop())
        start += count
    groups, assignments = mesh.getConnectedShaders(path.instanceNumber())
    material_rows = [material(om.MFnDependencyNode(group).name()) for group in groups]
    fallback = len(material_rows)
    if not material_rows or any(i < 0 for i in assignments):
        material_rows.append(material(None))
    mats = dict(material_rows)
    mat_index = {key: i for i, key in enumerate(mats)}
    assignments = [mat_index[material_rows[i if i >= 0 else fallback][0]] for i in assignments] if groups else [0] * len(counts)
    if mesh.getColorSetNames():
        print(f'WARNING: {shape}: vertex color sets are not transferred.', flush=True)
    print(shape, mesh.numVertices, mesh.numPolygons, active, len(set(face_shells)), {k: v['ids'].count(-1) for k, v in uv_sets.items()}, flush=True)
    return {
        'name': cmds.listRelatives(shape, parent=True, fullPath=True)[0].rsplit('|', 1)[-1],
        'shape': shape,
        'verts': [xyz(p) for p in mesh.getPoints(om.MSpace.kWorld)],
        'counts': list(counts), 'corners': list(corners),
        'sharp_edges': [list(mesh.getEdgeVertices(i)) for i in range(mesh.numEdges) if not mesh.isEdgeSmooth(i)],
        'normals': [xyz(p) for p in mesh.getNormals(om.MSpace.kWorld)], 'normal_ids': list(normal_ids),
        'uvs': uv_sets, 'active_uv': active, 'render_uv': render_uv, 'face_shells': face_shells, 'up_axis': up_axis,
        'materials': mats, 'face_materials': list(assignments),
    }


try:
    scene = Path(CONFIG['scene'])
    project = CONFIG['maya_project'] or str(scene.parent)
    cmds.workspace(project, openWorkspace=True)
    try:
        cmds.file(scene.as_posix(), open=True, force=True, executeScriptNodes=False, ignoreVersion=True)
    except RuntimeError:
        if scene.as_posix().isascii():
            raise
        staged = ROOT / ('source' + scene.suffix)
        shutil.copyfile(scene, staged)
        print('WARNING: retrying Maya scene from an ASCII filename; check relative references.', flush=True)
        cmds.file(staged.as_posix(), open=True, force=True, executeScriptNodes=False, ignoreVersion=True)
    shapes = list(dict.fromkeys(cmds.ls(dag=True, allPaths=True, type='mesh', long=True, noIntermediate=True) or []))
    if scene.suffix.lower() == '.ma':
        order = {}
        with scene.open('rb') as reader:
            for line in reader:
                match = re.match(rb'^createNode mesh -n "([^"\\]+)"', line)
                if match:
                    name = match[1].decode('ascii', errors='replace')
                    order.setdefault(name, len(order))
        shapes.sort(key=lambda shape: order.get(shape.rsplit('|', 1)[-1], len(order)))
    selectors = set(CONFIG['meshes'])
    if selectors:
        chosen, matched = [], set()
        for shape in shapes:
            names = {shape, shape.rsplit('|', 2)[-2]}
            if names & selectors:
                chosen.append(shape)
                matched.update(names & selectors)
        if selectors != matched:
            raise ValueError(f'Mesh selectors not found: {sorted(selectors - matched)}')
        shapes = chosen
    if not shapes:
        raise ValueError('No non-intermediate mesh shapes found.')
    cases = [extract(shape, cmds.upAxis(q=True, axis=True)) for shape in shapes]
    (ROOT / 'cases.json').write_text(json.dumps(cases, separators=(',', ':')), encoding='utf-8')
finally:
    maya.standalone.uninitialize()
