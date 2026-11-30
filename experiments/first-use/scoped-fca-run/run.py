"""One allocation per role. Uses the reviewed loopback capture, shell and metered login transport."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'scoped-fca'))
import rehearse as p
from lab import save

ROOT = HERE.parents[2]
WORK = ROOT/'work/scoped-fca-run'
REPO = ROOT/'work/excalidraw-followup/upstream.git'
MOCK = p.HERE/'mock'
LIMIT = {'input_tokens':500000, 'output_tokens':8000}
KEYS = ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')
SCREENS = {'writer':(p.QUESTION,p.WRITER),'patch':(p.TASK,p.PATCH)}
GRADING = HERE/'blind-review.md'


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_bytes())


def freeze():
    t = time.monotonic()
    for name in ('empty','mock-home','blind','sessions'):
        (WORK/name).mkdir()
    cache = read(Path.home()/'.codex/models_cache.json')
    model = next(m for m in cache['models'] if m['slug']==p.shipping.MODEL)
    save(WORK/'catalog.json',{'models':[{**model,**p.shipping.PRIOR['catalogOverrides']}]})
    (WORK/'system.txt').write_text(p.shipping.SYSTEM)
    mock = read(MOCK/'delivery.json')
    packets = {}
    for role,screen in SCREENS.items():
        data = p.packet(*screen)
        source = MOCK/('writer-start.json' if role=='writer' else 'followup-start.json')
        assert data+b'\n'==source.read_bytes()
        packets[role] = p.validate_packet(data,WORK)
    assert packets == {'writer':mock['writerStartSha256'],'patch':mock['followup']['wireSha256']}
    for arm in ('facts','fca'):
        continuation = mock['writers'][arm]['continuation']
        assert p.validate_packet(p.packet(p.QUESTION,p.WRITER,continuation['history']),WORK)==mock['writers'][arm]['continuationSha256']
    materials = {name:p.digest((p.HERE/'frozen'/name).read_bytes()) for name in ('functions.json','candidates.json')}
    assert materials==mock['writers']['fca']['filesAfterCheckpoint']
    assert (p.HERE/'frozen/functions.json').stat().st_size==29049
    arms = ['facts','fca']
    secrets.SystemRandom().shuffle(arms)
    allocation = {'nonce':secrets.token_hex(24),'writers':[{'id':secrets.token_hex(5),'arm':a} for a in arms]}
    save(WORK/'assignment.json',allocation)
    save(HERE/'freeze.json',dict(created=now(), requested=p.shipping.MODEL, effort='medium',
         cli=subprocess.check_output(['codex','--version'],text=True).strip(),
         system=p.shipping.SYSTEM, nativeTools=[], roles=['developer','user'], firstPacketSha256=packets,
         continuationHashes={a:mock['writers'][a]['continuationSha256'] for a in arms},
         assignmentSha256=p.digest((WORK/'assignment.json').read_bytes()), materialHashes=materials,
         catalogSha256=p.digest((WORK/'catalog.json').read_bytes()), collectorSha256=p.digest(Path(__file__).read_bytes()),
         perSession={**LIMIT,'seconds':720},total={k:v*3 for k,v in {**LIMIT,'seconds':720}.items()},
         writerTree=p.git(WORK/'writer-template','rev-parse','HEAD^{tree}').decode().strip(),
         writerSnapshotSeconds=float((WORK/'writer-setup-seconds').read_text()),freezeSeconds=round(time.monotonic()-t,3)))


def assignment():
    fixed = read(HERE/'freeze.json')
    assert p.digest(Path(__file__).read_bytes())==fixed['collectorSha256']
    assert p.digest((WORK/'assignment.json').read_bytes())==fixed['assignmentSha256']
    assert p.digest((WORK/'catalog.json').read_bytes())==fixed['catalogSha256']
    assert (WORK/'system.txt').read_text()==p.shipping.SYSTEM
    assert {n:p.digest((p.HERE/'frozen'/n).read_bytes()) for n in fixed['materialHashes']}==fixed['materialHashes']
    return read(WORK/'assignment.json')['writers']


def stage_message(arm):
    return read(MOCK/'delivery.json')['writers'][arm]['continuation']['history'][0]['reply']


def collect(ident, arm, template):
    setup = time.monotonic()
    previous = [read(f) for f in (WORK/'sessions').glob('*/seal.json')]
    session = WORK/'sessions'/ident
    session.mkdir()
    role = 'patch' if arm=='patch' else 'writer'
    total = {k:sum(s['usage'][k] for s in previous) for k in KEYS}
    available = 2160-sum(s['seconds'] for s in previous)
    if available<=0 or any(s['hold'] for s in previous) or any(total[k]>=3*LIMIT[k] for k in LIMIT):
        save(session/'seal.json',dict(reason='batch-held',usage=dict.fromkeys(KEYS,0),seconds=0,hold=True))
        return
    area = p.workspace(template)
    try:
        src = area/'source'
        if role=='writer':
            (area/'input').mkdir()
            shutil.copyfile(p.HERE/'frozen/functions.json',area/'input/functions.json')
            assert not (area/'input/candidates.json').exists() and not (src/p.NOTE).exists()
        tree = p.git(src,'rev-parse','HEAD^{tree}').decode().strip()
        assert p.git(src,'status','--porcelain')==b'' and p.git(src,'remote')==b''
        assert p.git(src,'rev-list','--count','HEAD').strip()==b'1'
        assert p.shell(area,'cat "'+str(HERE/'freeze.json')+'"',10)['exit']!=0
        save(session/'initial.json',dict(tree=tree,clean=True,roots=1,remotes=[],reviewerReadDenied=True,
             materialHashes={f.name:p.digest(f.read_bytes()) for f in (area/'input').glob('*')},
             noteSha256=p.digest((src/p.NOTE).read_bytes()) if role=='patch' else None,
             setupSeconds=round(time.monotonic()-setup,3)))
        history = []
        sums = dict.fromkeys(KEYS,0)
        started = time.monotonic()
        deadline = started+min(720,available)
        reason = None
        hold = False
        while reason is None:
            data = p.packet(*SCREENS[role],history)
            if not history:
                assert p.digest(data)==read(HERE/'freeze.json')['firstPacketSha256'][role]
            if time.monotonic()>=deadline:
                reason = 'time-limit'
                break
            if any(sums[k]>=LIMIT[k] for k in LIMIT):
                reason = 'token-limit'
                break
            if any(total[k]>=3*LIMIT[k] for k in LIMIT):
                reason,hold='batch-token-limit',True
                break
            number = len(history)+1
            marker = dict(n=number,at=now(),packetSha256=p.digest(data),sessionBefore=sums.copy(),
                          batchBefore=total.copy(),remainingSeconds=deadline-time.monotonic())
            save(session/f'{number:03}-request.json',marker)
            r = p.shipping.invoke(WORK,data,max(.001,deadline-time.monotonic()))
            r.update(received=now(),elapsedAtResponse=time.monotonic()-started)
            u = r['usage']
            measured = isinstance(u,dict) and all(type(u.get(k)) is int and u[k]>=0 for k in KEYS)
            if measured:
                for k in KEYS:
                    sums[k]+=u[k]
                    total[k]+=u[k]
            if not measured:
                reason,hold='missing-usage',True
            elif set(r['serverModels'])-{p.shipping.MODEL}:
                reason,hold='model-mismatch',True
            elif time.monotonic()>=deadline or r['timeout']:
                reason='time-limit'
            elif r['exitCode']:
                reason='provider-error'
            else:
                try:
                    action = json.loads(r['answer'] or '')
                except ValueError:
                    action = None
                op = action.get('op') if isinstance(action,dict) else None
                checkpoint = session/'checkpoint.md'
                if op=='submit' and (role=='patch' or (checkpoint.is_file() and isinstance(action.get('text'),str))):
                    submission_time = time.monotonic()-started
                    if role=='patch':
                        p.git(src,'add','-A')
                        raw = p.git(src,'diff','--cached','--binary','--full-index','--no-ext-diff','HEAD')
                        target = session/'first.patch'
                    else:
                        raw = action['text'].encode()
                        target = session/'first.md'
                    with target.open('xb') as f:
                        f.write(raw)
                    r['submittedSha256']=p.digest(raw)
                    reason='submitted' if raw.strip() else 'empty-submission'
                elif op=='checkpoint' and role=='writer' and not checkpoint.exists() and isinstance(action.get('text'),str) and action['text'].strip():
                    checkpoint.write_bytes(action['text'].encode())
                    if arm=='fca':
                        shutil.copyfile(p.HERE/'frozen/candidates.json',area/'input/candidates.json')
                    r['entry']={'action':action,'reply':stage_message(arm)}
                elif op=='shell' and isinstance(action.get('command'),str):
                    r['entry']={'action':action,'result':p.shell(area,action['command'],max(.001,deadline-time.monotonic()))}
                else:
                    r['entry']={'answer':r['answer'],'error':'Invalid action for this stage; follow the current instructions.'}
            if 'entry' in r:
                history.append(r['entry'])
            r['elapsedSeconds']=round(time.monotonic()-started,3)
            save(session/f'{number:03}.json',r)
        seconds=submission_time if reason in ('submitted','empty-submission') else time.monotonic()-started
        save(session/'seal.json',dict(reason=reason,hold=hold,usage=sums,seconds=round(seconds,3),
             checkpointSha256=p.digest((session/'checkpoint.md').read_bytes()) if (session/'checkpoint.md').exists() else None,
             submissionSha256=r.get('submittedSha256')))
    finally:
        shutil.rmtree(area)


def writers():
    slots=assignment()
    for slot in slots:
        collect(slot['id'],slot['arm'],WORK/'writer-template')
    for slot in slots:
        note=WORK/'sessions'/slot['id']/'first.md'
        if note.is_file():
            shutil.copyfile(note,WORK/'blind'/(slot['id']+'.md'))


def follow():
    slots=assignment()
    # Open the role key only after the content-only verdict is in Git.
    assert p.git(ROOT,'show','HEAD:'+str(GRADING.relative_to(ROOT)))==GRADING.read_bytes()
    t=time.monotonic()
    fca=next(s for s in slots if s['arm']=='fca')
    directory=WORK/'sessions'/fca['id']
    note=directory/'first.md'
    seal=read(directory/'seal.json')
    if not note.exists() or not note.read_bytes().strip():
        save(WORK/'followup.json',dict(reason='no-candidate-writer-note'))
        return
    assert seal['submissionSha256']==p.digest(note.read_bytes())
    template=WORK/'patch-template'
    p.snapshot(REPO,template,p.BASE,note.read_bytes())
    assert (template/p.NOTE).read_bytes()==note.read_bytes()
    assert [x for x in p.git(template,'ls-tree','-rz','HEAD').split(b'\0') if not x.endswith(b'\t'+bytes(p.NOTE))]==p.git(REPO,'ls-tree','-rz',p.BASE).split(b'\0')
    save(WORK/'followup.json',dict(templateSeconds=round(time.monotonic()-t,3),usedSha256=seal['submissionSha256']))
    collect('patch','patch',template)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['freeze','writers','follow'])
    {'freeze':freeze,'writers':writers,'follow':follow}[parser.parse_args().action]()
