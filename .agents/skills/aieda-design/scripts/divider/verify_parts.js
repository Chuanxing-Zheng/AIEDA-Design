const design=DESIGN_CONFIG;
const s=await eda.dmt_Schematic.getAllSchematicsInfo(),p=await eda.dmt_Pcb.getAllPcbsInfo();
if(s?.length!==1||p?.length!==1||s[0].parentProjectUuid!==p[0].parentProjectUuid)throw Error("tree");
const activate=async id=>{const t=await eda.dmt_EditorControl.openDocument(id);
 await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);};
const check=cs=>{
 const rows=cs.map(c=>({ref:c.getState_Designator(),part:c.getState_SupplierId()}));
 if(rows.length!==2||!rows.some(c=>c.ref==="R1"&&c.part===design.top.part)||
 !rows.some(c=>c.ref==="R2"&&c.part===design.bottom.part))throw Error("part readback");
 return rows;
};
await activate(s[0].page[0].uuid);
const schematic=check(await eda.sch_PrimitiveComponent.getAll());
await activate(p[0].uuid);
const pcb=check(await eda.pcb_PrimitiveComponent.getAll());
return {schematic,pcb};
