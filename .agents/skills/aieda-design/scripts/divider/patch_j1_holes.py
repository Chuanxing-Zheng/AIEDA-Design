"""仅修订指定分压器工程副本中 J1 内嵌封装的三个圆孔。"""
import argparse
import json
import os
from pathlib import Path
import tempfile

from check_layout_geometry import documents, values, MIL_MM, J1_REFERENCE


def patch_text(text, docs, diameter):
    boards = [r for h,r in docs if h['docType'] == 'PCB']
    if len(boards) != 1:
        raise ValueError('expected one PCB')
    board = boards[0]
    attrs = {}
    for a in values(board, 'ATTR'):
        attrs.setdefault(a.get('parentId'), {})[a.get('key')] = a.get('value')
    components = [(uid, attrs.get(uid, {})) for (kind, uid) in board if kind == 'COMPONENT']
    matches = [(uid, a) for uid,a in components if a.get('Designator') == 'J1']
    if len(matches) != 1:
        raise ValueError('expected one J1')
    fp = matches[0][1].get('Footprint')
    if not fp or sum(a.get('Footprint') == fp for _,a in components) != 1:
        raise ValueError('shared or missing footprint')
    device = matches[0][1].get('Device')
    devices = [r for h,r in docs if h['docType'] == 'DEVICE' and h['uuid'] == device]
    meta = devices[0].get(('META','META'), {}) if len(devices) == 1 else {}
    if meta.get('attributes', {}).get('Supplier Part') != 'C56435377':
        raise ValueError('unexpected J1 supplier part')
    footprints = [r for h,r in docs if h['docType'] == 'FOOTPRINT' and h['uuid'] == fp]
    if len(footprints) != 1 or {p.get('num') for p in values(footprints[0], 'PAD')} != {'1','2','3'}:
        raise ValueError('unexpected J1 footprint')
    pads = values(footprints[0], 'PAD')
    if len(pads) != 3 or any(not p.get('plated') or (p.get('hole') or {}).get('holeType') != 'ROUND'
            or abs(p['hole']['width']*MIL_MM-1.0) > 0.0001
            or abs(p['hole']['height']*MIL_MM-1.0) > 0.0001 for p in pads):
        raise ValueError('expected three 1.00 mm plated round holes')
    out, current, count = [], None, 0
    for line in text.splitlines(keepends=True):
        if not line.strip():
            out.append(line)
            continue
        header, raw = line.split('||', 1)
        kind = json.loads(header)['type']
        if kind == 'DOCHEAD':
            current = json.loads(raw.rstrip('|\r\n'))['uuid']
        if current == fp and kind == 'PAD':
            pad = json.loads(raw.rstrip('|\r\n'))
            pad['hole']['width'] = pad['hole']['height'] = round(diameter/MIL_MM, 6)
            ending = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
            line = header + '||' + json.dumps(pad, ensure_ascii=False, separators=(',', ':')) + '|' + ending
            count += 1
        out.append(line)
    if count != 3:
        raise ValueError('unexpected number of modified records')
    return ''.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pcb', required=True, type=Path)
    parser.add_argument('--backup', required=True, type=Path, help='新建备份文件路径')
    args = parser.parse_args()
    original = args.pcb.read_bytes()
    text = original.decode('utf8')
    reference = json.loads(J1_REFERENCE.read_text(encoding='utf8'))
    changed = patch_text(text, documents(args.pcb), reference['recommended_hole_mm'])
    with args.backup.open('xb') as f:
        f.write(original)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=args.pcb.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(changed.encode('utf8'))
        os.replace(temp, args.pcb)
    finally:
        if temp and temp.exists():
            temp.unlink()
    print(json.dumps({'modified_pads': 3, 'hole_mm': reference['recommended_hole_mm']}))


if __name__ == '__main__':
    main()
