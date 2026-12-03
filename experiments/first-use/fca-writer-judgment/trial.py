"""One pair of writers, with an externally reviewed checkpoint before disclosure."""
import argparse
from datetime import datetime, timezone
import getpass
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'scoped-fca'))
import rehearse as lab
from lab import save

WORK = HERE.parents[2] / 'work/fca-writer-judgment'
SOURCE = WORK.parent / 'excalidraw-followup/upstream.git'
FACTS = lab.HERE / 'frozen/functions.json'
CANDIDATES = lab.HERE / 'frozen/candidates.json'
INPUT = lab.ACTION + ' 공통 함수 사실과 선언 위치는 ../input/functions.json에 있습니다. ' + (
    '먼저 공통 자료와 작업 사본을 조사해 주세요. 지금 설명할 수 있는 동작과 그 판단을 뒷받침하는 근거 위치, '
    '아직 설명하지 못한 점을 적어 주세요. 근거가 부족하면 살펴본 위치와 거기서 판단할 수 없었던 이유를 남겨 주세요. '
    '남은 질문이 없으면 그렇게 써도 됩니다. 조사 뒤 {"op":"checkpoint","text":"..."}로 기록하세요.')
QUESTION = '지금 다음으로 확인하고 싶은 판단이 있나요? 있다면 어떤 단서 때문에 어느 근거를 확인하려는지, 없다면 그대로 진행해 주세요.'
NEXT = QUESTION + ' 다음 검색 전에 {"op":"intent","text":"..."}로 짧게 답해 주세요.'
FINISH = '작업 사본을 자유롭게 재검토하고 동료에게 남길 첫 최종 기록과 근거 위치를 {"op":"submit","text":"..."}로 제출해 주세요.'
MORE = '출력에 나타난 관련 본문의 위치와 내용을 현재 판단 또는 설명하지 못한 점과 연결해 주세요. 필요하면 계속 조사하세요.'
IDS = ('writer-1', 'writer-2')
LIMIT = {'input_tokens': 500000, 'output_tokens': 8000}
KEYS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')


def read(path):
    return json.loads(path.read_bytes())


def now():
    return datetime.now(timezone.utc).isoformat()


def events(folder):
    return [read(f) for f in sorted(folder.glob('turn-*.json'))]


def body(path):
    return lab.digest(path.read_bytes())


def history(rows):
    entries = []
    for row in rows:
        entries.extend(row['messages'])
        entries.append(row['entry'])
    return entries


def packet(rows, messages):
    return lab.packet(lab.QUESTION, INPUT, history(rows) + messages)


def release(gates, arm):
    if not all(gates.get(w) for w in IDS):
        return []
    messages = []
    if arm == 'fca':
        messages.append({'message': CANDIDATES.read_text()})
    return messages + [{'message': NEXT}]


def usage(rows):
    return {k: sum((r['response']['usage'] or {}).get(k, 0) for r in rows) for k in KEYS}


def evidence(rows, attestation):
    """Human checks relevance and linkage. Pin both verbatim excerpts to the visible record."""
    if not attestation or not rows:
        return False
    n = attestation['turn']
    if not 1 <= n < len(rows):
        return False
    source = rows[n-1]['entry'].get('result', {}).get('output', '')
    note = rows[-1]['entry'].get('action', {})
    return bool(note.get('op') == 'checkpoint' and attestation['visible'].strip() and
                attestation['claim'].strip() and attestation['reason'].strip() and
                attestation['visible'] in source and attestation['claim'] in note['text'])


def mock():
    fake = [{'entry': {'result': {'output': '41  return source.enabled;'}}},
            {'entry': {'action': {'op': 'checkpoint', 'text': 'file:41 reads enabled'}}}]
    check = dict(turn=1, visible='return source.enabled;', claim='file:41 reads enabled', reason='same expression')
    assert not evidence(fake[1:], check) and evidence(fake, check)
    assert not evidence([{'entry': {'result': {'output': 'file.ts'}}}, fake[1]], check)
    assert not release({IDS[0]: True}, 'fca')
    pair = dict.fromkeys(IDS, True)
    assert release(pair, 'facts') == [{'message': NEXT}]
    assert release(pair, 'fca') == [{'message': CANDIDATES.read_text()}, {'message': NEXT}]
    assert len(read(CANDIDATES)) == 12
    return {'early': [], 'singleAccepted': [], 'facts': release(pair, 'facts'), 'fca': release(pair, 'fca')}


