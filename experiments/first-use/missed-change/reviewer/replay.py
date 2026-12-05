"""Replay one historical omission from a local Excalidraw repository. No model calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PROBE = HERE / 'ownerDocument.test.tsx'
TARGET = Path('packages/excalidraw/tests/ownerDocument.test.tsx')
REVISIONS = {
    'prior': 'e1b7aacb356a492aa1e0fc6eb57b8896124027f0',
    'first': 'd3a9c2a195182bf65b526ccb7a19de96f4bdfdb3',
    'follow': '9c2e462ec23e54c4cf0493328840d6a27191c674',
}
CASES = {
    'drag': 'reorders two color picks with pointer events in the editor window',
    'keys': 'routes the next palette key to the editor that opened the picker',
}


def materialize(repo, rev, tree):
    tree.mkdir()
    with subprocess.Popen(['git', '-C', repo, 'archive', rev], stdout=subprocess.PIPE) as archive:
        subprocess.run(['tar', '-xf', '-', '-C', tree], stdin=archive.stdout, check=True)
        archive.stdout.close()
        if archive.wait():
            raise RuntimeError(f'git archive failed for {rev}')


def observe(tree, output, drag_only=False):
    report = output.with_suffix('.json')
    args = [tree / 'node_modules/.bin/vitest', 'run', str(TARGET), '--pool=threads',
            '--reporter=default', '--reporter=json', f'--outputFile.json={report}']
    if drag_only:
        args.extend(['-t', CASES['drag']])
    with output.open('w') as log:
        result = subprocess.run(args, cwd=tree, stdout=log, stderr=subprocess.STDOUT)

    raw = re.sub(r'\x1b\[[0-9;]*m', '', output.read_text())
    expected = {'drag'} if drag_only else set(CASES)
    values = [json.loads(s) for s in re.findall(r'^OBS (\{.*\})$', raw, re.M)]
    if len(values) != len(expected) or {v['path'] for v in values} != expected:
        raise RuntimeError(f'Incomplete behavior observations; inspect {output}')
    suites = json.loads(report.read_bytes())['testResults']
    if len(suites) != 1 or 'Unhandled Errors' in raw:
        raise RuntimeError(f'Unexpected suite or runtime error: {output}')
    outcomes = {}
    for case in suites[0]['assertionResults']:
        outcomes[case['title']] = case['status']
        if case['status'] == 'failed':
            failures = case['failureMessages']
            if not failures or not all('AssertionError: expected' in msg for msg in failures):
                raise RuntimeError(f'Test infrastructure failure: {output}')
    if set(outcomes) != set(CASES.values()):
        raise RuntimeError(f'Unexpected test cases: {report}')
    paths = {}
    for value in values:
        path = value['path']
        paths[path] = {'status': outcomes[CASES[path]], 'actual': value['actual']}
    return {'exit': result.returncode, 'paths': paths}


def main(repo, out):
    out.mkdir()
    env = {**os.environ, 'YARN_CACHE_FOLDER': os.environ.get('YARN_CACHE_FOLDER', str(out/'yarn-cache'))}
    matrix = {}
    for name, rev in REVISIONS.items():
        tree = out / name
        materialize(repo, rev, tree)
        with (out / f'{name}-install.log').open('w') as log:
            subprocess.run(['npx', '--yes', '--package=yarn@1.22.22', '-c',
                            'yarn install --ignore-scripts --frozen-lockfile --non-interactive'],
                           cwd=tree, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        if (tree / TARGET).exists():
            raise FileExistsError(tree / TARGET)
        shutil.copyfile(PROBE, tree / TARGET)
        matrix[name] = observe(tree, out / f'{name}.log', drag_only=(name == 'prior'))

    # Keep the first revision's dependencies and change just the follow-up's production file.
    component = Path('packages/excalidraw/components/PropertiesPopover.tsx')
    first_file = out / 'first' / component
    original = first_file.read_bytes()
    try:
        shutil.copyfile(out / 'follow' / component, first_file)
        matrix['componentOnly'] = observe(out / 'first', out / 'component-only.log')
    finally:
        first_file.write_bytes(original)

    result = dict(revisions=REVISIONS, probeSha256=hashlib.sha256(PROBE.read_bytes()).hexdigest(), matrix=matrix)
    (out / 'matrix.json').write_text(json.dumps(result, indent=2) + '\n')
    if result != json.loads((HERE / 'matrix.json').read_bytes()):
        raise RuntimeError(f'Behavior differs; inspect {out}/matrix.json')
    print(json.dumps(matrix, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream_git', type=Path)
    parser.add_argument('new_directory', type=Path)
    args = parser.parse_args()
    main(args.upstream_git.resolve(), args.new_directory.resolve())
