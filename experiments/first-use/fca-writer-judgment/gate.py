"""Record the reviewer's evidence judgment from stdin before either writer receives a disclosure."""
import argparse
import json
import sys

import trial as t


def accept(writer, attestation):
    folder = t.WORK / writer
    rows = t.events(folder)
    if not rows or rows[-1]['status'] != 'proposed' or not t.evidence(rows, attestation):
        raise ValueError('A proposed checkpoint and both verbatim, reviewed excerpts are required')
    t.seal(folder, 'pre.md', rows[-1]['entry']['action']['text'])
    last = next(row for row in reversed(rows) if 'result' in row['entry'])
    t.save(folder/'gate.json', dict(
        **attestation, at=t.now(), checkpointTurn=len(rows), checkpointSha256=t.body(folder/'pre.md'),
        lastOutputTurn=last['n'], lastOutputSha256=t.lab.digest(last['entry']['result']['output'].encode())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('writer', choices=t.IDS)
    args = parser.parse_args()
    accept(args.writer, json.load(sys.stdin))
