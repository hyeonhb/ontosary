"""Audit the four public CLI results and build the two writer handouts."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def prepare(source, raw, out):
    config_root = source / 'packages/excalidraw'
    scan, result, prefix, over = [read(raw / (name + '.json')) for name in ('scan', 'scoped', 'prefix', 'over')]
    version = {'requested': '4.9.4', 'used': '4.9.4'}
    limits = {'maxObjects': 128, 'maxAttributes': 64, 'maxConcepts': 256}
    assert all(r['compiler'] == version for r in (scan, result, prefix, over))
    assert scan['diagnostics'] == [] and result['limits'] == limits and not result['truncated']
    selected = [fn for fn in scan['functions'] if fn['evidence']['file'] == 'eraser/index.ts']
    scope, context = result['scope'], result['context']
    assert scope['functions'] == [{k: f[k] for k in ('id', 'evidence')} for f in selected]
    assert context['objects'] == sorted(f['id'] for f in selected)
    assert scope['counts'] == {'objects': 10, 'attributes': 63, 'incidences': 88}
    assert (len(result['concepts']), len(result['candidates'])) == (25, 12)
    collision = '../element/src/collision.ts:5446:intersectElementWithLineSegment'
    assert over['functions'] == sorted(context['objects'] + [collision])
    assert over['stage'] == 'input-limit' and over['enumeratedConcepts'] == 0 and over['limits'] == limits
    assert over['counts'] == {'objects': 11, 'attributes': 66, 'incidences': 99}
    assert prefix['truncated'] and prefix['limits'] == {**limits, 'maxConcepts': 3}
    assert prefix['concepts'] == result['concepts'][:3] and prefix['context'] == context

    refs, locations, attributes = {}, {}, {}
    for fn in selected:
        expected = {'returns:' + fn['returnType']}
        for kind, declarations in [('type', fn['referencedTypes']), ('property', fn['properties']),
                                  ('condition', [v['declaration'] for c in fn['conditions']
                                     for v in c['normalization'].get('variables', [])])]:
            for ref in declarations:
                refs[ref['id']] = ref
                expected.add(kind + ':' + ref['id'])
        assert sorted(expected) == context['incidence'][fn['id']]
    assert refs == {r['id']: r for r in scope['declarations']}
    # Place compiler library references inside the writer's installed checkout.
    # Match the complete declaration file bytes before relocating its coordinate.
    id_map = {}
    for key, ref in refs.items():
        ev = ref['evidence']
        original = (config_root / ev['file']).resolve()
        if original.is_relative_to(source):
            local = original
        else:
            local = source / 'node_modules/typescript/lib' / original.name
            assert original.parent.name == 'lib' and original.read_bytes() == local.read_bytes()
        repo_file = local.relative_to(source).as_posix()
        portable = f"{repo_file}:{ev['start']['offset']}:{ref['name']}"
        id_map[key] = portable
        locations[portable] = {**ev, 'file': repo_file}
    for attr in context['attributes']:
        kind, value = attr.split(':', 1)
        attributes[attr] = attr if kind == 'returns' else kind + ':' + id_map[value]
    assert len(set(attributes.values())) == len(attributes)
    out.mkdir(parents=True, exist_ok=False)
    functions = [{**f, 'attributes': sorted(attributes[a] for a in context['incidence'][f['id']])}
                 for f in scope['functions']]
    write(out/'functions.json', dict(functionCoordinateBase='packages/excalidraw', declarationCoordinateBase='.',
                                    functions=functions, declarations=locations))
    write(out/'candidates.json', [
        {'id': c['id'], 'extent': c['extent'], 'intent': sorted(attributes[a] for a in c['intent']),
         'reviewStatus': c['reviewStatus']} for c in result['candidates']])
    write(out/'verification.json', dict(revision='3bdaafe4b5ecde577fe9b5c69a5d1819e37c4ccb',
          compiler=version, config='packages/excalidraw/tsconfig.json', files=len(scan['files']),
          scannedFunctions=len(scan['functions']), diagnostics=0, selectedIds=context['objects'],
          counts=scope['counts'], limits=limits, truncated=result['truncated'], formalConcepts=25,
          candidates=12, matchedDeclarations=len(refs),
          outsideModuleDeclarations=sum(r['evidence']['file'] != 'eraser/index.ts' for r in refs.values()),
          outsideExample={k:next(r for r in refs.values() if r['name']==n and r['evidence']['file']==file)
                          for k,n,file in [('type','GlobalPoint','../math/src/types.ts'),
                                           ('property','locked','../element/src/types.ts')]},
          inputLimit=over, prefix={'counts':prefix['scope']['counts'],'limits':prefix['limits'],
          'truncated':True, 'emitted':[c['id'] for c in prefix['concepts']]},
          writerFiles={name:hashlib.sha256((out/name).read_bytes()).hexdigest()
                       for name in ('functions.json','candidates.json')}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('source','raw','out'):
        p.add_argument(arg,type=Path)
    args = p.parse_args()
    prepare(args.source.resolve(), args.raw, args.out)
