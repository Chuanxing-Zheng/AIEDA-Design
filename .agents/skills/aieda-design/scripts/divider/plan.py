"""在已确认的器件目录内选择满足直流分压约束的电阻。"""
import argparse
import itertools
import json
import math
from pathlib import Path
import re

SPECS = ('Value', 'Tolerance', 'Power(Watts)', 'Voltage-Supply(Max)', 'Supplier Footprint')


def positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(name + ' 须为有限正数')
    return float(value)


def parse(pattern, value, name):
    m = re.fullmatch(pattern, value) if isinstance(value, str) else None
    if not m:
        raise ValueError(name + ' 格式不支持')
    return m


def catalog_entry(row):
    part, specs = row['part'], row['specs']
    parse(r'C[0-9]+', part, '料号')
    if set(specs) != set(SPECS) or specs['Supplier Footprint'] != '0603':
        raise ValueError('仅支持填写完整规格的 0603 电阻')
    v = parse(r'([0-9]+(?:\.[0-9]+)?)([kM]?)Ω', specs['Value'], '阻值')
    resistance = float(v[1]) * {'': 1, 'k': 1000, 'M': 1000000}[v[2]]
    tolerance = float(parse(r'±([0-9]+(?:\.[0-9]+)?)%', specs['Tolerance'], '容差')[1]) / 100
    p = parse(r'([0-9]+(?:\.[0-9]+)?)(m?)W', specs['Power(Watts)'], '功率')
    power = float(p[1]) * (0.001 if p[2] else 1)
    voltage = float(parse(r'([0-9]+(?:\.[0-9]+)?)V', specs['Voltage-Supply(Max)'], '耐压')[1])
    for n, label in ((resistance, '阻值'), (power, '功率'), (voltage, '耐压')):
        positive(n, label)
    if not 0 < tolerance < 1:
        raise ValueError('容差须介于 0% 和 100% 之间')
    return dict(part=part, specs=specs, resistance=resistance, tolerance=tolerance,
                power=power, voltage=voltage)


def plan(spec, catalog):
    vmin = positive(spec['vin_min'], 'vin_min')
    vmax = positive(spec['vin_max'], 'vin_max')
    target = positive(spec['target_v'], 'target_v')
    limit = positive(spec['max_error_pct'], 'max_error_pct')
    fraction = positive(spec['power_fraction'], 'power_fraction')
    load = spec.get('load_ohm')
    if load is not None:
        load = positive(load, 'load_ohm')
    if vmax < vmin or fraction > 1:
        raise ValueError('输入电压范围或功率降额比例无效')
    parts = [catalog_entry(row) for row in catalog]
    if not parts or len({p['part'] for p in parts}) != len(parts):
        raise ValueError('目录为空或料号重复')

    def parallel(r):
        return r if load is None else 1 / (1/r + 1/load)

    candidates = []
    for top, bottom in itertools.product(parts, repeat=2):
        rt, rb = top['resistance'], bottom['resistance']
        tlo, thi = rt*(1-top['tolerance']), rt*(1+top['tolerance'])
        blo, bhi = rb*(1-bottom['tolerance']), rb*(1+bottom['tolerance'])
        # 输出对 Vin、下臂阻值单调递增，对上臂阻值单调递减。
        low = vmin * parallel(blo) / (thi + parallel(blo))
        high = vmax * parallel(bhi) / (tlo + parallel(bhi))
        error = max(abs(low-target), abs(high-target)) / target * 100
        # 使用保守上界，涵盖容差区间内的功耗。
        current_max = vmax / (tlo + parallel(blo))
        pt = current_max**2 * thi
        pb = high**2 / blo
        vt, vb = vmax-low, high
        if (error <= limit and pt <= fraction*top['power'] and pb <= fraction*bottom['power']
                and vt <= top['voltage'] and vb <= bottom['voltage']):
            nominal = (vmin+vmax)/2 * parallel(rb) / (rt+parallel(rb))
            candidates.append((error, pt+pb, top['part'], bottom['part'], {
                'top': top, 'bottom': bottom, 'nominal_v': nominal,
                'output_min_v': low, 'output_max_v': high, 'worst_error_pct': error,
                'power_upper_w': [pt, pb], 'voltage_upper_v': [vt, vb],
                'assumptions': '理想电压源，固定电阻负载，独立电阻容差，直流稳态'}))
    if not candidates:
        raise ValueError('目录内没有满足误差、功耗与耐压约束的组合')
    return min(candidates, key=lambda x: x[:4])[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--spec', type=Path, required=True)
    ap.add_argument('--catalog', type=Path, required=True)
    args = ap.parse_args()
    read = lambda p: json.loads(p.read_text(encoding='utf8'))
    print(json.dumps(plan(read(args.spec), read(args.catalog)), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