def prepare():
    for sub in ('mock-home', 'empty'):
        (WORK/sub).mkdir()
    cache = read(Path.home()/'.codex/models_cache.json')
    entry = next(m for m in cache['models'] if m['slug'] == lab.shipping.MODEL)
    save(WORK/'catalog.json', {'models': [{**entry, **lab.shipping.PRIOR['catalogOverrides']}]})
    (WORK/'system.txt').write_text(lab.shipping.SYSTEM)
    arms = ['facts', 'fca']
    secrets.SystemRandom().shuffle(arms)
    save(WORK/'assignment.json', {'salt': secrets.token_hex(24), 'arms': dict(zip(IDS, arms))})
    proof = mock()
    captures = {name: lab.validate_packet(packet([], msgs), WORK) for name, msgs in proof.items()}
    template = WORK/'template'
    lab.snapshot(SOURCE, template, lab.AUTHOR)
    for writer in IDS:
        folder = WORK/writer
        folder.mkdir()
        area = lab.workspace(template)
        (folder/'area').write_text(str(area))
        (area/'input').mkdir()
        shutil.copyfile(FACTS, area/'input/functions.json')
        assert not (area/'source'/lab.NOTE).exists()
        assert lab.shell(area, 'cat "'+str(WORK/'assignment.json')+'"', 5)['exit'] != 0
        assert not lab.git(area/'source', 'status', '--porcelain') and not lab.git(area/'source','remote')
        assert lab.git(area/'source','rev-list','--count','HEAD').strip() == b'1'
    save(HERE/'freeze.json', dict(at=now(), revision=lab.AUTHOR, model=lab.shipping.MODEL, effort='medium',
         cli=subprocess.check_output(['codex','--version'],text=True).strip(), system=lab.shipping.SYSTEM,
         first=INPUT, question=lab.QUESTION, next=NEXT, final=FINISH, material={f.name: body(f) for f in (FACTS,CANDIDATES)},
         mockPacketSha256=captures, assignmentSha256=body(WORK/'assignment.json'), collectorSha256=body(Path(__file__)),
         catalogSha256=body(WORK/'catalog.json'), tree=lab.git(template,'write-tree').decode().strip(),
         sessionLimits={**LIMIT,'seconds':720}, batchLimits={**{k:2*v for k,v in LIMIT.items()},'seconds':1440}))


def attested(writer):
    folder = WORK/writer
    path = folder/'gate.json'
    if not path.exists():
        return False
    rows = events(folder)
    gate = read(path)
    n = gate['checkpointTurn']
    return (gate['checkpointSha256'] == body(folder/'pre.md') and evidence(rows[:n], gate)
            and rows[n-1]['entry']['action']['text'].encode() == (folder/'pre.md').read_bytes())


def seal(folder, name, value):
    with (folder/name).open('xb') as stream:
        stream.write(value.encode())


