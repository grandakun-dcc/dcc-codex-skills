"""Run in a clean factory-startup Blender background process."""
from pathlib import Path
import runpy
import sys
import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use --background --factory-startup, without loading any scene")
sys.dont_write_bytecode = True
checker = Path(__file__).resolve().parents[1] / "skills/dcc-3d/validation/dcc-model-review/scripts/mesh_check.py"
qa = runpy.run_path(str(checker))
cube = bpy.data.objects["Cube"]
collection = cube.users_collection[0].name
original = cube.data
copy = original.copy()
try:
    cube.data = copy
    copy.vertices.add(1)
    copy.vertices[-1].co = (2, 3, 4)
    copy.update()
    bpy.context.view_layer.update()
    for closed in (False, True):
        result = qa["inspect_scene"](collection, closed=closed, self_overlap=True)
        item = result["meshes"][0]
        assert not result["passed"] and result["issues"] == ["mesh_issues"], result
        assert item["issues"] == ["isolated_vertices"] and item["isolated_vertices"] == 1
        assert item["loose_edges"] == 0 and item["boundary_edges"] == 0
finally:
    cube.data = original
    bpy.data.meshes.remove(copy)
bpy.context.view_layer.update()
result = qa["inspect_scene"](collection, closed=True, require_uv=True)
assert result["passed"] and result["meshes"][0]["isolated_vertices"] == 0

# Loose edges have endpoints. They are a separate warning from isolated points.
mesh = bpy.data.meshes.new("Disconnected")
try:
    mesh.from_pydata([(0,0,0), (1,0,0), (1,1,0), (2,1,0), (2,0,0), (3,0,0)],
                     [(3,4)], [(0,1,2)])
    item = qa["measure"](cube, mesh, False, False)
    assert item["loose_edges"] == 1 and item["isolated_vertices"] == 1
    assert set(item["issues"]) == {"loose_edges", "isolated_vertices"}
finally:
    bpy.data.meshes.remove(mesh)
print("Mesh checks passed: disconnected vertex, closed and open modes, loose edge, valid control.")
