import json
from pathlib import Path
import uuid
import sys

root = Path(sys.argv[1]).resolve() / 'DividerDemo'
root.mkdir(parents=True, exist_ok=False)
ids = {k: uuid.uuid4().hex[:16] for k in ('board','sch','page','pcb','client')}
stamp = 1798243200000
profile = {k:{} for k in ('boards','schematics','sheets','pcbs','panels','blockSymbols','simSchematics','simulations')}
profile['boards'][ids['board']] = {'uuid':ids['board'],'title':'Board1','zIndex':1}
profile['schematics'][ids['sch']] = {'uuid':ids['sch'],'name':'Divider','board':ids['board'],
                                   'source':'','version':str(stamp),'updateTime':stamp}
profile['sheets'][ids['page']] = {'uuid':ids['page'],'title':'P1','schematic_uuid':ids['sch'],
                                'zIndex':1,'source':'','version':str(stamp),'updateTime':stamp}
profile['pcbs'][ids['pcb']] = {'uuid':ids['pcb'],'title':'DividerPCB','board':ids['board'],
                            'parent_uuid':'','source':'','version':str(stamp),'updateTime':stamp}
owner = uuid.uuid4().hex
meta = {'name':'DividerDemo','owner_uuid':owner,'creator_uuid':owner,'modifier_uuid':owner,
        'created_at':'2026-12-27 00:00:00','updated_at':'2026-12-27 00:00:00','content':'',
        'archive':False,'cbb_project':0,'thumb':'','ticket':1,'g_ticket':1,'boards':[],
        'block_symbol_attrs_groups':{},'default_sheet':ids['page'],'branch_uuid':'','pcb_count':1,
        'format':'folder','profile':profile,'config':{'defaultSheet':ids['page']}}
(root/'DividerDemo.eprj3').write_text(json.dumps(meta,indent=2),encoding='utf8')


def record(header, body):
    return json.dumps(header,separators=(',',':'))+'||'+json.dumps(body,separators=(',',':'))+'|\n'


def document(path, kind, uid, title):
    path.parent.mkdir(parents=True,exist_ok=True)
    text = record({'type':'DOCHEAD','ticket':1},{'docType':kind,'uuid':uid,'client':ids['client'],
                  'updateTime':stamp,'version':str(stamp),'editVersion':'4.1.128','user':{}})
    meta = {'title':title,'source':'','zIndex':1}
    if kind == 'SCH_PAGE':
        meta['schematic'] = ids['sch']
    else:
        meta.update(board=ids['board'],parent='')
    text += record({'type':'META','ticket':2,'id':'META'},meta)
    canvas = {'originX':0,'originY':0,'yAxisDirection':'up'}
    if kind == 'PCB':
        canvas = dict(originX=0,originY=0,unit='mil',gridXSize=5,gridYSize=5,snapXSize=5,snapYSize=5,
                      altSnapXSize=1,altSnapYSize=1,gridType='OUTLETS',multiGridType='NONE',
                      multiGridRatio=5,highlightValue=0.5,layerBrightness='NORMAL')
    text += record({'type':'CANVAS','ticket':3,'id':'CANVAS'},canvas)
    path.write_text(text,encoding='utf8',newline='\n')


document(root/'sch/Divider/P1.esch2','SCH_PAGE',ids['page'],'P1')
document(root/'pcb/DividerPCB.epcb2','PCB',ids['pcb'],'DividerPCB')
print(root.resolve())
