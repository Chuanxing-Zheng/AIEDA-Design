const c=CONFIG;
const p=await eda.dmt_EditorControl.openDocument(c.page_uuid);
await eda.dmt_EditorControl.waitForDocumentReady(p);await eda.dmt_EditorControl.activateDocument(p);
const sch=(await eda.sch_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===c.ref);
if(sch.length!==1 || sch[0].getState_SupplierId()!==c.new_part)throw Error("reopen schematic mismatch");
const b=await eda.dmt_EditorControl.openDocument(c.pcb_uuid);
await eda.dmt_EditorControl.waitForDocumentReady(b);await eda.dmt_EditorControl.activateDocument(b);
const pcb=(await eda.pcb_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===c.ref);
if(pcb.length!==1 || pcb[0].getState_SupplierId()!==c.new_part ||
 pcb[0].getState_ManufacturerId()!==sch[0].getState_ManufacturerId())throw Error("reopen PCB mismatch");
const drc=await eda.pcb_Drc.check(true,false,true),rats=await eda.pcb_Document.getRatlines({limit:20});
if(drc.length || rats.total)throw Error("reopen DRC/rats");
const files=[];
for(const [name,fn] of [
 ["revision-Gerber.zip",()=>eda.pcb_ManufactureData.getGerberFile("revision-Gerber")],
 ["revision-BOM.xlsx",()=>eda.pcb_ManufactureData.getBomFile("revision-BOM","xlsx")],
 ["revision-PickPlace.xlsx",()=>eda.pcb_ManufactureData.getPickAndPlaceFile("revision-PickPlace","xlsx","mm")]
]){
 const f=await fn();if(!f)throw Error("export failed "+name);
 if(!await eda.sys_FileSystem.saveFileToFileSystem(c.export_dir+"/"+name,f))throw Error("save failed "+name);
 files.push({name,size:f.size});
}
return {reopened:true,ref:c.ref,part:c.new_part,drc:0,rats:0,files};
