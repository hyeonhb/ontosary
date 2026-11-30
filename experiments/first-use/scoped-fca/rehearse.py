"""Local-only delivery rehearsal. Codex requests terminate at a loopback HTTP capture."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'excalidraw-arrow-comparison'))
from grade import grade
from lab import BASE, REFERENCE, git, shell, workspace
from collect import shipping, validate_packet

AUTHOR = '3bdaafe4b5ecde577fe9b5c69a5d1819e37c4ccb'
NOTE = Path('dev-docs/docs/codebase/eraser.md')
QUESTION = '드래그 중 어떤 요소가 삭제 대기에 들어가고, 실제 삭제는 언제 확정되는가?'
ACTION = '작업 사본을 조사할 수 있습니다. 매번 JSON 한 개로 요청하세요. {"op":"shell","command":"..."}은 저장소 루트에서 명령을 실행합니다.'
WRITER = ACTION + ' 공통 함수·속성·선언 위치는 ../input/functions.json에 있습니다. 다른 소스와 테스트도 확인할 수 있습니다. ' + \
    '우선 {"op":"checkpoint","text":"..."}로 지금까지 확인한 관계·예외·근거 위치와 남은 질문을 남기세요.'
FINALIZE = '조사를 계속하고 {"op":"submit","text":"..."}로 동료를 위한 첫 기록을 제출하세요. 각 주장에 성립 조건과 소스 또는 테스트 위치를 적어 주세요.'
PATCH = ACTION + ' 편집과 로컬 테스트를 할 수 있습니다. {"op":"submit","summary":"..."}를 보내면 새 파일을 포함한 현재 변경을 첫 패치로 제출하고 종료합니다.'
TASK = (HERE.parent/'excalidraw-followup/request.md').read_text()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def packet(task, instructions, history=()):
    return shipping.encode({'task':task, 'instructions':instructions, 'history':list(history)})


def snapshot(repo, source, revision, note=None):
    source.mkdir()
    with subprocess.Popen(['git','-C',repo,'archive',revision],stdout=subprocess.PIPE) as archive:
        subprocess.run(['tar','-xf','-','-C',source],stdin=archive.stdout,check=True)
        archive.stdout.close()
        assert archive.wait() == 0
    git(source,'init','-q')
    with (source.parent/(source.name+'-install.log')).open('wb') as log:
        subprocess.run(['npx','--yes','--package=yarn@1.22.22','-c','yarn install --frozen-lockfile --non-interactive'],
                       cwd=source,stdout=log,stderr=subprocess.STDOUT,check=True)
    paths = git(repo,'ls-tree','-rz','--name-only',revision)
    git(source,'add','-f','--pathspec-from-file=-','--pathspec-file-nul',data=paths)
    assert git(source,'write-tree') == git(repo,'rev-parse',revision+'^{tree}')
    if note is not None:
        with (source/NOTE).open('xb') as doc:
            doc.write(note)
        git(source,'add','--',NOTE)
    git(source,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Source snapshot')
    assert git(source,'status','--porcelain') == b'' and git(source,'remote') == b''
    assert git(source,'rev-list','--count','HEAD').strip() == b'1'


def seal(directory, raw):
    directory.mkdir()
    with (directory/'first.md').open('xb') as f:
        f.write(raw)
    (directory/'sha256').write_text(digest(raw))


def followup_note(sealed):
    directory = sealed/'fca'
    if not (directory/'first.md').is_file():
        return None
    raw = (directory/'first.md').read_bytes()
    if digest(raw) != (directory/'sha256').read_text():
        raise ValueError('First-note digest mismatch')
    return raw if raw.strip() else None


def command(area, cmd):
    result = shell(area,cmd,60)
    assert result['exit'] == 0 and not result['timeout'], (cmd,result)
    return result['output']


def rehearse(repo, out):
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='drawing-preparation-',dir='/private/tmp') as tmp:
        work = Path(tmp)
        for sub in ('empty','mock-home','sealed'):
            (work/sub).mkdir()
        # Only the local capture is invoked; the collector's provider entry point is unused.
        catalog = json.loads((Path.home()/'.codex/models_cache.json').read_bytes())
        entry = next(m for m in catalog['models'] if m['slug']==shipping.MODEL)
        (work/'catalog.json').write_text(json.dumps({'models':[{**entry,**shipping.PRIOR['catalogOverrides']}]}))
        (work/'system.txt').write_text(shipping.SYSTEM)
        proof = {'mode':'scripted mock, loopback only','participantModelCalls':0,'system':shipping.SYSTEM,
                 'nativeTools':[], 'wireRoles':['developer','user'],'writers':{}}
        writer_start = packet(QUESTION,WRITER)
        (out/'writer-start.json').write_bytes(writer_start+b'\n')
        proof['writerStartSha256'] = validate_packet(writer_start,work)
        snapshot(repo,work/'writers',AUTHOR)
        for arm in ('facts','fca'):
            area = workspace(work/'writers')
            try:
                inputs = area/'input'
                inputs.mkdir()
                shutil.copyfile(HERE/'frozen/functions.json',inputs/'functions.json')
                initial = command(area,'ls -A ../input && git status --porcelain && git rev-parse HEAD^{tree}')
                assert initial.splitlines() == ['functions.json',git(repo,'rev-parse',AUTHOR+'^{tree}').decode().strip()]
                assert command(area,'test ! -e ../input/candidates.json && test ! -e '+str(NOTE)) == ''
                stage = FINALIZE
                if arm == 'fca':
                    shutil.copyfile(HERE/'frozen/candidates.json',inputs/'candidates.json')
                    stage += ' 추가로 ../input/candidates.json에서 같은 사실을 묶은 미검토 후보를 확인할 수 있습니다.'
                checkpoint = {'op':'checkpoint','text':'모의 중간 기록'}
                continuation = packet(QUESTION,WRITER,[{'action':checkpoint,'reply':stage}])
                proof['writers'][arm] = {
                    'initial':initial.splitlines(), 'continuation':json.loads(continuation),
                    'continuationSha256':validate_packet(continuation,work),
                    'filesAfterCheckpoint':{p.name:digest(p.read_bytes()) for p in sorted(inputs.iterdir())},
                    'outsideModuleRead':command(area, 'rg -n -m1 "eraseElements\\(" packages/excalidraw/components/App.tsx').strip()}
            finally:
                shutil.rmtree(area)
        sealed = work/'sealed'
        seal(sealed/'facts',b'Facts-only mock note.\n')
        assert followup_note(sealed) is None
        mock = '모의 기록입니다. eraser 리허설 본문 표식.\n'.encode()
        seal(sealed/'fca', mock)
        assert followup_note(sealed) == mock
        snapshot(repo,work/'followup',BASE,followup_note(sealed))
        area = workspace(work/'followup')
        try:
            data = packet(TASK,PATCH)
            (out/'followup-start.json').write_bytes(data+b'\n')
            proof['followup'] = {
                'missingFcaNote':'no follow-up allocation', 'selected':'fca/first.md',
                'mockNoteSha256':digest(mock), 'wireSha256':validate_packet(data,work),
                'initialStatus':command(area,'git status --porcelain=v1'),
                'history':command(area,'git rev-list --count HEAD && git remote -v').splitlines(),
                'trackedBlob':command(area,'git rev-parse HEAD:'+NOTE.as_posix()).strip(),
                'changedFromUpstream':[NOTE.as_posix()],
            }
            expected = git(repo,'ls-tree','-rz',BASE).split(b'\0')
            actual = git(area/'source','ls-tree','-rz','HEAD').split(b'\0')
            assert [e for e in actual if not e.endswith(b'\t'+bytes(NOTE))] == expected
            assert (area/'source'/NOTE).read_bytes() == mock
            assert not proof['followup']['initialStatus'] and proof['followup']['history']==['1']
            for hidden in [HERE/'frozen/candidates.json',work/'sealed/facts/first.md',work/'writers/package.json']:
                assert shell(area,'cat "'+str(hidden)+'"',10)['exit'] != 0
            assert shell(area,'git cat-file -e '+REFERENCE,10)['exit'] != 0
            filename = command(area,'git grep -il eraser -- dev-docs/docs/codebase')
            body = command(area,'git grep -in eraser -- dev-docs/docs/codebase')
            source = command(area,'rg -n -m1 "!el.locked" packages/excalidraw/eraser/index.ts')
            assert NOTE.as_posix() in filename.splitlines() and mock.decode().strip() in body and '!el.locked' in source
            proof['followup']['scriptedSearch'] = {'filenameOnly':filename,'matchingBody':body,'sourceEvidence':source}
        finally:
            shutil.rmtree(area)
        for label,patch in [('original',b''),('reference',git(repo,'diff','--binary',BASE,REFERENCE))]:
            file = work/(label+'.patch')
            file.write_bytes(patch)
            r = grade(work/'followup',file,out/(label+'.json'))
            assert r['applied'] and r['actions']=={'ordinary':label=='reference','locked':True,'off-path':True}
            assert r['lasso']==['passed']*6 and r['complete']==(label=='reference')
        (out/'delivery.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    rehearse(args.upstream.resolve(),args.output.resolve())
