"""Export aggregate counts only. Run after prepare.py in a clean checkout."""
import json
from pathlib import Path
from allocation import plan
from rescue import accepted
from frontier import splits

base = len(accepted(plan('data')))
rows = sorted(splits('data'), key=lambda r: int(r['PART001']))
assert base == 126 and [int(r['PART001']) for r in rows] == list(range(97))
counts = [[len(r['gained']), len(r['lost'])] for r in rows]
assert max(g-l for g,l in counts) == 42 and counts[5] == counts[6] == [42,0]
html = Path('truck.template.html').read_text().replace('COUNTS_HERE', json.dumps(counts))
Path('docs').mkdir(exist_ok=True)
with Path('docs/index.html').open('x', encoding='utf-8') as f:
    f.write(html)
