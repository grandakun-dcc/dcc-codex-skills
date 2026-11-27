---
name: split-mesh-by-uv
description: Split UV-mapped Maya meshes into 3D parts by UV island, export per-mesh FBX, and lay out originals and parts in a Blender comparison. Use for Maya .ma/.mb, UV shell extraction, and clothing case comparisons; not for flattening or filling geometry.
---

# Split Mesh by UV Island

Extract the original 3D faces. Use the chosen UV set's shell IDs, not UV position proximity, material boundaries, or loose 3D components. Retain small islands; do not fill, thicken, flatten, remesh, or omit geometry unless explicitly requested.

## Run

Use [scripts/split_uv.py](scripts/split_uv.py) for trusted Maya `.ma` or `.mb` files. It needs Python 3.8+, Maya `mayapy`, and Blender 4.5 LTS. Specify the executables with `--mayapy` and `--blender` when they are not on PATH or in the standard Windows install locations. Pillow is optional and enables lossless TGA-to-PNG packing.

```text
python <skill-directory>/scripts/split_uv.py <scene.ma> --output <output> --texture-root <asset-directory>
```

- Use an empty or new output directory. The helper stages and checks the results before publishing; it does not edit the source or overwrite a prior delivery.
- Omit `--uv-set` to use each mesh's current set; pass `--uv-set map1` to force it. Stop if any source face lacks a UV in the split set. Secondary sets are copied; missing secondary corners use `(0, 0)` and are marked in the Blend file.
- Each non-intermediate mesh is a case. Use repeatable `--mesh` selectors (exact Maya transform name or full shape path) to exclude unrelated meshes. Use `--maya-project` for project-relative resources and repeat `--texture-root` for packaged assets. Resolve missing or ambiguous textures before delivery, or use `--allow-missing-textures` only when a geometry-only or partial material result is acceptable.
- The helper bakes the evaluated mesh at the saved pose. Common direct file-based material inputs are transferred; rigs, vertex colors, procedural shader graphs, and UDIM workflows are not reproduced. For another input format, use its native mesh/UV API or ask for a Maya export if that is necessary; do not rename the extension or assume UV IDs survive a conversion unchanged.

## Deliver

- `fbx/`: one FBX per case with only the UV parts, in the source world-space arrangement and scale.
- `UV_Island_Comparison.blend`: one row per case, original at the far left, parts to the right in decreasing face-count order. Comparison offsets never enter the FBX.
- `UV_Island_Overview.png`: front overview. Inspect it for clipped rows or overlapping parts; reframe if needed.

Report the case and part counts, any material limitations, and the output paths. The helper re-imports each FBX and checks that source faces, positions, UVs, normals, and material assignments survive; a failed check is not a completed export.
