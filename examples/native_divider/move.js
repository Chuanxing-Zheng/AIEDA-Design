let s=[];
for(let i=0;i<25;i++){s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];
 if(s.length)break; await new Promise(r=>setTimeout(r,2000));}
if(s.length!==1||s[0].name!=="Divider")throw Error("tree");
const page=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(page);await eda.dmt_EditorControl.activateDocument(page);
const cs=await eda.sch_PrimitiveComponent.getAll();
if(cs.length!==2)throw Error("expected two resistors");
const r=cs.find(c=>c.getState_Designator()==="R2");
if(!r||r.getState_X()!==300||r.getState_Y()!==500)throw Error("unexpected R2 position");
r.setState_X(500);r.setState_Y(300);await r.done();
await new Promise(r=>setTimeout(r,1500));await eda.sch_Document.waitForAllDocsConsistent();
const after=(await eda.sch_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()==="R2");
if(after.getState_X()!==500||after.getState_Y()!==300)throw Error("move readback failed");
if(!await eda.sch_Document.save())throw Error("save failed");
return {ref:"R2",x:after.getState_X(),y:after.getState_Y(),pins:(await after.getAllPins()).map(p=>({n:p.pinNumber,x:p.x,y:p.y}))};
