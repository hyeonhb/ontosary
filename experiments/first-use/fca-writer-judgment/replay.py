"""Rebuild every public packet, check the disclosure order and sum turn receipts offline."""
from datetime import datetime
import json

import trial as t

DATA = t.HERE / 'evidence'


def interval(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def replay():
    fixed = t.read(t.HERE / 'freeze.json')
    assert fixed['collectorSha256'] == t.body(t.HERE / 'trial.py')
    assert fixed['material'] == {f.name: t.body(f) for f in (t.FACTS, t.CANDIDATES)}
    for name, msgs in t.mock().items():
        assert t.lab.digest(t.packet([], msgs)) == fixed['mockPacketSha256'][name]
    assert t.body(DATA/'assignment.json') == fixed['assignmentSha256']
    arms = t.read(DATA/'assignment.json')['arms']
    assert sorted(arms.values()) == ['facts', 'fca'] and set(arms) == set(t.IDS)
    gates = {}
    timelines = {}
    for writer in t.IDS:
        folder = DATA/writer
        timelines[writer] = [json.loads(line) for line in (folder/'trace.jsonl').read_bytes().splitlines()]
        if (folder/'gate.json').exists():
            gate = t.read(folder/'gate.json')
            pre = timelines[writer][:gate['checkpointTurn']]
            assert t.evidence(pre, gate) and pre[-1]['status'] == 'proposed'
            assert pre[-1]['entry']['action']['text'].encode() == (folder/'pre.md').read_bytes()
            assert gate['checkpointSha256'] == t.body(folder/'pre.md')
            last = next(r for r in reversed(pre) if 'result' in r['entry'])
            assert gate['lastOutputTurn'] == last['n']
            assert gate['lastOutputSha256'] == t.lab.digest(last['entry']['result']['output'].encode())
            assert gate['at'] >= pre[-1]['ended']
            gates[writer] = gate
    ordered = sorted([(row['at'], writer, row) for writer, rows in timelines.items() for row in rows])
    batch, total_seconds = [], 0
    visited = {w: [] for w in t.IDS}
    intents, submissions, disclosures = set(), set(), set()
    for start, writer, row in ordered:
        rows = visited[writer]
        assert writer not in submissions
        assert row['n'] == len(rows)+1 and row['sessionBefore'] == t.usage(rows)
        assert row['batchBefore'] == t.usage(batch)
        assert all(row['sessionBefore'][k]<v and row['batchBefore'][k]<2*v for k,v in t.LIMIT.items())
        active = sum(r['seconds'] for r in rows)
        assert 0 < row['remainingSeconds'] <= min(720-active,1440-total_seconds)+.01
        assert row['seconds'] >= 0 and interval(start,row['ended']) >= row['seconds']-.02
        if batch:
            assert start >= batch[-1]['ended']
        if row['stage'] == 'pre':
            assert writer not in disclosures
            expected = [] if not rows or rows[-1]['status']!='proposed' else [{'message':t.MORE}]
        else:
            assert row['stage'] == 'post' and len(gates)==2
            assert all(g['at']<=start for g in gates.values())
            expected = [] if writer in disclosures else t.release(gates,arms[writer])
            disclosures.add(writer)
        assert row['messages'] == expected
        data = t.packet(rows, expected)
        assert row['packetSha256'] == t.lab.digest(data)
        if row['stage']=='pre' or arms[writer]=='facts':
            assert all(c['id'].encode() not in data for c in t.read(t.CANDIDATES))
        item, response = row['entry'], row['response']
        try:
            parsed = json.loads(response['answer'] or '')
        except ValueError:
            parsed = None
        assert parsed == item['action']
        op = parsed.get('op') if isinstance(parsed,dict) else None
        if row['status'] in ('continue','proposed','submitted'):
            assert response['exitCode']==0 and not response['timeout']
            assert set(response['serverModels']) <= {fixed['model']}
            u = response['usage']
            assert all(type(u.get(k)) is int and u[k]>=0 for k in t.KEYS)
            assert u['cached_input_tokens']<=u['input_tokens'] and u['reasoning_output_tokens']<=u['output_tokens']
        if 'result' in item:
            assert op=='shell' and (row['stage']=='pre' or writer in intents)
        if row['status']=='proposed':
            assert row['stage']=='pre' and op=='checkpoint'
        if item.get('reply')==t.FINISH:
            assert writer in disclosures and writer not in intents and op=='intent'
            assert parsed['text'].encode()==(DATA/writer/'intent.md').read_bytes()
            intents.add(writer)
        if row['status']=='submitted':
            assert writer in intents and op=='submit' and row is timelines[writer][-1]
            assert parsed['text'].encode()==(DATA/writer/'final.md').read_bytes()
            submissions.add(writer)
        if response['usage'] is None:
            assert row['status']=='missing-usage' and row is ordered[-1][2]
        rows.append(row)
        batch.append(row)
        total_seconds += row['seconds']
    result = {}
    for writer, rows in timelines.items():
        folder = DATA/writer
        assert (folder/'final.md').exists()==(writer in submissions)
        assert (folder/'intent.md').exists()==(writer in intents)
        post = [r for r in rows if r['stage']=='post']
        pre = [r for r in rows if r['stage']=='pre']
        gap = interval(pre[-1]['ended'],post[0]['at']) if post else None
        peer = sum(r['seconds'] for _,w,r in ordered if w!=writer and post and
                   pre[-1]['ended']<=r['at']<post[0]['at'])
        stop = 'submitted' if writer in submissions else (
            t.read(folder/'stop.json')['reason'] if (folder/'stop.json').exists() else 'pair-stopped')
        result[writer] = dict(arm=arms[writer], reason=stop, turns=len(rows), preTurns=len(pre),
            shells=sum('result' in r['entry'] for r in rows), usage=t.usage(rows),
            seconds=round(sum(r['seconds'] for r in rows),3),
            phaseWallSeconds=round(sum(interval(stage[0]['at'],stage[-1]['ended'])
                                       for stage in (pre,post) if stage),3),
            gapSeconds=round(gap,3) if gap is not None else None, peerActiveDuringGap=round(peer,3),
            clippedAt=[r['n'] for r in rows if r['entry'].get('result',{}).get('bytes',0)>20000],
            models=sorted({m for r in rows for m in r['response']['serverModels']}),
            unidentifiedModels=sum(not r['response']['serverModels'] for r in rows),
            seals={f.stem:t.body(f) for f in sorted(folder.glob('*.md'))})
    result['batch'] = dict(turns=len(batch),usage=t.usage(batch),seconds=round(total_seconds,3))
    return result


if __name__=='__main__':
    print(json.dumps(replay(),ensure_ascii=False,indent=2))
