"""按直流规格在新目录创建嘉立创分压器工程。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cli_result import decode_result, UncertainExecution
from plan import plan


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('cli', 'spec', 'catalog', 'out'):
        ap.add_argument('--'+key, required=True)
    ap.add_argument('--manufacturing', action='store_true', help='导出并核对 Gerber、BOM 和贴装表')
    ap.add_argument('--header', action='store_true', help='增加已核实的 2.54 mm 三针接口 J1')
    ap.add_argument('--recommended-hole', action='store_true', help='在生成的工程中将 J1 圆孔修订为图示 1.02 mm')
    a = ap.parse_args()
    if a.recommended_hole and not a.header:
        ap.error('--recommended-hole 需要 --header')
    spec = json.loads(Path(a.spec).read_text(encoding='utf8'))
    catalog = json.loads(Path(a.catalog).read_text(encoding='utf8'))
    selected = plan(spec, catalog)
    out = Path(a.out).resolve()
    if out.exists():
        ap.error('输出目录必须不存在')
    out.mkdir(parents=True)
    logs = out/'receipts'
    logs.mkdir()
    (out/'plan.json').write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding='utf8')
    session, uncertain = None, False

    def call(label, *args):
        nonlocal uncertain
        try:
            p = subprocess.run([a.cli, *map(str, args)], capture_output=True,
                               encoding='utf8', errors='replace', timeout=240)
        except subprocess.TimeoutExpired:
            uncertain = True
            raise UncertainExecution(label + ': CLI 超时，先核查会话')
        (logs/(label+'.stdout')).write_text(p.stdout, encoding='utf8')
        (logs/(label+'.stderr')).write_text(p.stderr, encoding='utf8')
        try:
            return decode_result(p.stdout, p.returncode, p.stderr, label)
        except UncertainExecution:
            uncertain = True
            raise

    try:
        doctor = call('doctor', 'doctor') or {}
        if not doctor.get('connected') or not doctor.get('versionMatch'):
            raise RuntimeError('EDA 桥接未连接或版本不匹配')
        subprocess.run([sys.executable, '-B', str(HERE/'build_blank.py'), str(out)], check=True)
        project = out/'DividerDemo/DividerDemo.eprj3'
        result = {}
        stages = ['place_configured', 'move', 'wire']
        if a.header:
            stages += ['header_place', 'header_wire', 'board', 'sync', 'layout_header', 'route_header', 'verify_header']
        else:
            stages += ['board', 'sync', 'layout', 'route', 'verify', 'verify_parts']
        export_dir = project.parent/'manufacturing/aieda-divider'
        def geometry_check(label):
            pcb = project.parent/'pcb/DividerPCB.epcb2'
            checked = subprocess.run([sys.executable, '-B', str(HERE/'check_layout_geometry.py'),
                '--pcb', str(pcb)], capture_output=True, encoding='utf8', errors='replace')
            (logs/(label+'.json')).write_text(checked.stdout, encoding='utf8')
            if checked.returncode:
                raise RuntimeError('库外形检查失败：' + checked.stdout + checked.stderr)
            return json.loads(checked.stdout)

        if a.manufacturing:
            export_dir.mkdir(parents=True, exist_ok=False)
            stages.append('export')
        for stage in stages:
            opened = call(stage+'-open', 'open', '--path', project, '--headless', 'true')
            if Path(opened['path']).resolve() != project:
                raise RuntimeError('会话路径不匹配')
            session = opened['sessionId']
            for n in range(20):
                state = call(f'{stage}-ready-{n}', 'invoke', '--session', session, '--ext-uuid', 'eda',
                             '--code-file', HERE.parent/'ready.js', '--timeout', '30000') or {}
                s, p = state.get('schematics', []), state.get('pcbs', [])
                if (len(s) == len(p) == 1 and s[0].get('name') == 'Divider'
                        and p[0].get('name') == 'DividerPCB' and s[0].get('parentProjectUuid')
                        and s[0].get('parentProjectUuid') == p[0].get('parentProjectUuid')):
                    break
                time.sleep(2)
            else:
                raise RuntimeError('工程文档未就绪或身份不匹配')
            code = HERE/(stage+'.js')
            if stage in ('place_configured', 'verify_parts', 'verify_header'):
                bound = logs/(stage+'.js')
                bound.write_text(code.read_text(encoding='utf8').replace(
                    'DESIGN_CONFIG', json.dumps(selected, ensure_ascii=True), 1), encoding='utf8')
                code = bound
            elif stage == 'export':
                bound = logs/'export.js'
                config = dict(top=selected['top']['part'], bottom=selected['bottom']['part'],
                              directory=export_dir.as_posix(), header='C56435377' if a.header else None)
                bound.write_text(code.read_text(encoding='utf8').replace(
                    'EXPORT_CONFIG', json.dumps(config, ensure_ascii=True), 1), encoding='utf8')
                code = bound
            result[stage] = call(stage+'-invoke', 'invoke', '--session', session, '--ext-uuid', 'eda',
                                 '--code-file', code, '--timeout', '180000')
            call(stage+'-close', 'session', 'close', '--session', session, '--destroy', 'true')
            session = None
            if a.recommended_hole and stage == 'route_header':
                pcb = project.parent/'pcb/DividerPCB.epcb2'
                patched = subprocess.run([sys.executable, '-B', str(HERE/'patch_j1_holes.py'),
                    '--pcb', str(pcb), '--backup', str(logs/'before-j1-hole.epcb2')],
                    capture_output=True, encoding='utf8', errors='replace')
                (logs/'j1-hole-patch.json').write_text(patched.stdout, encoding='utf8')
                if patched.returncode:
                    raise RuntimeError('J1 孔径修订失败：' + patched.stderr)
            if a.header and stage == 'layout_header':
                geometry_check('placement-shape-check')
            if a.header and stage == 'verify_header':
                geometry = geometry_check('final-shape-check')
                if a.recommended_hole and not geometry['components']['J1']['mechanical_review']['holes_match_recommendation']:
                    raise RuntimeError('J1 推荐孔径未在保存后保留')
        verified = result['verify_header'] if a.header else result['verify']
        summary = {'plan': selected, 'netlist_verified': verified['netlistVerified'],
                   'drc': verified['drc'], 'rats': verified['rats'],
                   'reopened_parts': verified['parts'] if a.header else result['verify_parts']}
        if a.header:
            summary['interface'] = {'part': 'C56435377', 'pins': {'1': 'VIN', '2': 'MID', '3': 'GND'},
                                    'geometry_check': 'embedded component shape; mechanical review pending'}
            summary['layout_geometry'] = geometry
            summary['recommended_hole_applied'] = a.recommended_hole
        if a.manufacturing:
            command = [sys.executable, '-B', str(HERE/'check_export.py'),
                                      '--directory', str(export_dir), '--top', selected['top']['part'],
                                      '--bottom', selected['bottom']['part']]
            if a.header:
                command += ['--header', 'C56435377']
            if a.recommended_hole:
                command += ['--header-hole-mm', '1.02']
            checked = subprocess.run(command, capture_output=True, encoding='utf8', errors='replace')
            (logs/'export-check.json').write_text(checked.stdout, encoding='utf8')
            if checked.returncode:
                raise RuntimeError('制造文件核对失败：' + checked.stdout + checked.stderr)
            summary['manufacturing'] = json.loads(checked.stdout)
        (out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf8')
        print('原生分压器已生成', out)
    finally:
        if uncertain:
            (logs/'session-uncertain.json').write_text(json.dumps({'sessionId': session}), encoding='utf8')
        elif session:
            call('close-final', 'session', 'close', '--session', session, '--destroy', 'true')


if __name__ == '__main__':
    main()
