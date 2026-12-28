"""用原创合成表格演示同版通过、混版拒绝和封装不一致。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from openpyxl import Workbook

CHECKER = Path(__file__).resolve().parents[1] / '.agents/skills/aieda-design/scripts/check_bom.py'


def workbook(path, rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    book.save(path)
    book.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, help='尚不存在的输出目录')
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        parser.error('输出目录已存在，请指定新目录')
    out.mkdir(parents=True)
    bh = ['Designator', 'Supplier Part', 'Manufacturer Part', 'Footprint']
    ph = ['Designator', 'Device', 'Footprint']
    workbook(out / 'new-bom.xlsx', [bh, ['R1', 'DEMO-B', 'TEST-10K-B', 'R0603'],
                                    ['R2', 'DEMO-A', 'TEST-10K-A', 'R0603']])
    workbook(out / 'old-bom.xlsx', [bh, ['R1,R2', 'DEMO-A', 'TEST-10K-A', 'R0603']])
    workbook(out / 'new-placement.xlsx', [ph, ['R1', 'TEST-10K-B_DEMO-B', 'R0603'],
                                          ['R2', 'TEST-10K-A', 'R0603']])
    workbook(out / 'wrong-footprint.xlsx', [ph, ['R1', 'TEST-10K-B_DEMO-B', 'R0805'],
                                           ['R2', 'TEST-10K-A', 'R0603']])
    cases = [('same_revision', 'new-bom.xlsx', 'new-placement.xlsx', 0),
             ('stale_bom', 'old-bom.xlsx', 'new-placement.xlsx', 1),
             ('wrong_footprint', 'new-bom.xlsx', 'wrong-footprint.xlsx', 1)]
    results = {}
    for name, bom, placement, expected in cases:
        run = subprocess.run([sys.executable, '-B', str(CHECKER), '--bom', str(out / bom),
                              '--placement', str(out / placement), '--ref', 'R1', '--part', 'DEMO-B'],
                             capture_output=True, encoding='utf8', errors='replace', timeout=60)
        try:
            detail = json.loads(run.stdout)
        except json.JSONDecodeError:
            detail = {'error': run.stderr or run.stdout}
        results[name] = {'expected_exit': expected, 'actual_exit': run.returncode,
                         'matches_expectation': run.returncode == expected and
                         detail.get('pass') is (expected == 0), 'detail': detail}
    report = {'scope': 'synthetic BOM validation only; no EDA session', 'cases': results,
              'passed': all(r['matches_expectation'] for r in results.values())}
    (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
