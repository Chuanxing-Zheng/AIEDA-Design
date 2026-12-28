let p=[];
for(let i=0;i<25;i++){p=await eda.dmt_Pcb.getAllPcbsInfo()||[];if(p.length)break;await new Promise(r=>setTimeout(r,2000));}
if(p.length!==1||p[0].name!=="DividerPCB"||p[0].parentBoardName!=="Divider")throw Error("tree");
const tab=await eda.dmt_EditorControl.openDocument(p[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);await eda.dmt_EditorControl.activateDocument(tab);
const cs=await eda.pcb_PrimitiveComponent.getAll();
if(cs.length!==2||(await eda.pcb_PrimitiveLine.getAll()).length)throw Error("unexpected components or lines");
const pins=[];
for(const c of cs){const ref=c.getState_Designator();if(!["R1","R2"].includes(ref))throw Error("ref");
 if(c.getState_X()!==(ref==="R1"?400:550)||c.getState_Y()!==400)throw Error("placement");
 for(const pin of await c.getAllPins())if(pin.net==="MID")pins.push({ref,x:pin.x,y:pin.y});}
if(pins.length!==2||pins[0].ref===pins[1].ref||pins.some(p=>p.y!==400))throw Error("MID pins");
const line=await eda.pcb_PrimitiveLine.create("MID",1,pins[0].x,400,pins[1].x,400,8,false);
if(!line)throw Error("route failed");
await new Promise(r=>setTimeout(r,1500));
const drc=await eda.pcb_Drc.check(true,false,true);
if(!await eda.pcb_Document.save())throw Error("save failed");
return {line:{net:line.getState_Net(),width:line.getState_LineWidth(),start:[line.getState_StartX(),line.getState_StartY()],end:[line.getState_EndX(),line.getState_EndY()]},drc};
