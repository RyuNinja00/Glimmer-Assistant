"""Repeatable warm project search timing. Compare two checkouts with --tree and --compare."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time
from unittest.mock import patch


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out',type=Path)
    parser.add_argument('--compare',type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.tree.resolve()/'outputs/Glimmer-Studio'))
    import workshop as w
    import project_rag as rag
    rows=[]
    queries=['carton_length_322_16','charge by weight','widht allowance','load_width','zone 75']
    with tempfile.TemporaryDirectory() as tmp, patch.object(w,'BOX',Path(tmp).resolve()/'Inbox'), \
            patch.object(w,'OUT',Path(tmp).resolve()/'Results'), \
            patch.object(rag.EMBEDDER,'resolve_target',return_value={'ready':False}):
        root=w.BOX/'Warehouse'
        root.mkdir(parents=True)
        w.OUT.mkdir()
        for i in range(350):
            (root/f'zone_{i}.py').write_bytes(''.join(
                f'def carton_length_{i}_{j}(weight, load_width):\n    """Charge by weight in zone {i} with allowance {j}."""\n    return weight * {j} + load_width\n'
                for j in range(25)).encode())
        for query in ['warm up',*queries]:
            start=time.perf_counter()
            r=rag.search(w,folder='Inbox/Warehouse',query=query,mode='hybrid',include_docs=False,include_memory=False)
            seconds=round(time.perf_counter()-start,3)
            assert r['index_stats']['chunks_total']==8750
            rows.append(dict(query=query,seconds=seconds,results=r['results'],related=r['related_files']))
            print(query, seconds, flush=True)
    if args.out:
        args.out.write_text(json.dumps(rows),encoding='utf8')
    if args.compare:
        previous=json.loads(args.compare.read_bytes())
        assert len(previous)==len(rows)
        for a,b in zip(previous,rows):
            assert all(a[k]==b[k] for k in ('query','results','related')),b['query']
        print('Identical results, citations, signals, scores and related files')
    print('Median seconds',statistics.median(r['seconds'] for r in rows[1:]))


if __name__=='__main__':
    main()
