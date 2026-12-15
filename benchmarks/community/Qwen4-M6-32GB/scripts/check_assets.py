#!/usr/bin/env python3
"""Optional local asset check. This can read tens of GB; not part of the timed path."""
import argparse, csv, hashlib
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('stack',choices=('mirai','splash','both'));a=p.parse_args();base=a.root.resolve(strict=True)
    with (Path(__file__).resolve().parents[1]/'data/artifacts.csv').open(encoding='utf-8',newline='')as f:
        for r in csv.DictReader(f):
            name=r['relative_file'];is_mirai=name.startswith(('downloads/mirai-','models/mirai-m/'))
            if a.stack=='mirai' and not is_mirai:continue
            if a.stack=='splash' and is_mirai and not name.endswith('/tokenizer.json'):continue
            path=base/name
            if path.resolve()!=path or not path.is_file() or path.stat().st_size!=int(r['bytes']):raise SystemExit('missing, wrong size or redirected: '+name)
            h=hashlib.sha256()
            with path.open('rb')as g:
                for chunk in iter(lambda:g.read(4*1024*1024),b''):h.update(chunk)
            if h.hexdigest()!=r['sha256']:raise SystemExit('digest mismatch: '+name)
            print('verified',name)
if __name__=='__main__':main()
