"""核对分压器导出的 Gerber、BOM 和贴装表。"""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_bom import check, rows


def validate(directory, top, bottom, header=None, header_hole_mm=None):
    directory = Path(directory)
    bom = directory/'divider-BOM.xlsx'
    placement = directory/'divider-PickPlace.xlsx'
    gerber = directory/'divider-Gerber.zip'
    errors = check(bom, placement, 'R1', top) + check(bom, placement, 'R2', bottom)
    if header:
        errors += check(bom, placement, 'J1', header)
    bom_refs = {r for row in rows(bom) for r in re.split(r'[,;\s]+', str(row.get('Designator') or '').strip()) if r}
    place_refs = {str(row.get('Designator') or '').strip() for row in rows(placement)} - {''}
    expected = {'R1', 'R2'} | ({'J1'} if header else set())
    if bom_refs != expected or place_refs != expected:
        errors.append('unexpected designators')
    drill_holes = 0
    drill_sizes = []
    with zipfile.ZipFile(gerber) as z:
        if z.testzip() is not None:
            errors.append('Gerber CRC')
        names = [i.filename.upper() for i in z.infolist() if i.file_size > 0]
        for suffix in ('.GTL', '.GBL', '.GKO'):
            if not any(n.endswith(suffix) for n in names):
                errors.append('missing Gerber ' + suffix)
        if header:
            for item in z.infolist():
                name = Path(item.filename).name.upper()
                if re.search(r'(?:^|_)PTH(?:_|\.)', name) and name.endswith('.DRL'):
                    data = z.read(item).decode('ascii', errors='replace')
                    tools, active = {}, None
                    metric = bool(re.search(r'(?m)^METRIC(?:,|\s|$)', data))
                    for line in data.splitlines():
                        definition = re.fullmatch(r'T(\d+)C([\d.]+)', line.strip())
                        selection = re.fullmatch(r'T(\d+)', line.strip())
                        if definition:
                            tools[definition[1]] = float(definition[2])
                        elif selection:
                            active = selection[1]
                        elif re.match(r'^X[-+0-9.]+Y[-+0-9.]+', line.strip()):
                            drill_holes += 1
                            drill_sizes.append(tools.get(active) if metric else None)
            if drill_holes < 3:
                errors.append('missing or incomplete plated drill')
            if header_hole_mm is not None and (len(drill_sizes) != 3 or any(
                    d is None or abs(d-header_hole_mm) > 0.0001 for d in drill_sizes)):
                errors.append('plated drill diameter mismatch')
        elif header_hole_mm is not None:
            errors.append('header required for hole check')
    result = {'pass': not errors, 'errors': errors, 'designators': sorted(bom_refs)}
    if header:
        result['plated_drill_holes'] = drill_holes
        if header_hole_mm is not None:
            result['plated_drill_sizes_mm'] = sorted({d for d in drill_sizes if d is not None})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('directory', 'top', 'bottom'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--header')
    p.add_argument('--header-hole-mm', type=float)
    a = p.parse_args()
    result = validate(a.directory, a.top, a.bottom, a.header, a.header_hole_mm)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
