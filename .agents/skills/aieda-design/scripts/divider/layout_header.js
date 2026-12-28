const p=await eda.dmt_Pcb.getAllPcbsInfo();
if(p?.length!==1||p[0].name!=="DividerPCB")throw Error("tree");
const t=await eda.dmt_EditorControl.openDocument(p[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);
let cs=await eda.pcb_PrimitiveComponent.getAll();
if(cs.length!==3||(await eda.pcb_PrimitiveLine.getAll()).length||(await eda.pcb_PrimitivePolyline.getAll()).length)throw Error("not empty layout");
const target={R1:[500,380],R2:[700,380],J1:[600,550]};
for(const c of cs){const xy=target[c.getState_Designator()];if(!xy)throw Error("ref");
 await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),{x:xy[0],y:xy[1],rotation:0});}
await new Promise(r=>setTimeout(r,1500));
cs=await eda.pcb_PrimitiveComponent.getAll();
const placed=[];
for(const c of cs){const ref=c.getState_Designator(),xy=target[ref],fp=c.getState_Footprint()?.name;
 if(!xy||c.getState_X()!==xy[0]||c.getState_Y()!==xy[1]||c.getState_Rotation()!==0||
  (ref==="J1"?fp!=="HDR-TH_3P-P2.54-V-F-1":fp!=="R0603"))throw Error("placement "+ref+" "+fp);
 const pins=await c.getAllPins();
 // 保守包络仅供布局筛查，实际本体和 courtyard 需结合器件图纸复核。
 const margin=ref==="J1"?50:30;
 const box=[Math.min(...pins.map(p=>p.x))-margin,Math.min(...pins.map(p=>p.y))-margin,
            Math.max(...pins.map(p=>p.x))+margin,Math.max(...pins.map(p=>p.y))+margin];
 if(box[0]<380||box[1]<300||box[2]>820||box[3]>650)throw Error("outside board "+ref);
 placed.push({ref,box,pins:pins.map(p=>[p.padNumber,p.x,p.y,p.net])});
}
for(let i=0;i<placed.length;i++)for(let j=i+1;j<placed.length;j++){
 const a=placed[i].box,b=placed[j].box;
 if(a[0]<=b[2]&&b[0]<=a[2]&&a[1]<=b[3]&&b[1]<=a[3])throw Error("estimated envelope overlap");
}
const outline=eda.pcb_MathPolygon.createPolygon([380,300,"L",820,300,820,650,380,650,380,300]);
if(!await eda.pcb_PrimitivePolyline.create("",11,outline,5,false))throw Error("outline");
if(!await eda.pcb_Document.save())throw Error("save");
return {placed,geometry:"pad-based estimated envelopes"};
