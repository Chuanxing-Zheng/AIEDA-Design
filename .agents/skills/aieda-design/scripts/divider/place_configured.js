const design=DESIGN_CONFIG;
const s=await eda.dmt_Schematic.getAllSchematicsInfo();
const p=await eda.dmt_Pcb.getAllPcbsInfo();
if(s?.length!==1||p?.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||
 s[0].parentProjectUuid!==p[0].parentProjectUuid||s[0].page.length!==1)throw Error("project identity");
const page=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(page);await eda.dmt_EditorControl.activateDocument(page);
if((await eda.sch_PrimitiveComponent.getAll()).length)throw Error("page not empty");
const lib=await eda.lib_LibrariesList.getSystemLibraryUuid();
const devices=[];
for(const item of [design.top,design.bottom]){
 const ds=await eda.lib_Device.searchByProperties({supplierId:item.part},undefined,undefined,undefined,5,1);
 if(ds.length!==1)throw Error("ambiguous library "+item.part);
 for(const [k,v] of Object.entries(item.specs))if(ds[0].otherProperty?.[k]!==v)throw Error("spec mismatch "+item.part+" "+k);
 devices.push(ds[0]);
}
for(const [i,ref,x,y] of [[0,"R1",300,300],[1,"R2",300,500]]){
 const a=await eda.sch_SourcePrimitiveComponent.add({projectId:s[0].parentProjectUuid,
  schematicName:"Divider",pageName:"P1",libraryUuid:lib,name:devices[i].name,
  x,y,designator:ref,rotation:0,mirror:false});
 if(!a.ok)throw Error(JSON.stringify(a));
}
await new Promise(r=>setTimeout(r,2000));
await eda.sch_Document.waitForAllDocsConsistent();
const cs=await eda.sch_PrimitiveComponent.getAll();
const rows=cs.map(c=>({ref:c.getState_Designator(),part:c.getState_SupplierId()}));
if(cs.length!==2||!cs.some(c=>c.getState_Designator()==="R1"&&c.getState_SupplierId()===design.top.part)||
 !cs.some(c=>c.getState_Designator()==="R2"&&c.getState_SupplierId()===design.bottom.part))throw Error("part readback "+JSON.stringify(rows));
return {components:rows};
