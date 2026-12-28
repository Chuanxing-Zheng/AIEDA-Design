"""检查本生成器支持的顶层零旋转矩形库外形。"""
import argparse
import json
import math
from pathlib import Path

MIL_MM = 0.0254
J1_REFERENCE = Path(__file__).resolve().parents[2]/'references/j1-mechanical.json'


def connector_review(pads, size):
    """Compare nominal library geometry with the identified drawing."""
    ref = json.loads(J1_REFERENCE.read_text(encoding='utf8'))
    measurements = []
    for p in pads:
        hole, pad = p.get('hole') or {}, p.get('defaultPad') or {}
        if (not p.get('plated') or hole.get('holeType') != 'ROUND'
                or pad.get('padType') not in ('RECT', 'ELLIPSE')
                or p.get('specialPad') or p.get('padOffsetX') != 0
                or p.get('padOffsetY') != 0):
            raise ValueError('J1 unsupported or non-plated pad')
        hw, hh = hole['width']*MIL_MM, hole['height']*MIL_MM
        pw, ph = pad['width']*MIL_MM, pad['height']*MIL_MM
        if abs(hw-hh) > 0.0001 or min(pw, ph) <= hw:
            raise ValueError('J1 invalid hole or nominal annulus')
        measurements.append({'pin': p['num'], 'hole_mm': round(hw, 4),
            'pad_mm': [round(pw, 4), round(ph, 4)],
            'min_annulus_mm': round((min(pw, ph)-hw)/2, 4)})
    body_match = all(abs(a-b) <= t for a,b,t in zip(
        size, ref['body_nominal_mm'], ref['body_tolerance_mm']))
    hole_match = all(abs(p['hole_mm']-ref['recommended_hole_mm']) <= 0.0001
                     for p in measurements)
    return {'drawing_source': ref['source'], 'body_within_drawing_range': body_match,
            'recommended_hole_mm': ref['recommended_hole_mm'],
            'holes_match_recommendation': hole_match, 'pads': measurements,
            'review_required': True,
            'open_items': (['Library hole differs from drawing recommendation.']
                           if not hole_match else []) +
                          (['Library body differs from drawing range.']
                           if not body_match else []) +
                          ['Confirm finished hole tolerance, mating direction and assembly clearance.']}


def documents(path):
    docs = []
    for line in Path(path).read_text(encoding='utf8').splitlines():
        if not line.strip():
            continue
        h, raw = line.split('||', 1)
        h = json.loads(h)
        raw = raw.rstrip('|')
        if h['type'] == 'DOCHEAD':
            docs.append((json.loads(raw), {}))
        else:
            if not docs:
                raise ValueError('record before document')
            key = (h['type'], h.get('id'))
            if raw:
                docs[-1][1][key] = json.loads(raw)
            else:
                docs[-1][1].pop(key, None)
    return docs


def rectangle(path):
    if len(path) != 11 or path[2] != 'L':
        raise ValueError('only closed four-corner polygons are supported')
    pts = [(path[0], path[1])] + list(zip(path[3::2], path[4::2]))
    if pts[0] != pts[-1] or len(set(pts[:-1])) != 4:
        raise ValueError('invalid rectangle closure')
    xs, ys = zip(*pts)
    box = (min(xs), min(ys), max(xs), max(ys))
    x0, y0, x1, y1 = box
    if x0 == x1 or y0 == y1 or set(pts[:-1]) != {(x0,y0),(x0,y1),(x1,y0),(x1,y1)}:
        raise ValueError('nonrectangular polygon')
    if any(a[0] != b[0] and a[1] != b[1] for a,b in zip(pts,pts[1:])):
        raise ValueError('diagonal rectangle edge')
    return box


def values(rows, kind):
    return [v for (t, _), v in rows.items() if t == kind]


def shape(rows, layer):
    shapes = [v for (t, _), v in rows.items()
              if t in ('POLY','RECT','FILL','LINE','ELLIPSE') and v.get('layerId') == layer]
    if len(shapes) != 1 or 'path' not in shapes[0]:
        raise ValueError(f'expected one polygon on layer {layer}')
    return rectangle(shapes[0]['path'])


def check(path):
    docs = documents(path)
    boards = [r for h,r in docs if h['docType'] == 'PCB']
    if len(boards) != 1:
        raise ValueError('expected one PCB')
    board = boards[0]
    footprints = {h['uuid']: r for h,r in docs if h['docType'] == 'FOOTPRINT'}
    boundary = shape(board, 11)
    attrs = {}
    for v in values(board, 'ATTR'):
        attrs.setdefault(v.get('parentId'), {})[v.get('key')] = v.get('value')
    boxes = {}
    details = {}
    errors = []
    for (kind, uid), c in board.items():
        if kind != 'COMPONENT':
            continue
        a = attrs.get(uid, {})
        ref, fp = a.get('Designator'), a.get('Footprint')
        if not ref or ref in boxes or fp not in footprints:
            raise ValueError('missing or duplicate component identity')
        if c.get('layerId') != 1 or c.get('angle') != 0:
            raise ValueError('only top-side zero-angle components are supported')
        local = shape(footprints[fp], 48)
        x, y = c['x'], c['y']
        box = (local[0]+x, local[1]+y, local[2]+x, local[3]+y)
        boxes[ref] = box
        edge = min(box[0]-boundary[0], box[1]-boundary[1],
                   boundary[2]-box[2], boundary[3]-box[3])
        if edge <= 0:
            errors.append(f'{ref} outside or touching board edge')
        details[ref] = {'size_mm': [round((box[2]-box[0])*MIL_MM, 4),
                                    round((box[3]-box[1])*MIL_MM, 4)],
                        'edge_mm': round(edge*MIL_MM, 4)}
        if ref == 'J1':
            pads = {p['num']: p for p in values(footprints[fp], 'PAD')}
            if set(pads) != {'1','2','3'}:
                errors.append('J1 pad numbers')
            else:
                p = [pads[str(i)] for i in (1,2,3)]
                pitch = [(p[i+1]['centerX']-p[i]['centerX'])*MIL_MM for i in (0,1)]
                if any(abs(d-2.54) > 0.01 for d in pitch) or len({v['centerY'] for v in p}) != 1:
                    errors.append('J1 pitch or ordering')
                if p[0]['defaultPad']['padType'] != 'RECT':
                    errors.append('J1 pin 1 pad marker')
                details[ref]['pitch_mm'] = [round(d, 4) for d in pitch]
                details[ref]['mechanical_review'] = connector_review(p, details[ref]['size_mm'])
    if set(boxes) != {'J1','R1','R2'}:
        errors.append('unexpected component set')
    gaps = {}
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        for b in refs[i+1:]:
            u,v = boxes[a], boxes[b]
            dx = max(u[0]-v[2], v[0]-u[2], 0)
            dy = max(u[1]-v[3], v[1]-u[3], 0)
            gap = math.hypot(dx,dy)
            gaps[a+'-'+b] = round(gap*MIL_MM, 4)
            if gap == 0:
                errors.append(f'{a}-{b} overlap or touch')
    return {'pass': not errors, 'errors': errors, 'source': 'embedded component shape layer 48',
            'components': details, 'gaps_mm': gaps,
            'mechanical_courtyard_verified': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pcb', required=True)
    a = p.parse_args()
    try:
        result = check(a.pcb)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        result = {'pass': False, 'errors': [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
