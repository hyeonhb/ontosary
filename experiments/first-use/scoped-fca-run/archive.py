"""Publish completed trial evidence, removing the local account name from shell displays."""
import argparse
from copy import deepcopy
import getpass
import json
from pathlib import Path
import shutil
from run import SCREENS, read, p


def archive(work, dest):
    dest.mkdir(parents=True,exist_ok=False)
    for name in ('assignment.json','followup.json'):
        shutil.copyfile(work/name,dest/name)
    account=getpass.getuser()
    for directory in sorted((work/'sessions').iterdir()):
        folder=dest/directory.name
        folder.mkdir()
        for name in ('initial.json','seal.json','first.md','first.patch','checkpoint.md'):
            if (directory/name).is_file():
                shutil.copyfile(directory/name,folder/name)
        screen=SCREENS['patch' if directory.name=='patch' else 'writer']
        original=[]
        public=[]
        with (folder/'trace.jsonl').open('x') as stream:
            for marker in sorted(directory.glob('*-request.json')):
                req=read(marker)
                r=read(marker.with_name(marker.name.replace('-request','')))
                assert req['packetSha256']==p.digest(p.packet(*screen,original))
                row={'request':req,'response':r}
                public_hash=p.digest(p.packet(*screen,public))
                if public_hash!=req['packetSha256']:
                    row['publicPacketSha256']=public_hash
                if 'entry' in r:
                    original.append(deepcopy(r['entry']))
                    result=r['entry'].get('result')
                    if result:
                        body=result['output']
                        clean=body.replace(' '+account+'  wheel ', ' <local-user>  wheel ')
                        clean=clean.replace(' '+account+'  staff ', ' <local-user>  staff ')
                        clean=clean.replace('/Users/'+account+'/', '/Users/<local-user>/')
                        if clean!=body:
                            row['originalOutputSha256']=p.digest(body.encode())
                            result['output']=clean
                    public.append(r['entry'])
                stream.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('new_output',type=Path)
    args=parser.parse_args()
    archive(args.work,args.new_output)
