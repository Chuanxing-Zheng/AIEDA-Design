"""核对分压器导出的 Gerber、BOM 和贴装表。"""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_bom import check, rows


def validate(directory, top, bottom):
    directory = Path(directory)
    bom = directory/'divider-BOM.xlsx'
    placement = directory/'divider-PickPlace.xlsx'
    gerber = directory/'divider-Gerber.zip'
    errors = check(bom, placement, 'R1', top) + check(bom, placement, 'R2', bottom)
    bom_refs = {r for row in rows(bom) for r in re.split(r'[,;\s]+', str(row.get('Designator') or '').strip()) if r}
    place_refs = {str(row.get('Designator') or '').strip() for row in rows(placement)} - {''}
    if bom_refs != {'R1', 'R2'} or place_refs != {'R1', 'R2'}:
        errors.append('unexpected designators')
    with zipfile.ZipFile(gerber) as z:
        if z.testzip() is not None:
            errors.append('Gerber CRC')
        names = [i.filename.upper() for i in z.infolist() if i.file_size > 0]
        for suffix in ('.GTL', '.GBL', '.GKO'):
            if not any(n.endswith(suffix) for n in names):
                errors.append('missing Gerber ' + suffix)
    return {'pass': not errors, 'errors': errors, 'designators': sorted(bom_refs)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('directory', 'top', 'bottom'):
        p.add_argument('--'+key, required=True)
    a = p.parse_args()
    result = validate(a.directory, a.top, a.bottom)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
