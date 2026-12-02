"""Research only: find ambiguous filter paths in the model.  Power BI rejects (or silently deactivates)
a relationship when two active paths link the same pair of tables.  Edges run from the one side to the many
side (the direction a filter travels); a both-directions relationship adds the reverse edge.
Usage: python check_paths.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_spec import REL, TABLES

edges = {}
for ft, fc, tt, tc, active, flow in REL:
    if not active:
        continue
    edges.setdefault(tt, []).append((ft, f'{tt}->{ft}'))
    if flow == 'both':
        edges.setdefault(ft, []).append((tt, f'{ft}->{tt}'))

def paths(src, dst, seen=()):
    if src == dst:
        yield [dst]
        return
    for nxt, _ in edges.get(src, []):
        if nxt not in seen:
            for p in paths(nxt, dst, seen + (src,)):
                yield [src] + p

nodes = sorted({t['name'] for t in TABLES})
bad = 0
for a in nodes:
    for b in nodes:
        if a == b:
            continue
        ps = list(paths(a, b))
        if len(ps) > 1:
            bad += 1
            print(f'AMBIGUOUS {a} -> {b}:')
            for p in ps:
                print('    ' + ' > '.join(p))
print('ambiguous pairs:', bad)
