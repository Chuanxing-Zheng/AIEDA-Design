let p=[];
for(let i=0;i<25;i++){p=await eda.dmt_Pcb.getAllPcbsInfo()||[];if(p.length)break;await new Promise(r=>setTimeout(r,2000));}
if(p.length!==1||p[0].name!=="DividerPCB"||p[0].parentBoardName!=="Divider")throw Error("tree");
const tab=await eda.dmt_EditorControl.openDocument(p[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);await eda.dmt_EditorControl.activateDocument(tab);
let cs=await eda.pcb_PrimitiveComponent.getAll();
if(cs.length!==2||!cs.some(c=>c.getState_Designator()==="R1")||!cs.some(c=>c.getState_Designator()==="R2"))throw Error("components");
if((await eda.pcb_PrimitivePolyline.getAll()).length||(await eda.pcb_PrimitiveLine.getAll()).length)throw Error("existing routes");
for(const c of cs){const ref=c.getState_Designator();await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),{x:ref==="R1"?400:550,y:400,rotation:0});}
const outline=eda.pcb_MathPolygon.createPolygon([300,300,"L",650,300,650,500,300,500,300,300]);
const poly=await eda.pcb_PrimitivePolyline.create("",11,outline,5,false);
if(!poly)throw Error("outline failed");
await new Promise(r=>setTimeout(r,1500));
cs=await eda.pcb_PrimitiveComponent.getAll();
const placed=await Promise.all(cs.map(async c=>({ref:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y(),rotation:c.getState_Rotation(),pins:(await c.getAllPins()).map(p=>({n:p.padNumber,x:p.x,y:p.y,net:p.net}))})));
if(placed.some(c=>c.y!==400||c.x!==(c.ref==="R1"?400:550)))throw Error("placement readback");
if(!await eda.pcb_Document.save())throw Error("save failed");
return {placed,outline:poly.getState_Polygon().getSource()};
