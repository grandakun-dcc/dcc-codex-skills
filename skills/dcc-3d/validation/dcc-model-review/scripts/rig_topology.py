"""Read-only static topology probes. Native 0-based IDs in, evidence out."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


def point(v):
    if len(v) != 3 or any(type(x) not in (float, int) or not math.isfinite(x) for x in v):
        raise ValueError("expected three finite coordinates")
    return tuple(v)


def unit(v):
    length = math.hypot(*v)
    if not length:
        raise ValueError("zero axis or zero-length edge")
    return tuple(x / length for x in v)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def diff(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def edge(i, j):
    return (i, j) if i < j else (j, i)


def pairs(row):
    return zip(row, row[1:] + row[:1])


def faces_of(mesh):
    if not isinstance(mesh, dict):
        raise ValueError("mesh must be an object")
    if "faces" in mesh:
        return mesh["faces"]
    counts, indices = mesh["topology"]
    if any(type(c) is not int or c < 3 for c in counts) or sum(counts) != len(indices):
        raise ValueError("inconsistent polygon counts and indices")
    faces, offset = [], 0
    for c in counts:
        faces.append(indices[offset:offset+c])
        offset += c
    return faces


def turns(seq, angles):
    return sum(math.remainder(angles[j] - angles[i], math.tau) for i, j in pairs(seq))


def closed_path(adj, angles, axial, lo, hi):
    # Trace graph cycles using only real internal edges. A small eyelet has zero winding.
    parent, phase = {}, {}
    for root in adj:
        if root in phase or not lo <= axial[root] <= hi:
            continue
        phase[root] = 0.0
        queue = [root]
        for i in queue:
            for j in adj[i]:
                if not lo <= axial[j] <= hi:
                    continue
                delta = math.remainder(angles[j] - angles[i], math.tau)
                if j not in phase:
                    phase[j] = phase[i] + delta
                    parent[j] = i
                    queue.append(j)
                elif abs(phase[i] + delta - phase[j]) > math.pi:
                    a, b = [i], [j]
                    for path in (a, b):
                        while path[-1] in parent:
                            path.append(parent[path[-1]])
                    while a and b and a[-1] == b[-1]:
                        common = a.pop()
                        b.pop()
                    cycle = a + [common] + b[::-1]
                    if math.isclose(abs(turns(cycle, angles)), math.tau, abs_tol=1e-6):
                        return cycle
    return None


def quad_loops(adj, links, polys, angles):
    # Opposite-edge tracing at regular quad vertices, independent of axial overlap.
    side = defaultdict(set)
    mixed = set()
    for face in polys:
        if len(face) != 4:
            mixed.update(face)
            continue
        for k, i in enumerate(face):
            j, h = face[k-1], face[(k+1) % 4]
            side[i, j].add(h)
            side[i, h].add(j)
    visited, loops = set(), []
    for i in adj:
        for j in adj[i]:
            start, path = (i, j), []
            a, b = start
            while (a, b) not in visited:
                visited.add((a, b))
                path.append(a)
                if b in mixed or len(links[b]) != 4:
                    break
                nxt = links[b] - side[b, a] - {a}
                if len(nxt) != 1:
                    break
                c = next(iter(nxt))
                if c not in adj[b]:
                    break
                a, b = b, c
                if (a, b) == start:
                    if (len(set(path)) == len(path) and
                            math.isclose(abs(turns(path, angles)), math.tau, abs_tol=1e-6)):
                        loops.append(path)
                        visited.update((y, x) for x, y in pairs(path))
                    break
    return loops


def paths(edges, xyz, axis, axial, band, links, polys):
    direction = (1, 0, 0) if abs(axis[0]) < .9 else (0, 1, 0)
    u = unit(cross(axis, direction))
    v = cross(axis, u)
    angles = {i: math.atan2(dot(xyz[i], v), dot(xyz[i], u)) for i in band}
    adj = defaultdict(list)
    for i, j in sorted(edges):
        if i not in band or j not in band:
            continue
        # A segment crossing the measurement axis has no stable projected winding.
        if abs(math.remainder(angles[i] - angles[j], math.tau)) >= math.pi - 1e-8:
            continue
        if any(math.hypot(dot(xyz[p], u), dot(xyz[p], v)) < 1e-10 for p in (i, j)):
            continue
        adj[i].append(j)
        adj[j].append(i)
    bounds = sorted({axial[i] for i in adj})
    result = []
    start = 0
    while start < len(bounds):
        # Earliest complete cross-section, then tighten the lower bound.
        def find(a, b):
            return closed_path(adj, angles, axial, bounds[a], bounds[b])
        low, high = start, len(bounds)-1
        if find(low, high) is None:
            break
        while low < high:
            mid = (low + high) // 2
            if find(start, mid) is None:
                low = mid + 1
            else:
                high = mid
        stop = high
        low = start
        while low < high:
            mid = (low + high + 1) // 2
            if find(mid, stop) is not None:
                low = mid
            else:
                high = mid - 1
        ids = find(low, stop)
        result.append({"vertices": ids, "offset": sum(axial[i] for i in ids)/len(ids),
                       "axial_span": bounds[stop] - bounds[low]})
        start = stop + 1
    regular = quad_loops(adj, links, polys, angles)
    return result, regular


def graph(points, faces, face_ids=None):
    links, uses = defaultdict(set), defaultdict(list)
    indices = range(len(faces)) if face_ids is None else face_ids
    if not indices or (face_ids is not None and len(set(indices)) != len(indices)):
        raise ValueError("empty or repeated faces")
    for f in indices:
        if type(f) is not int or not 0 <= f < len(faces):
            raise ValueError("unknown face ID")
        row = faces[f]
        if len(row) < 3 or len(set(row)) != len(row):
            raise ValueError(f"degenerate face {f}")
        for i, j in pairs(row):
            if type(i) is not int or not 0 <= i < len(points):
                raise ValueError(f"invalid vertex in face {f}")
            links[i].add(j)
            links[j].add(i)
            uses[edge(i, j)].append((i, j))
    inside = [e for e, seq in uses.items() if len(seq) == 2 and seq[0] == seq[1][::-1]]
    ambiguous = [e for e, seq in uses.items() if len(seq) > 1 and
                 (len(seq) != 2 or seq[0] != seq[1][::-1])]
    return links, uses, inside, ambiguous


def component(links, seed):
    if type(seed) is not int or seed not in links:
        raise ValueError("seed_vertex must belong to the selected faces")
    selected, todo = {seed}, [seed]
    for i in todo:
        for j in links[i] - selected:
            selected.add(j)
            todo.append(j)
    return selected


def parts(points, links):
    result, seen = [], set()
    for i in sorted(links):
        if i in seen:
            continue
        ids = component(links, i)
        seen.update(ids)
        result.append(dict(seed_vertex=i, vertices=len(ids),
                           bounds=[[fn(points[t][d] for t in ids) for d in range(3)]
                                   for fn in (min, max)]))
    return result


def distribution(values):
    s = sorted(values)
    if not s:
        return None
    def at(r):
        k = r * (len(s) - 1)
        i = int(k)
        return s[i] + (k - i) * (s[min(i + 1, len(s)-1)] - s[i])
    return dict(p10=at(.1), median=median(s), p90=at(.9), p95=at(.95), maximum=s[-1])


def face_spacing(points, faces, indices, interior, region):
    """Check triangles together with quads. Use real area, including on a mixed edge."""
    limit = region.get("area_ratio_limit")
    if limit is not None and (type(limit) not in (int, float) or not math.isfinite(limit) or limit <= 1):
        raise ValueError("area_ratio_limit must exceed 1")
    areas, shortest, minimum, shared = {}, {}, {}, defaultdict(list)
    tris, other = [], []
    for i in indices:
        q = faces[i]
        n = len(q)
        if n not in (3, 4):
            other.append(i)
            continue
        edges = [diff(points[b], points[a]) for a, b in pairs(q)]
        d = [math.hypot(*v) for v in edges]
        if not min(d):
            raise ValueError(f"zero edge in face {i}")
        shortest[i] = min(d)
        if n == 3:
            tris.append(i)
            areas[i] = math.hypot(*cross(edges[0], edges[1])) * .5
        else:
            areas[i] = sum(math.hypot(*cross(edges[h-1], edges[h])) for h in range(n)) * .25
        if not areas[i]:
            raise ValueError(f"zero area in face {i}")
        minimum[i] = min(math.degrees(math.acos(max(-1., min(1.,
            -dot(edges[j-1],edges[j])/(d[j-1]*d[j]))))) for j in range(n))
        for u, v in pairs(q):
            shared[edge(u, v)].append(i)
    jumps, small_tris, small = [], set(), set()
    for e in interior:
        ids = shared.get(e, ())
        if len(ids) != 2:
            continue
        x, y = sorted(ids, key=areas.get)
        ratio = areas[y]/areas[x]
        jumps.append((ratio, x, y))
        if limit is not None and ratio > limit:
            small.add(x)
            if len(faces[x]) == 3:
                small_tris.add(x)
    jumps.sort(reverse=True)
    return dict(triangles=len(tris), other_polygons=other,
                area=distribution(areas.values()), shortest_edge=distribution(shortest.values()),
                triangle_area=distribution(areas[i] for i in tris),
                smallest_areas=sorted((v,k) for k,v in areas.items())[:8],
                tightest_corners=sorted((v,k) for k,v in minimum.items())[:8],
                area_ratio=distribution(v for v,_,_ in jumps), largest_area_steps=jumps[:8],
                area_ratio_limit=limit, small_faces=sorted(small) if limit is not None else None,
                small_triangles=sorted(small_tris) if limit is not None else None)


def line_measure(points, ids, closed=False):
    """Measure native segments in walking order. Angles are zero on a straight path."""
    seq = list(ids)
    if closed:
        seq.append(seq[0])
    vectors = [diff(points[b], points[a]) for a, b in zip(seq, seq[1:])]
    lengths = [math.hypot(*v) for v in vectors]
    if not lengths or min(lengths) <= 0:
        raise ValueError("zero or missing step in line")
    dirs = [unit(v) for v in vectors]
    if closed:
        dirs.append(dirs[0])
    angles = [math.degrees(math.atan2(math.hypot(*cross(a, b)), dot(a, b)))
              for a, b in zip(dirs, dirs[1:])]
    return dict(vertices=seq, lengths=lengths, min_length=min(lengths), max_length=max(lengths),
                max_min_ratio=max(lengths)/min(lengths), turn_degrees=angles)


def scan_lines(points, faces, indices, full_graph):
    """Rank adjacent steps on real open boundaries and opposite edges of regular quads."""
    links, uses, _, ambiguous = full_graph
    boundary, around, corners = defaultdict(set), defaultdict(int), defaultdict(set)
    mixed = set()
    for i in indices:
        face = faces[i]
        if len(face) != 4:
            mixed.update(face)
        for j, v in enumerate(face):
            prev, nxt = face[j-1], face[(j+1) % len(face)]
            around[v] += 1
            corners[v].add(edge(prev, nxt))
            if len(uses[edge(v, nxt)]) == 1:
                boundary[v].add(nxt)
                boundary[nxt].add(v)
    invalid = {v for e in ambiguous for v in e}
    result = {}
    for kind in ("boundary", "interior"):
        lengths, angles = [], []
        for v, count in around.items():
            if v in invalid:
                continue
            if kind == "boundary":
                if len(boundary.get(v, ())) != 2 or count != len(links[v]) - 1:
                    continue
                opposite = [sorted(boundary[v])]
            else:
                if v in boundary or v in mixed or count != 4 or len(links[v]) != 4:
                    continue
                opposite = [(a, b) for a in links[v] for b in links[v]
                            if a < b and (a, b) not in corners[v]]
                if len(opposite) != 2:
                    continue
            for a, b in opposite:
                m = line_measure(points, [a, v, b])
                lengths.append((m["max_min_ratio"], a, v, b))
                angles.append((m["turn_degrees"][0], a, v, b))
        result[kind] = dict(samples=len(lengths), largest_steps=sorted(lengths, reverse=True)[:8],
                            largest_turns=sorted(angles, reverse=True)[:8])
    return result


def grid_stats(points, faces, region, full_graph=None):
    """Compare sampling density locally. The optional axis only applies to straight parts."""
    if not isinstance(region, dict):
        raise ValueError("expected a grid object")
    ids = region.get("face_ids")
    links, _, interior, ambiguous = graph(points, faces, ids)
    selected = component(links, region["seed_vertex"])
    faces_here = [i for i in (range(len(faces)) if ids is None else ids)
                  if faces[i][0] in selected]
    if ids is not None and len(faces_here) != len(ids):
        raise ValueError("split disjoint face_ids into separate grids")
    limit = region.get("aspect_limit")
    if limit is not None and (type(limit) not in (int, float) or not math.isfinite(limit) or limit < 1):
        raise ValueError("aspect_limit must be at least 1")
    sizes, lengths, sharp, sides = {}, {}, [], defaultdict(list)
    for i in faces_here:
        q = faces[i]
        if len(q) != 4:
            continue
        e = [diff(points[b], points[a]) for a, b in pairs(q)]
        d = [math.hypot(*v) for v in e]
        if not min(d):
            raise ValueError(f"zero edge in quad {i}")
        x, y = (d[0]+d[2])*.5, (d[1]+d[3])*.5
        lengths[i] = max(x, y) / min(x, y)
        if limit is not None and lengths[i] > limit:
            sharp.append(i)
        # Square root of the mean surface area from both diagonals. Units match vertices.
        area = sum(math.hypot(*cross(e[h-1], e[h])) for h in range(4)) * .25
        if not area:
            raise ValueError(f"zero area in quad {i}")
        sizes[i] = math.sqrt(area)
        for a, b in pairs(q):
            sides[edge(a, b)].append(i)
    changes = []
    for ed in interior:
        ids2 = sides[ed]
        if len(ids2) == 2:
            x, y = (sizes[f] for f in ids2)
            changes.append((max(x, y)/min(x, y), list(ed)))
    changes.sort(reverse=True)
    result = dict(name=region["name"], faces=len(faces_here), quads=len(sizes),
                  size=distribution(sizes.values()), aspect=distribution(lengths.values()),
                  adjacent_ratio=distribution(x for x, _ in changes),
                  largest_changes=changes[:8], over_limit=sharp if limit is not None else None,
                  ambiguous_edges=[e for e in ambiguous if e[0] in selected])
    result["spacing"] = face_spacing(points, faces, faces_here, interior, region)
    if region.get("scan_lines", True):
        result["lines"] = scan_lines(points, faces, faces_here, full_graph or graph(points, faces))
    if "axis" in region:
        axis = unit(point(region["axis"]))
        across = unit(point(region["across"])) if "across" in region else None
        if across and abs(dot(axis, across)) > 1e-6:
            raise ValueError("across must be perpendicular to axis")
        deviation = []
        for i, j in interior:
            if i not in selected:
                continue
            d = unit(diff(points[j], points[i]))
            a = abs(dot(axis, d))
            b = abs(dot(across, d)) if across else math.hypot(*cross(axis, d))
            if max(a, b) > 1e-7:
                deviation.append((math.degrees(math.atan2(min(a,b),max(a,b))), [i,j]))
        result.update(axis_edges=len(deviation), axis_degrees=distribution(x for x, _ in deviation),
                      most_oblique=sorted(deviation, reverse=True)[:8])
    return result


def trace_guide(points, faces, mesh_graph, data):
    """Verify ordered guide chains using original edge IDs, without silently jumping a pole."""
    if not isinstance(data, dict):
        raise ValueError("expected guide with ordered vertices")
    ids = data["vertices"]
    if len(ids) < 2 or any(type(i) is not int or not 0 <= i < len(points) for i in ids):
        raise ValueError("invalid guide vertex sequence")
    closed = data.get("closed", False)
    kind = data.get("edge_kind", "any")
    expected = data.get("expected_edges")
    if type(closed) is not bool or (closed and len(ids) < 3) or len(set(ids)) != len(ids):
        raise ValueError("use unique ordered vertices and a boolean closed flag")
    if kind not in ("any", "boundary", "interior"):
        raise ValueError("invalid edge_kind")
    if expected is not None and (type(expected) is not int or expected < 1):
        raise ValueError("expected_edges must be a positive integer")
    links, uses, _, ambiguous = mesh_graph
    path = [edge(i, j) for i, j in (pairs(ids) if closed else zip(ids, ids[1:]))]
    missing = [e for e in path if e not in uses]
    on_rim = [e for e in path if len(uses.get(e,())) == 1]
    conflicts = [e for e in path if e in ambiguous]
    # At a regular interior point, opposite edges do not both lie on the same polygon.
    corners = set()
    seq = [ids[-1], *ids, ids[0]] if closed else ids
    vertices = set(seq[1:-1])
    for face in faces:
        for i, v in enumerate(face):
            if v in vertices:
                corners.add((v, edge(face[i-1],face[(i+1)%len(face)])))
    poles = [v for v in seq[1:-1] if len(links.get(v,())) != 4]
    turns = [v for u,v,w in zip(seq, seq[1:], seq[2:]) if (v,edge(u,w)) in corners]
    issues = []
    if missing or conflicts:
        issues.append("invalid_edges")
    if expected is not None and expected != len(path):
        issues.append("edge_count_mismatch")
    if (kind == "boundary" and len(on_rim) != len(path)) or (kind == "interior" and on_rim):
        issues.append("edge_kind_mismatch")
    if any(points[a] == points[b] for a, b in path):
        issues.append("zero_length")
    return dict(name=data["name"], edges=len(path)-len(missing), missing=missing,
                path_issues=issues, measurement=None if issues else line_measure(points, ids, closed),
                boundary_edges=on_rim, ambiguous_edges=conflicts,
                internal_poles=poles, same_face_turns=turns,
                continuous=not (missing or conflicts),
                regular_interior=not (missing or conflicts or poles or turns or on_rim),
                step_lengths=None if issues else distribution(math.dist(points[i], points[j]) for i, j in path))


def inspect(mesh, plan=None):
    faces = faces_of(mesh)
    points = [point(p) for p in mesh["vertices"]]
    if not points or not faces:
        raise ValueError("empty mesh")
    full = graph(points, faces)
    if plan is None:
        return parts(points, full[0])
    if not isinstance(plan.get("units"), str) or not plan["units"].strip():
        raise ValueError("provide mesh units")
    scale = max(abs(value) for p in points for value in p)
    tol = math.ulp(scale) * 32
    output = {"units": plan["units"], "scope": "static_candidates", "probes": [], "strips": []}
    for p in plan.get("probes", []):
        if not isinstance(p, dict):
            raise ValueError("expected a probe object")
        seed = p["seed_vertex"]
        subset = p.get("face_ids")
        links, uses, inside, ambiguous = full if subset is None else graph(points, faces, subset)
        selected = component(links, seed)
        indices = range(len(faces)) if subset is None else subset
        region = [i for i in indices if faces[i][0] in selected]
        if len(region) != len(indices) and subset is not None:
            raise ValueError("split disjoint face_ids into separate probes")
        center = point(p["center"])
        axis = unit(point(p["axis"]))
        width, limit = p["half_width"], p.get("angle_deg")
        if type(width) not in (int, float) or not math.isfinite(width) or width <= 0:
            raise ValueError("half_width must be positive")
        if limit is not None and (type(limit) not in (int, float) or not 0 < limit < 180):
            raise ValueError("invalid angle_deg")
        xyz = {i: diff(points[i], center) for i in selected}
        axial = {i: dot(x, axis) for i, x in xyz.items()}
        boundary = width + max(tol, width * 1e-7)
        band = {i for i in selected if abs(axial[i]) <= boundary}
        spanning = [(i, j) for i, j in uses if i in selected and
                    min(axial[i], axial[j]) < -boundary and max(axial[i], axial[j]) > boundary]
        hits, minima = [], []
        for f in region:
            face = faces[f]
            if len(face) != 4:
                continue
            if abs(sum(axial[i] for i in face) / 4.) > boundary:
                continue
            d = [unit(diff(points[j], points[i])) for i, j in pairs(face)]
            smallest = min(math.degrees(math.acos(max(-1., min(1., -dot(d[i-1], d[i])))))
                           for i in range(4))
            minima.append(smallest)
            if limit is not None and smallest < limit - 1e-7:
                hits.append(f)
        invalid = [e for e in ambiguous if e[0] in selected]
        candidates = regular = None
        if band and not invalid:
            candidates, regular = paths(inside, xyz, axis, axial, band, links,
                                        [faces[f] for f in region])
        output["probes"].append(dict(probe=p, component_vertices=len(selected),
            selection="face_ids" if subset is not None else "component_only_check_layer",
            regular_quad_loops=regular,
            band_vertices=len(band), spanning_edges=spanning,
            ambiguous_edges=invalid, quad_count=len(minima),
            median_min_angle=median(minima) if minima else None,
            acute_faces=hits if limit is not None else None,
            valence_gt_four={i: len(links[i]) for i in sorted(band) if len(links[i]) > 4},
            winding_candidates=candidates))
    links, uses = full[:2]
    invalid_edges = set(full[3])
    for strip in plan.get("strips", []):
        if not isinstance(strip, dict):
            raise ValueError("expected a strip object")
        rows = strip["rows"]
        if len(rows) < 2 or len({len(row) for row in rows}) != 1 or len(rows[0]) < 2:
            raise ValueError("need at least two equal rows with matching columns")
        flat = [i for row in rows for i in row]
        if len(set(flat)) != len(flat) or any(type(i) is not int or i not in links for i in flat):
            raise ValueError("invalid or reused vertex in strip")
        for line in rows + list(zip(*rows)):
            if any(edge(i, j) not in uses for i, j in zip(line, line[1:])):
                raise ValueError("strip contains missing native edge")
            if strip.get("measure_lines") and any(edge(i, j) in invalid_edges for i, j in zip(line, line[1:])):
                raise ValueError("strip contains ambiguous edges")
        spans = [[math.dist(points[i], points[j]) for i, j in zip(a, b)]
                 for a, b in zip(rows, rows[1:])]
        if min(map(min, spans)) <= tol:
            raise ValueError("zero or unresolvable step in strip")
        changes = []
        for idx, (a, b, c) in enumerate(zip(spans, spans[1:], spans[2:]), start=1):
            long_cols, short_cols = [], []
            for col, (x, y, z) in enumerate(zip(a, b, c)):
                margin = max(tol, 1e-7 * max(x, y, z))
                if y > max(x, z) + margin:
                    long_cols.append(col)
                if y < min(x, z) - margin:
                    short_cols.append(col)
            changes.append({"segment": idx, "long_columns": long_cols, "short_columns": short_cols})
        output["strips"].append(dict(name=strip["name"], columns=len(rows[0]),
            median_lengths=[median(r) for r in spans], min_lengths=list(map(min, spans)),
            max_lengths=list(map(max, spans)), local_extrema=changes))
        if strip.get("measure_lines"):
            output["strips"][-1]["lines"] = {
                "rows": [line_measure(points, line) for line in rows],
                "columns": [line_measure(points, line) for line in zip(*rows)]}
    if plan.get("grids"):
        output["grids"] = [grid_stats(points, faces, r, full) for r in plan["grids"]]
    if plan.get("guides"):
        output["guides"] = [trace_guide(points, faces, full, spec) for spec in plan["guides"]]
    if not any(output.get(s) for s in ("probes", "strips", "grids", "guides")):
        raise ValueError("supply guides, grids, probes or strips")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("plan", type=Path, nargs="?", help="Omit to list connected components")
    args = parser.parse_args()
    try:
        mesh = json.loads(args.mesh.read_text(encoding="utf-8-sig"))
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig")) if args.plan else None
        if args.plan and not isinstance(plan, dict):
            raise ValueError("plan must be a JSON object")
        result = inspect(mesh, plan)
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
