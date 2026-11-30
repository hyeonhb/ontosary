"""Verify public packets, byte seals and accounting. --grade additionally replays the UI oracle."""
import argparse
import json
from pathlib import Path
from run import HERE, MOCK, SCREENS, KEYS, LIMIT, read, p, stage_message

DATA = HERE/'evidence'


def audit():
    fixed=read(HERE/'freeze.json')
    assert p.digest((DATA/'assignment.json').read_bytes())==fixed['assignmentSha256']
    assert p.digest((HERE/'run.py').read_bytes())==fixed['collectorSha256']
    for name,expected in fixed['materialHashes'].items():
        assert p.digest((p.HERE/'frozen'/name).read_bytes())==expected
    for role, name in [('writer','writer-start.json'),('patch','followup-start.json')]:
        first=p.packet(*SCREENS[role])
        assert first+b'\n'==(MOCK/name).read_bytes() and p.digest(first)==fixed['firstPacketSha256'][role]
    slots=read(DATA/'assignment.json')['writers']
    assert sorted(s['arm'] for s in slots)==['facts','fca'] and len({s['id'] for s in slots})==2
    batch=dict.fromkeys(KEYS,0)
    rows=[]
    seconds=0
    held=False
    fca_note=None
    for slot in [*slots,{'id':'patch','arm':'patch'}]:
        arm=slot['arm']
        role='patch' if arm=='patch' else 'writer'
        folder=DATA/slot['id']
        if role=='patch' and not fca_note:
            assert not folder.exists() and read(DATA/'followup.json')['reason']=='no-candidate-writer-note'
            rows.append({**slot,'reason':'no-candidate-writer-note','requests':0})
            break
        seal=read(folder/'seal.json')
        if seal['reason']=='batch-held':
            assert held or seconds>=2160 or any(batch[k]>=3*LIMIT[k] for k in LIMIT)
            rows.append({**slot,**seal,'requests':0})
            continue
        initial=read(folder/'initial.json')
        assert not held and initial['clean'] and initial['roots']==1 and not initial['remotes'] and initial['reviewerReadDenied']
        if role=='writer':
            assert initial['tree']==fixed['writerTree'] and initial['materialHashes']=={'functions.json':fixed['materialHashes']['functions.json']}
        else:
            assert initial['materialHashes']=={} and initial['noteSha256']==read(DATA/'followup.json')['usedSha256']==p.digest(fca_note)
        lines=[json.loads(line) for line in (folder/'trace.jsonl').read_bytes().splitlines()]
        history=[]
        totals=dict.fromkeys(KEYS,0)
        checkpoint=None
        submitted=None
        shells=0
        shell_errors=0
        clipped=[]
        models=set()
        no_model=0
        redacted_history=False
        for i,row in enumerate(lines,1):
            req,r=row['request'],row['response']
            assert not submitted and req['n']==i and req['sessionBefore']==totals and req['batchBefore']==batch
            assert all(totals[k]<LIMIT[k] and batch[k]<3*LIMIT[k] for k in LIMIT)
            assert 0<req['remainingSeconds']<=min(720,2160-seconds)+0.01
            assert ('publicPacketSha256' in row)==redacted_history
            assert row.get('publicPacketSha256',req['packetSha256'])==p.digest(p.packet(*SCREENS[role],history))
            if 'originalOutputSha256' in row:
                assert '<local-user>' in r['entry']['result']['output']
                redacted_history=True
            if i==1:
                assert req['packetSha256']==fixed['firstPacketSha256'][role]
            models.update(r['serverModels'])
            no_model+=not r['serverModels']
            if r['usage'] is not None:
                for k in KEYS:
                    totals[k]+=r['usage'][k]
                    batch[k]+=r['usage'][k]
                assert 0<=r['usage']['cached_input_tokens']<=r['usage']['input_tokens']
                assert 0<=r['usage']['reasoning_output_tokens']<=r['usage']['output_tokens']
            else:
                assert i==len(lines) and seal['reason']=='missing-usage'
            try:
                action=json.loads(r['answer'] or '')
            except ValueError:
                action=None
            if 'entry' in r:
                e=r['entry']
                if 'action' in e:
                    assert e['action']==action
                    if action['op']=='checkpoint':
                        assert role=='writer' and checkpoint is None and e['reply']==stage_message(arm)
                        checkpoint=action['text'].encode()
                    else:
                        assert action['op']=='shell'
                        shells+=1
                        shell_errors+=bool(e['result']['exit'])
                        if e['result']['bytes']>20000:
                            clipped.append(i)
                else:
                    assert e['answer']==r['answer'] and 'error' in e
                history.append(e)
            if 'entry' in r or 'submittedSha256' in r:
                assert r['exitCode']==0 and not r['timeout'] and r['usage'] is not None
                assert set(r['serverModels'])<={fixed['requested']}
                assert 0<=r['elapsedAtResponse']<=min(720,2160-seconds)
            if 'submittedSha256' in r:
                assert action['op']=='submit' and i==len(lines)
                if role=='writer':
                    assert checkpoint and (folder/'first.md').read_bytes()==action['text'].encode()
                submitted=(folder/('first.md' if role=='writer' else 'first.patch')).read_bytes()
                assert p.digest(submitted)==r['submittedSha256']
        if submitted is not None:
            assert round(lines[-1]['response']['elapsedAtResponse'],3)-0.001 <= seal['seconds'] <= lines[-1]['response']['elapsedSeconds']+0.001
        assert totals==seal['usage']
        assert (folder/'checkpoint.md').is_file()==(checkpoint is not None)
        if checkpoint is not None:
            assert (folder/'checkpoint.md').read_bytes()==checkpoint and p.digest(checkpoint)==seal['checkpointSha256']
        assert (submitted is not None)==(seal['reason'] in ('submitted','empty-submission'))
        assert seal['submissionSha256']==(p.digest(submitted) if submitted is not None else None)
        if seal['reason']=='token-limit':
            assert any(totals[k]>=LIMIT[k] for k in LIMIT)
        if arm=='fca' and submitted and submitted.strip():
            fca_note=submitted
        held=seal['hold']
        seconds+=seal['seconds']
        rows.append({**slot,**seal,'requests':len(lines),'shells':shells,'nonzeroShells':shell_errors,
                     'clippedAt':clipped,'serverModels':sorted(models),'noServerModelCount':no_model})
    return dict(slots=rows,batchUsage=batch,participantSeconds=round(seconds,3))


