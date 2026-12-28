"""Extract a path-free report from a successful local demo run."""
import argparse
import json
from pathlib import Path
import re


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    root = Path(a.run)

    def value(path):
        obj = json.loads(path.read_text(encoding='utf-8-sig'))
        if not obj.get('ok'):
            raise ValueError('回执未成功')
        return obj['value']

    doctor = value(root / 'receipts/doctor.stdout')
    source = value(root / 'receipts/verify-invoke.stdout')
    revision = value(root / 'revision/receipts/revise.stdout')
    reopened = value(root / 'revision/receipts/verify-export.stdout')
    bom = json.loads((root / 'revision/receipts/bom-check.json').read_text(encoding='utf-8-sig'))
    files = root / 'revision/project/manufacturing/aieda-revision'
    names = ['revision-Gerber.zip', 'revision-BOM.xlsx', 'revision-PickPlace.xlsx']
    if not (doctor.get('versionMatch') and source.get('netlistVerified') and source.get('drc') == 0
            and source.get('rats') == 0 and revision.get('geometryUnchanged')
            and revision.get('networksUnchanged') and reopened.get('reopened')
            and reopened.get('drc') == 0 and reopened.get('rats') == 0 and bom.get('pass')
            and all((files / n).is_file() and (files / n).stat().st_size > 0 for n in names)):
        raise ValueError('验证证据不完整')
    version = re.match(r'\d+\.\d+\.\d+', doctor['bridgeVersion'])
    report = {'eda_version': version.group() if version else 'unknown',
              'source_netlist_verified': True, 'source_drc': 0, 'source_rats': 0,
              'revision': {k: revision[k] for k in ('ref', 'old', 'newPart', 'geometryUnchanged', 'networksUnchanged')},
              'reopened': True, 'reopened_drc': 0, 'reopened_rats': 0,
              'bom_placement_check': True, 'exports': names}
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
