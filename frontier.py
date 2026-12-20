"""Try every 96-slot split, using the original allocator as the oracle."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from rescue import compare, render


def splits(folder):
    with TemporaryDirectory() as d:
        path = Path(d)/'splits.csv'
        with path.open('x', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['offer','PART001','PART004','expires','priority'])
            for canes in range(97):
                writer.writerow([f'MIX_{canes:02}', canes, 96-canes, '2027-01-05', 'compare'])
        return compare(folder, path)


if __name__ == '__main__':
    rows = splits('data')
    assert len(rows) == 97
    for label, subset in [('Free to reassign', rows),
                          ('Keep every promise', [r for r in rows if not r['lost']])]:
        if subset:
            print(label, [(r['PART001'], r['PART004'], r['net'], len(r['lost']))
                          for r in subset if r['net'] == subset[0]['net']])
    html = render(rows).replace('Six hypothetical', 'All 97 hypothetical').replace(
        'BOUNDARY tests the 21-day exclusion.', 'All loads expire one day beyond the cutoff.')
    with Path('run/frontier.html').open('x', encoding='utf-8') as f:
        f.write(html)
