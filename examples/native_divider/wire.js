let s=[];
for(let i=0;i<25;i++){s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];
 if(s.length)break;await new Promise(r=>setTimeout(r,2000));}
if(s.length!==1||s[0].name!=="Divider")throw Error("tree");
const page=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(page);await eda.dmt_EditorControl.activateDocument(page);
const cs=await eda.sch_PrimitiveComponent.getAll();
if(cs.length!==2||!cs.some(c=>c.getState_Designator()==="R1"&&c.getState_X()===300)||
 !cs.some(c=>c.getState_Designator()==="R2"&&c.getState_X()===500))throw Error("components");
const prior=await eda.sch_PrimitiveWire.getAll();if(prior.length)throw Error("wires already exist");
const results=[];
for(const [net,line] of [["VIN",[220,300,280,300]],["MID",[320,300,480,300]],["GND",[520,300,580,300]]]){
 const a=await eda.sch_SourcePrimitiveWire.add({projectId:s[0].parentProjectUuid,schematicName:"Divider",pageName:"P1",line,net});
 if(!a.ok)throw Error(JSON.stringify(a));results.push(a.value);
}
await new Promise(r=>setTimeout(r,2000));await eda.sch_Document.waitForAllDocsConsistent();
const n=JSON.parse(await eda.sch_Netlist.getNetlist("JLCEDA"));
if(!await eda.sch_Document.save())throw Error("save");
return {wires:results,components:Object.values(n.components).filter(c=>c.props?.Designator)
 .map(c=>({ref:c.props.Designator,pins:Object.values(c.pinInfoMap||{}).map(p=>({n:p.number,net:p.net}))}))};
