"""Build a new local demo with the installed EDA library, then run the Skill."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / '.agents/skills/aieda-design/scripts'
sys.path.insert(0, str(SKILL))
from cli_result import decode_result, UncertainExecution


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cli', required=True)
    ap.add_argument('--out', required=True, help='尚不存在的本地输出目录')
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out.exists():
        ap.error('输出目录必须不存在')
    out.mkdir(parents=True)
    logs = out / 'receipts'
    logs.mkdir()
    subprocess.run([sys.executable, '-B', str(HERE / 'build_blank.py'), str(out)], check=True)
    project = out / 'DividerDemo/DividerDemo.eprj3'
    session = None
    uncertain = False

    def call(label, *args):
        nonlocal uncertain
        try:
            p = subprocess.run([a.cli, *map(str, args)], capture_output=True, encoding='utf8',
                               errors='replace', timeout=240)
        except subprocess.TimeoutExpired:
            uncertain = True
            raise RuntimeError('CLI 超时，会话状态未知。请先检查会话，勿自动重发')
        (logs / (label + '.stdout')).write_text(p.stdout, encoding='utf8')
        (logs / (label + '.stderr')).write_text(p.stderr, encoding='utf8')
        try:
            return decode_result(p.stdout, p.returncode, p.stderr, label)
        except UncertainExecution:
            uncertain = True
            raise

    try:
        doctor = call('doctor', 'doctor') or {}
        if not doctor.get('connected') or not doctor.get('versionMatch'):
            raise RuntimeError('EDA 桥接未连接或版本不匹配')
        result = None
        for stage in ('place', 'move', 'wire', 'board', 'sync', 'layout', 'route', 'verify'):
            opened = call(stage + '-open', 'open', '--path', project, '--headless', 'true')
            if Path(opened['path']).resolve() != project:
                raise RuntimeError('会话路径不匹配')
            session = opened['sessionId']
            for attempt in range(20):
                state = call(f'{stage}-ready-{attempt}', 'invoke', '--session', session, '--ext-uuid', 'eda',
                             '--code-file', SKILL / 'ready.js', '--timeout', '30000') or {}
                sheets, boards = state.get('schematics', []), state.get('pcbs', [])
                if (len(sheets) == len(boards) == 1 and sheets[0].get('name') == 'Divider'
                        and boards[0].get('name') == 'DividerPCB'
                        and sheets[0].get('parentProjectUuid')
                        and sheets[0].get('parentProjectUuid') == boards[0].get('parentProjectUuid')):
                    break
                time.sleep(2)
            else:
                raise RuntimeError('工程文档未就绪或身份不匹配，停止写入')
            result = call(stage + '-invoke', 'invoke', '--session', session, '--ext-uuid', 'eda',
                          '--code-file', HERE / (stage + '.js'), '--timeout', '180000')
            call(stage + '-close', 'session', 'close', '--session', session, '--destroy', 'true')
            session = None
        cfg = {'schematic_name': 'Divider', 'page_name': 'P1', 'page_uuid': result['page_uuid'],
               'pcb_uuid': result['pcb_uuid'], 'ref': 'R1', 'old_part': 'C23186', 'new_part': 'C144111',
               'approved': {'Value': '5.1kΩ', 'Tolerance': '±1%', 'Power(Watts)': '100mW',
                            'Voltage-Supply(Max)': '75V', 'Supplier Footprint': '0603'}}
        config = out / 'config.json'
        config.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf8')
        subprocess.run([sys.executable, '-B', str(SKILL / 'revise.py'), '--cli', a.cli,
                        '--project', str(project), '--config', str(config), '--out', str(out / 'revision')],
                       check=True)
        subprocess.run([sys.executable, '-B', str(HERE / 'summarize.py'), '--run', str(out),
                        '--out', str(out / 'summary.json')], check=True)
        print('原创演示完成', out)
    finally:
        if uncertain:
            (logs / 'session-uncertain.json').write_text(
                json.dumps({'sessionId': session, 'action': '核查会话和工程，勿自动重试'}, ensure_ascii=False),
                encoding='utf8')
        if session and not uncertain:
            call('close-final', 'session', 'close', '--session', session, '--destroy', 'true')


if __name__ == '__main__':
    main()
