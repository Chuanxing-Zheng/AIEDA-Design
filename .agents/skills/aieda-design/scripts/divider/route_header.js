const p=await eda.dmt_Pcb.getAllPcbsInfo();if(p?.length!==1||p[0].name!=="DividerPCB")throw Error("tree");
const t=await eda.dmt_EditorControl.openDocument(p[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);
if((await eda.pcb_PrimitiveLine.getAll()).length)throw Error("existing routes");
const cs=await eda.pcb_PrimitiveComponent.getAll();if(cs.length!==3)throw Error("components");
const pins={};for(const c of cs)for(const pin of await c.getAllPins())pins[c.getState_Designator()+"."+pin.padNumber]=pin;
for(const [id,net] of [["R1.1","VIN"],["R1.2","MID"],["R2.1","MID"],["R2.2","GND"],["J1.1","VIN"],["J1.2","MID"],["J1.3","GND"]])
 if(pins[id]?.net!==net)throw Error("pin net "+id);
const a=pins["R1.1"],b=pins["R1.2"],d=pins["R2.1"],e=pins["R2.2"],v=pins["J1.1"],m=pins["J1.2"],g=pins["J1.3"];
if(b.y!==d.y||m.x!==600||m.y!==550||v.x!==500||g.x!==700||a.x>=v.x||e.x<=g.x)throw Error("routing geometry");
const segments=[["VIN",a.x,a.y,a.x,v.y-(v.x-a.x)],["VIN",a.x,v.y-(v.x-a.x),v.x,v.y],
 ["MID",b.x,b.y,m.x,b.y],["MID",m.x,b.y,d.x,d.y],["MID",m.x,b.y,m.x,m.y],
 ["GND",e.x,e.y,e.x,g.y-(e.x-g.x)],["GND",e.x,g.y-(e.x-g.x),g.x,g.y]];
for(const [net,x1,y1,x2,y2] of segments)
 if(!await eda.pcb_PrimitiveLine.create(net,1,x1,y1,x2,y2,8,false))throw Error("route "+net);
await new Promise(r=>setTimeout(r,1500));
if(!await eda.pcb_Document.save())throw Error("save");
return {segments:segments.length};
