"""Read evaluated Blender meshes. Run in a clean background process, never save the scene."""
import argparse
from array import array
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def overlap_candidates(vertices, triangles):
    # BVH returns triangle indices. Ignore identity, reverse pairs and shared vertices.
    from mathutils.bvhtree import BVHTree
    indices = triangles.tolist()
    tree = BVHTree.FromPolygons(vertices.tolist(), indices, all_triangles=True)
    count, samples = 0, []
    for a, b in tree.overlap(tree):
        if a < b and set(indices[a]).isdisjoint(indices[b]):
            count += 1
            if len(samples) < 8:
                samples.append([a, b])
    return count, samples


def isolated_vertex_count(mesh):
    # Loose edges still have endpoints. Mark every endpoint before counting untouched vertices.
    if not mesh.edges:
        return len(mesh.vertices)
    connected = np.zeros(len(mesh.vertices), dtype=bool)
    ends = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", ends)
    connected[ends] = True
    return len(mesh.vertices) - int(np.count_nonzero(connected))


def measure(obj, mesh, closed, require_uv, self_overlap=False):
    result = dict(object=obj.name, vertices=len(mesh.vertices), faces=len(mesh.polygons))
    issues = []
    xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    mat = np.asarray(obj.matrix_world, dtype=float)
    xyz = xyz.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]
    if not len(mesh.polygons):
        issues.append("no_faces")
    if not np.isfinite(xyz).all():
        issues.append("nonfinite_vertices")
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    result["triangles"] = n
    if not n:
        issues.append("no_triangles")
    if n and "nonfinite_vertices" not in issues:
        indices = np.empty(n * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", indices)
        bad = 0
        for chunk in np.array_split(indices.reshape(n, 3), 1 + n // 65536):
            a, b, c = xyz[chunk].transpose(1, 0, 2)
            bad += int((~np.any(np.cross(b - a, c - a), axis=1)).sum())
        result["zero_area_triangles"] = bad
        if bad:
            issues.append("zero_area_triangles")
        elif self_overlap:
            count, examples = overlap_candidates(xyz, indices.reshape(n, 3))
            result["self_overlap_candidates"] = count
            result["example_triangle_pairs"] = examples
            if count:
                issues.append("self_overlap_candidates")

    uses = array("I", [0]) * len(mesh.edges)
    winding = array("i", [0]) * len(mesh.edges)
    seen = set()
    repeated = duplicates = 0
    for face in mesh.polygons:
        verts = tuple(face.vertices)
        key = tuple(sorted(verts))
        repeated += len(set(verts)) < len(verts)
        duplicates += key in seen
        seen.add(key)
        for i, loop in enumerate(face.loop_indices):
            edge = mesh.loops[loop].edge_index
            uses[edge] += 1
            winding[edge] += 1 if verts[i] < verts[(i + 1) % len(verts)] else -1
    del seen
    result.update(repeated_vertices=repeated, duplicate_face_sets=duplicates,
                  isolated_vertices=isolated_vertex_count(mesh),
                  loose_edges=uses.count(0), boundary_edges=uses.count(1),
                  edges_over_two=sum(c > 2 for c in uses),
                  winding_conflicts=sum(c == 2 and w != 0 for c, w in zip(uses, winding)))
    for field in ("repeated_vertices", "duplicate_face_sets", "isolated_vertices", "loose_edges",
                  "edges_over_two", "winding_conflicts"):
        if result[field]:
            issues.append(field)
    if closed and result["boundary_edges"]:
        issues.append("boundary_edges")

    uv = mesh.uv_layers.active
    result["active_uv"] = uv.name if uv else None
    if require_uv:
        if not uv:
            issues.append("missing_uv")
        else:
            coords = np.empty(len(mesh.loops) * 2, dtype=np.float32)
            uv.data.foreach_get("uv", coords)
            if not np.isfinite(coords).all():
                issues.append("nonfinite_uv")
            else:
                indices = np.empty(n * 3, dtype=np.int32)
                mesh.loop_triangles.foreach_get("loops", indices)
                a, b, c = coords.reshape(-1, 2).astype(float)[indices.reshape(n, 3)].transpose(1, 0, 2)
                u, v = (b - a).T
                s, t = (c - a).T
                result["zero_uv_triangles"] = int((u * t == v * s).sum())
                if result["zero_uv_triangles"]:
                    issues.append("zero_uv_triangles")
    result["issues"] = issues
    return result


def inspect_scene(collection=None, closed=False, require_uv=False, budget=None, self_overlap=False):
    scene = bpy.context.scene
    group = scene.collection
    if collection:
        group = bpy.data.collections.get(collection)
        if not group or group not in scene.collection.children_recursive:
            raise ValueError("Collection absent from current scene: " + collection)
    if budget is not None and (not isinstance(budget, dict) or budget.get("mode") not in ("max", "exact")
            or type(budget.get("value")) is not int or budget["value"] <= 0):
        raise ValueError("Expected a positive max or exact game triangle budget")
    graph = bpy.context.evaluated_depsgraph_get()
    items, skipped, unsupported, problems = [], [], [], []
    for obj in sorted(group.all_objects, key=lambda o: o.name):
        if obj.name not in bpy.context.view_layer.objects or not obj.visible_get():
            skipped.append(obj.name)
            continue
        if obj.is_instancer or obj.type in {"CURVE", "SURFACE", "FONT", "META", "VOLUME", "CURVES", "POINTCLOUD"}:
            unsupported.append(obj.name)
        if obj.type != "MESH":
            continue
        item = obj.evaluated_get(graph)
        mesh = item.to_mesh()
        try:
            items.append(measure(item, mesh, closed, require_uv, self_overlap))
        finally:
            item.to_mesh_clear()
    if not items:
        problems.append("no_visible_mesh")
    if unsupported:
        problems.append("unmeasured_visible_geometry")
    if any(row["issues"] for row in items):
        problems.append("mesh_issues")
    total = sum(row["triangles"] for row in items)
    if budget and (total > budget["value"] or budget["mode"] == "exact" and total != budget["value"]):
        problems.append("triangle_budget")
    return dict(source=Path(bpy.data.filepath).name, scene=scene.name, frame=scene.frame_current,
                view_layer=bpy.context.view_layer.name, collection=collection, closed=closed,
                require_uv=require_uv, self_overlap=self_overlap, triangle_budget=budget, triangles=total, meshes=items,
                hidden=skipped, unsupported=unsupported, issues=problems, passed=not problems)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection")
    parser.add_argument("--closed", action="store_true")
    parser.add_argument("--require-uv", action="store_true")
    parser.add_argument("--self-overlap", action="store_true",
                        help="Flag BVH overlaps of nonadjacent triangles within each mesh")
    parser.add_argument("--low-quality-spec", type=Path, help="Only for game low-poly output")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if not bpy.app.background or not bpy.data.filepath:
        raise ValueError("Open the intended saved file in a separate Blender background process")
    budget = None
    if args.low_quality_spec:
        budget = json.loads(args.low_quality_spec.read_text(encoding="utf-8-sig"))["triangle_budget"]
        if budget is None:
            raise ValueError("Game triangle budget is unknown")
    report = inspect_scene(args.collection, args.closed, args.require_uv, budget, args.self_overlap)
    with args.report.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print("Meshes:", len(report["meshes"]), "Triangles:", report["triangles"], "Report:", args.report)
    if not report["passed"]:
        raise RuntimeError("Failed mesh checks: " + ", ".join(report["issues"]))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
