let s=[];for(let i=0;i<25;i++){s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];if(s[0]?.page?.length)break;await new Promise(r=>setTimeout(r,2000));}
if(s.length!==1||s[0].name!=="Divider")throw Error("tree");
const t=await eda.dmt_EditorControl.openDocument(s[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);
const cs=await eda.sch_PrimitiveComponent.getAll();
if(cs.length!==2||!cs.some(c=>c.getState_Designator()==="R1")||!cs.some(c=>c.getState_Designator()==="R2"))throw Error("components");
const ds=await eda.lib_Device.searchByProperties({supplierId:"C56435377"},undefined,undefined,undefined,5,1);
const props=ds[0]?.otherProperty;
if(ds.length!==1||props?.["Supplier Part"]!=="C56435377"||props?.Pitch!=="2.54mm"||
 props?.["Number of Positions"]!=="3P"||props?.["Holes Structure"]!=="1x3P"||
 props?.["Manufacturer Part"]!=="YXY-PM2.54-1X3PIN-DIP-H8.5Y")throw Error("header library mismatch");
const a=await eda.sch_SourcePrimitiveComponent.add({projectId:s[0].parentProjectUuid,schematicName:"Divider",pageName:"P1",
 libraryUuid:await eda.lib_LibrariesList.getSystemLibraryUuid(),name:ds[0].name,x:800,y:400,designator:"J1",rotation:0,mirror:false});
if(!a.ok)throw Error(JSON.stringify(a));
await new Promise(r=>setTimeout(r,2000));await eda.sch_Document.waitForAllDocsConsistent();
const j=(await eda.sch_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()==="J1");
if(!j||j.getState_SupplierId()!=="C56435377")throw Error("header readback");
const pins=(await j.getAllPins()).map(p=>[p.pinNumber,p.x,p.y]).sort();
if(JSON.stringify(pins)!==JSON.stringify([["1",780,410],["2",780,400],["3",780,390]]))throw Error("header symbol geometry "+JSON.stringify(pins));
if(!await eda.sch_Document.save())throw Error("save");
return {part:j.getState_SupplierId(),pins};
