import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath


SCRIPTS = Path(__file__).resolve().parent


def executable(value, name, windows_patterns):
    if value:
        candidate = Path(value).expanduser()
        return str(candidate.resolve()) if candidate.is_file() else shutil.which(value)
    found = shutil.which(name)
    if found and Path(found).suffix.lower() not in {'.cmd', '.bat'}:
        return found
    root = os.environ.get('ProgramFiles')
    if root:
        for pattern in windows_patterns:
            matches = sorted(Path(root).glob(pattern), reverse=True)
            if matches:
                return str(matches[0])
    return found


def root_from_workspace(source):
    return next((p for p in source.parents if (p / 'workspace.mel').is_file()), None)


def texture_paths(cases, scene, project, roots, stage, allow_missing):
    requests = sorted({info[key] for case in cases for info in case['materials'].values()
                       for key in ('base', 'normal', 'alpha', 'specular') if info[key]})
    directories = list(dict.fromkeys([*roots, *([project] if project else []), scene.parent]))
    known = {}
    needed = {PurePosixPath(s.replace('\\', '/')).name.casefold() for s in requests}
    for directory in directories:
        if not needed:
            break
        for folder, _, files in os.walk(directory):
            for name in files:
                if name.casefold() in needed:
                    file = (Path(folder) / name).resolve()
                    known.setdefault(name.casefold(), set()).add(file)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    results, unresolved, copies = {}, [], {}
    for request in requests:
        raw = request.replace('\\', '/')
        filename = PurePosixPath(raw).name
        direct = Path(raw).expanduser()
        if direct.is_absolute() and direct.is_file():
            selected = direct.resolve()
        else:
            exact = {p.resolve() for root in directories for p in (root / direct, root / 'sourceimages' / direct)
                     if p.is_file()} if not direct.is_absolute() else set()
            choices = exact or known.get(filename.casefold(), set())

            def suffix_depth(path):
                depth = 0
                for a, b in zip(reversed(path.as_posix().split('/')), reversed(raw.split('/'))):
                    if a.casefold() != b.casefold():
                        break
                    depth += 1
                return depth

            best = max(map(suffix_depth, choices), default=0)
            matches = [p for p in choices if suffix_depth(p) == best]
            if len(matches) != 1:
                unresolved.append(request + (f' (ambiguous: {len(matches)} matches)' if matches else ' (not found)'))
                continue
            selected = matches[0]
        if selected not in copies:
            dest = stage / 'media' / f'{len(copies):04d}_{selected.name}'
            dest.parent.mkdir(parents=True, exist_ok=True)
            if Image is not None and selected.suffix.lower() == '.tga':
                dest = dest.with_suffix('.png')
                with Image.open(selected) as image:
                    image.save(dest, compress_level=4)
            else:
                shutil.copy2(selected, dest)
            copies[selected] = dest.relative_to(stage).as_posix()
        results[request] = copies[selected]
    if unresolved:
        message = 'Unresolved material textures:\n  ' + '\n  '.join(unresolved)
        if not allow_missing:
            raise ValueError(message + '\nSupply --texture-root or explicitly allow missing textures.')
        print('WARNING: ' + message, file=sys.stderr, flush=True)
    return results


def run(args):
    scene = args.scene.resolve(strict=True)
    if not scene.is_file() or scene.suffix.lower() not in {'.ma', '.mb'}:
        raise ValueError('Input must be a Maya scene (.ma or .mb).')
    output = args.output.resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError(f'Output is not an empty directory: {output}')
    project = args.maya_project.resolve(strict=True) if args.maya_project else root_from_workspace(scene)
    roots = [p.resolve(strict=True) for p in args.texture_root]
    if any(not p.is_dir() for p in roots + ([project] if project else [])):
        raise ValueError('Texture roots and Maya project must be directories.')
    if output == scene.parent or output in scene.parents:
        raise ValueError('Output cannot be the input scene directory or an ancestor.')
    maya = executable(args.mayapy, 'mayapy', ['Autodesk/Maya*/bin/mayapy.exe'])
    blender = executable(args.blender, 'blender', ['Blender Foundation/Blender 4.5*/blender.exe', 'Blender Foundation/Blender */blender.exe'])
    if not maya or not blender:
        raise ValueError('Maya and Blender are required; set --mayapy and --blender.')
    with tempfile.TemporaryDirectory(prefix='split_uv_') as temp:
        stage = Path(temp)
        for script in ('extract.py', 'build.py', 'verify.py'):
            shutil.copy2(SCRIPTS / script, stage)
        config = {'scene': str(scene), 'maya_project': str(project) if project else None,
                  'uv_set': args.uv_set, 'meshes': args.mesh}
        config_file = stage / 'config.json'
        config_file.write_text(json.dumps(config), encoding='utf-8')
        subprocess.run([maya, 'extract.py'], cwd=stage, check=True)
        cases = json.loads((stage / 'cases.json').read_text(encoding='utf-8'))
        config['textures'] = texture_paths(cases, scene, project, roots, stage, args.allow_missing_textures)
        config_file.write_text(json.dumps(config), encoding='utf-8')
        options = [blender, '-b', '--factory-startup', '--python-exit-code', '2', '--python']
        subprocess.run([*options, 'build.py'], cwd=stage, check=True)
        subprocess.run([*options, 'verify.py'], cwd=stage, check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.split_uv_publish_', dir=output.parent) as publish:
            ready = Path(publish) / 'delivery'
            shutil.copytree(stage / 'delivery', ready)
            if output.is_dir():
                output.rmdir()
            ready.rename(output)
        print(f'Output: {output}', flush=True)


def main():
    parser = argparse.ArgumentParser(description='Split evaluated Maya meshes by UV island and verify the FBX and Blender outputs.')
    parser.add_argument('scene', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--uv-set', help='Use this UV set instead of each mesh current set.')
    parser.add_argument('--mesh', action='append', default=[], help='Exact Maya transform name or full shape path. Repeat to select multiple meshes.')
    parser.add_argument('--texture-root', action='append', type=Path, default=[])
    parser.add_argument('--maya-project', type=Path)
    parser.add_argument('--allow-missing-textures', action='store_true')
    parser.add_argument('--mayapy')
    parser.add_argument('--blender')
    try:
        run(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
