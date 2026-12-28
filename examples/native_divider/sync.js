let s=[],p=[];
for(let i=0;i<25;i++){s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];
 p=await eda.dmt_Pcb.getAllPcbsInfo()||[];if(s.length&&p.length)break;
 await new Promise(r=>setTimeout(r,2000));}
if(s.length!==1||p.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||
 s[0].parentProjectUuid!==p[0].parentProjectUuid)throw Error("tree");
const b=await eda.dmt_EditorControl.openDocument(p[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(b);await eda.dmt_EditorControl.activateDocument(b);
if((await eda.pcb_PrimitiveComponent.getAll()).length)throw Error("PCB not empty");
if(!await eda.pcb_Document.importChanges(s[0].uuid,true))throw Error("import failed");
await new Promise(r=>setTimeout(r,2000));
if(!await eda.pcb_Document.save())throw Error("save failed");
const cs=await eda.pcb_PrimitiveComponent.getAll();
const n=JSON.parse(await eda.pcb_Net.getNetlist("JLCEDA"));
return {components:await Promise.all(cs.map(async c=>({ref:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y(),
 rotation:c.getState_Rotation(),footprint:c.getState_Footprint()?.name,
 pins:(await c.getAllPins()).map(p=>({number:p.pinNumber,x:p.x,y:p.y,keys:Object.keys(p)}))}))),
 nets:Object.values(n.components).filter(c=>c.props?.Designator).map(c=>({ref:c.props.Designator,
 pins:Object.values(c.pinInfoMap||{}).map(p=>({n:p.number,net:p.net}))}))};