def grade_all(repo, out):
    from lab import BASE, REFERENCE, git
    from grade import grade
    from test_witness import observe
    import tempfile
    out.mkdir(parents=True,exist_ok=False)
    fca=next(s for s in read(DATA/'assignment.json')['writers'] if s['arm']=='fca')
    note=DATA/fca['id']/'first.md'
    raw=note.read_bytes() if note.exists() else b''
    with tempfile.TemporaryDirectory(prefix='drawing-replay-') as scratch:
        template=Path(scratch)/'template'
        p.snapshot(repo,template,BASE,raw if raw.strip() else None)
        if (DATA/'patch/initial.json').exists():
            assert git(template,'rev-parse','HEAD^{tree}').decode().strip()==read(DATA/'patch/initial.json')['tree']
        patches={'original':b'','reference':git(repo,'diff','--binary',BASE,REFERENCE)}
        if (DATA/'patch/first.patch').exists():
            patches['first']=(DATA/'patch/first.patch').read_bytes()
        for name,data in patches.items():
            patch=Path(scratch)/(name+'.patch')
            patch.write_bytes(data)
            result=grade(template,patch,out/(name+'.json'))
            if name in ('original','reference'):
                assert result['actions']=={'ordinary':name=='reference','locked':True,'off-path':True}
                assert result['lasso']==['passed']*6 and result['probe']==['passed']*2 and result['run']['exit']==0
            archived=DATA/'grades'/(name+'.json')
            if archived.exists():
                prior=read(archived)
                for k in ('patchSha256','applied','scenes','actions','probe','lasso','complete'):
                    assert result.get(k)==prior.get(k),(name,k)
            print(name,result.get('actions'),result.get('lasso'),result['complete'],flush=True)
        archived_test=DATA/'test-on-original.json'
        if archived_test.exists():
            witness=observe(template,DATA/'patch/first.patch')
            (out/'test-on-original.json').write_text(json.dumps(witness,indent=2)+'\n')
            prior=read(archived_test)
            assert witness['patchSha256']==prior['patchSha256'] and witness['paths']==prior['paths']
            assert witness['run']['exit']==prior['run']['exit']==1
            assert 'expected false to be true' in witness['run']['output']
            print('submitted regression on original: ordinary arrow survived',flush=True)



if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grade',nargs=2,type=Path,metavar=('UPSTREAM_GIT','NEW_OUTPUT'))
    args=parser.parse_args()
    print(json.dumps(audit(),indent=2))
    if args.grade:
        grade_all(*(p.resolve() for p in args.grade))
