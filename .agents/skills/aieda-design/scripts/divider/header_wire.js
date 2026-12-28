const s=await eda.dmt_Schematic.getAllSchematicsInfo();
if(s?.length!==1||s[0].name!=="Divider")throw Error("tree");
const t=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);
const cs=await eda.sch_PrimitiveComponent.getAll();
if(cs.length!==3||!cs.some(c=>c.getState_Designator()==="J1"&&c.getState_SupplierId()==="C56435377"))throw Error("header");
if((await eda.sch_PrimitiveWire.getAll()).length!==3)throw Error("existing wires");
for(const [net,y] of [["VIN",410],["MID",400],["GND",390]]){
 const a=await eda.sch_SourcePrimitiveWire.add({projectId:s[0].parentProjectUuid,schematicName:"Divider",pageName:"P1",line:[720,y,780,y],net});
 if(!a.ok)throw Error(JSON.stringify(a));
}
await new Promise(r=>setTimeout(r,2000));await eda.sch_Document.waitForAllDocsConsistent();
if(!await eda.sch_Document.save())throw Error("save");
return {saved:true};