def run(writer, stage):
    fixed = read(HERE/'freeze.json')
    assert fixed['collectorSha256'] == body(Path(__file__)) and fixed['catalogSha256'] == body(WORK/'catalog.json')
    assert fixed['assignmentSha256'] == body(WORK/'assignment.json') and (WORK/'system.txt').read_text()==lab.shipping.SYSTEM
    assert fixed['material'] == {f.name:body(f) for f in (FACTS,CANDIDATES)}
    folder = WORK/writer
    rows = events(folder)
    area = Path((folder/'area').read_text())
    if (folder/'stop.json').exists() or (folder/'final.md').exists():
        raise ValueError('already ended')
    if any((WORK/w/'stop.json').exists() and read(WORK/w/'stop.json')['hold'] for w in IDS):
        raise ValueError('comparison held')
    assert body(area/'input/functions.json')==body(FACTS) and list((area/'input').iterdir())==[area/'input/functions.json']
    if stage == 'pre':
        assert not (folder/'pre.md').exists()
        messages = []
        if rows:
            assert rows[-1]['status']=='proposed' and (folder/('rejected-'+str(len(rows))+'.json')).exists()
            messages = [{'message': MORE}]
    else:
        assert all(attested(w) for w in IDS) and not any(r['stage']=='post' for r in rows)
        messages = release({w:attested(w) for w in IDS}, read(WORK/'assignment.json')['arms'][writer])
    other = events(WORK/next(w for w in IDS if w!=writer))
    other_seconds = sum(r['seconds'] for r in other)
    already = sum(r['seconds'] for r in rows)
    started = time.monotonic()
    deadline = started + min(720-already, 1440-other_seconds-already)
    intent = False
    while True:
        before = usage(rows)
        combined = usage(other+rows)
        remaining = deadline-time.monotonic()
        limited = any(before[k]>=v or combined[k]>=2*v for k,v in LIMIT.items())
        if remaining<=0 or limited:
            save(folder/'stop.json', {'reason':'token-limit' if limited else 'time-limit','hold':False,'at':now()})
            return
        n = len(rows)+1
        data = packet(rows, messages)
        marker = dict(at=now(), n=n, stage=stage, sessionBefore=before, batchBefore=combined,
                      remainingSeconds=remaining, packetSha256=lab.digest(data))
        save(folder/f'request-{n:03}.json', marker)  # exclusive creation prevents repeating an interrupted invocation
        t = time.monotonic()
        result = lab.shipping.invoke(WORK, data, max(.001,deadline-time.monotonic()))
        u = result['usage']
        reason = None
        if not isinstance(u, dict) or not all(type(u.get(k)) is int and u[k]>=0 for k in KEYS):
            reason = 'missing-usage'
        elif set(result['serverModels'])-{lab.shipping.MODEL}:
            reason = 'model-mismatch'
        elif time.monotonic()>=deadline or result['timeout']:
            reason = 'time-limit'
        elif result['exitCode']:
            reason = 'provider-error'
        try:
            action = json.loads(result['answer'] or '')
        except ValueError:
            action = None
        op = action.get('op') if isinstance(action,dict) else None
        note = action.get('text') if isinstance(action,dict) else None
        item = {'action': action}
        status = 'continue'
        if reason:
            status = reason
        elif op=='shell' and (stage=='pre' or intent) and isinstance(action.get('command'),str):
            output = lab.shell(area, action['command'], max(.001,deadline-time.monotonic()))
            user = getpass.getuser()
            output['output'] = output['output'].replace(' '+user+'  wheel ', ' <local-user>  wheel ').replace(
                ' '+user+'  staff ', ' <local-user>  staff ').replace('/Users/'+user+'/', '/Users/<local-user>/')
            item['result'] = output
        elif isinstance(note,str) and note.strip() and stage=='pre' and op=='checkpoint':
            if any(r['entry'].get('result',{}).get('output','').strip() for r in rows):
                status = 'proposed'
            else:
                item['reply'] = MORE
        elif isinstance(note,str) and note.strip() and stage=='post' and op=='intent' and not intent:
            seal(folder,'intent.md',note)
            intent = True
            item['reply'] = FINISH
        elif isinstance(note,str) and note.strip() and stage=='post' and op=='submit' and intent:
            seal(folder,'final.md',note)
            status = 'submitted'
        else:
            item['reply'] = ('먼저 intent로 짧게 답해 주세요.' if stage=='post' and not intent
                             else '현재 단계에 안내된 JSON 동작을 사용해 주세요.')
        row = dict(**marker, messages=messages, response=result, entry=item, status=status,
                   ended=now(), seconds=time.monotonic()-t)
        save(folder/f'turn-{n:03}.json',row)
        rows.append(row)
        messages = []
        if reason:
            save(folder/'stop.json',dict(reason=reason,hold=reason in ('missing-usage','model-mismatch'),at=now()))
        if status!='continue':
            return


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['prepare','pre','post'])
    parser.add_argument('writer', nargs='?', choices=IDS)
    args=parser.parse_args()
    if args.operation=='prepare':
        prepare()
    else:
        run(args.writer,args.operation)
