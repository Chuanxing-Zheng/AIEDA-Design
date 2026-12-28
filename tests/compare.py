"""同输入对照。CLI 基线人工编排命令，复用相同的原生核验代码。"""
import argparse, json, shutil, subprocess, time, sys
from pathlib import Path

parser=argparse.ArgumentParser(description="同输入 Skill 与 CLI 编排对照")
for key in ('cli','project','config','out'): parser.add_argument('--'+key,required=True)
a=parser.parse_args()
root=Path(a.out).resolve(); srcfile=Path(a.project).resolve(); src=srcfile.parent
if root.exists() or root.is_relative_to(src): parser.error('输出须为源工程外的新目录')
root.mkdir(parents=True)
cli=a.cli
skill=Path(__file__).resolve().parents[1]/'.agents/skills/aieda-design/scripts'
cfgpath=Path(a.config).resolve()
results={}
start=time.perf_counter()
p=subprocess.run([sys.executable,'-B',str(skill/'revise.py'),'--cli',cli,'--project',str(srcfile),'--config',str(cfgpath),'--out',str(root/'skill')],capture_output=True,timeout=600)
(root/'skill-console.txt').write_bytes(p.stdout+p.stderr)
results['skill']={'seconds':round(time.perf_counter()-start,3),'exit':p.returncode}
if p.returncode: raise RuntimeError('skill failed; inspect receipts')

start=time.perf_counter(); base=root/'cli'; base.mkdir(); project=base/'project';shutil.copytree(src,project)
export=project/'manufacturing/aieda-revision'; export.mkdir(parents=True)
cfg=json.loads(cfgpath.read_text(encoding='utf8'));cfg['export_dir']=export.as_posix()
count=0; session=None; uncertain=False
def call(name,*args):
    global count,uncertain
    count+=1
    try: p=subprocess.run([cli,*map(str,args)],capture_output=True,encoding='utf8',errors='replace',timeout=240)
    except subprocess.TimeoutExpired:
        uncertain=True; raise
    (base/(name+'.stdout')).write_text(p.stdout,encoding='utf8')
    (base/(name+'.stderr')).write_text(p.stderr,encoding='utf8')
    j=json.loads(p.stdout.lstrip('\ufeff'))
    if p.returncode or not j.get('ok'): raise RuntimeError(name+': '+str(j))
    return j.get('value')
def invoke(name,template):
    code=(skill/template).read_text(encoding='utf8').replace('const c=CONFIG;', 'const c='+json.dumps(cfg,ensure_ascii=True)+';',1)
    f=base/(name+'.js');f.write_text(code,encoding='utf8')
    return call(name,'invoke','--session',session,'--ext-uuid','eda','--code-file',f,'--timeout','180000')
def ready(prefix):
    for i in range(15):
        s=invoke(prefix+str(i),'ready.js') or {}
        if s.get('schematics') and s.get('pcbs'):return s
        time.sleep(2)
    raise RuntimeError('not ready')
try:
    call('doctor','doctor')
    opened=call('open','open','--path',project/srcfile.name,'--headless','true');session=opened['sessionId']
    s=ready('ready');sheet=[x for x in s['schematics'] if x['name']==cfg['schematic_name'] and any(y['uuid']==cfg['page_uuid'] for y in x['page'])]
    board=[x for x in s['pcbs'] if x['uuid']==cfg['pcb_uuid']]
    if len(sheet)!=1 or len(board)!=1 or sheet[0]['parentProjectUuid']!=board[0]['parentProjectUuid']:raise RuntimeError('identity')
    cfg['project_id']=sheet[0]['parentProjectUuid']
    invoke('revise','revise.js')
    call('close','session','close','--session',session,'--destroy','true');session=None
    session=call('reopen','open','--path',project/srcfile.name,'--headless','true')['sessionId']
    ready('reopen-ready');invoke('verify-export','verify_export.js')
    p=subprocess.run([sys.executable,'-B',str(skill/'check_bom.py'),'--bom',str(export/'revision-BOM.xlsx'),'--placement',str(export/'revision-PickPlace.xlsx'),'--ref',cfg['ref'],'--part',cfg['new_part']],capture_output=True,encoding='utf8',timeout=60)
    (base/'bom-check.json').write_text(p.stdout,encoding='utf8')
    if p.returncode:raise RuntimeError(p.stdout)
finally:
    if session and not uncertain:call('close-final','session','close','--session',session,'--destroy','true')
results['cli']={'seconds':round(time.perf_counter()-start,3),'exit':0,'cli_calls':count}
results['method']='同一源工程与配置，顺序运行各一次；CLI 基线使用人工编排的调用序列并复用同一原生核验代码。时间包含复制、编辑、重开和导出，未计模型推理与人工操作时间。'
(root/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(results,ensure_ascii=True))
