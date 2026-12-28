let s=[],p=[];
for(let i=0;i<25;i++){
 s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];
 p=await eda.dmt_Pcb.getAllPcbsInfo()||[];
 if(s.length && p.length)break;
 await new Promise(r=>setTimeout(r,2000));
}
if(s.length!==1 || p.length!==1 || s[0].name!=="Divider" || p[0].name!=="DividerPCB" ||
 s[0].parentProjectUuid!==p[0].parentProjectUuid || s[0].page.length!==1 || s[0].page[0].name!=="P1")
 throw Error("unexpected local project tree");
const page=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(page);await eda.dmt_EditorControl.activateDocument(page);
if((await eda.sch_PrimitiveComponent.getAll()).length)throw Error("page must be empty");
const lib=await eda.lib_LibrariesList.getSystemLibraryUuid();
const devices=await eda.lib_Device.searchByProperties({supplierId:"C23186"},undefined,undefined,undefined,5,1);
if(devices.length!==1)throw Error("ambiguous device");
const results=[];
for(const [ref,x,y] of [["R1",300,300],["R2",300,500]]){
 const a=await eda.sch_SourcePrimitiveComponent.add({projectId:s[0].parentProjectUuid,
  schematicName:"Divider",pageName:"P1",libraryUuid:lib,name:devices[0].name,
  x,y,designator:ref,rotation:0,mirror:false});
 if(!a.ok)throw Error(JSON.stringify(a));
 results.push(a.value);
}
await new Promise(r=>setTimeout(r,2000));
await eda.sch_Document.waitForAllDocsConsistent();
const cs=await eda.sch_PrimitiveComponent.getAll();
if(cs.length!==2)throw Error("placement readback");
return {placed:results,components:cs.map(c=>({ref:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y()}))};
