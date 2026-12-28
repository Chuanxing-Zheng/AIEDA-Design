const c=EXPORT_CONFIG;
const s=await eda.dmt_Schematic.getAllSchematicsInfo(),p=await eda.dmt_Pcb.getAllPcbsInfo();
if(s?.length!==1||p?.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||
 s[0].parentProjectUuid!==p[0].parentProjectUuid)throw Error("tree");
const activate=async id=>{const t=await eda.dmt_EditorControl.openDocument(id);
 await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);};
const parts=cs=>{
 const rows=cs.map(x=>[x.getState_Designator(),x.getState_SupplierId()]).sort();
 const expected=[["R1",c.top],["R2",c.bottom]];if(c.header)expected.unshift(["J1",c.header]);
 if(JSON.stringify(rows)!==JSON.stringify(expected))throw Error("parts");
};
const nets=n=>Object.values(JSON.parse(n).components).filter(x=>x.props?.Designator)
 .map(x=>[x.props.Designator,Object.values(x.pinInfoMap||{}).map(q=>[q.number,q.net]).sort()]).sort();
const expectedRows=[["R1",[["1","VIN"],["2","MID"]]],["R2",[["1","MID"],["2","GND"]]]];
if(c.header)expectedRows.unshift(["J1",[["1","VIN"],["2","MID"],["3","GND"]]]);
const expected=JSON.stringify(expectedRows);
await activate(s[0].page[0].uuid);
parts(await eda.sch_PrimitiveComponent.getAll());
if(JSON.stringify(nets(await eda.sch_Netlist.getNetlist("JLCEDA")))!==expected)throw Error("schematic netlist");
await activate(p[0].uuid);
parts(await eda.pcb_PrimitiveComponent.getAll());
if(JSON.stringify(nets(await eda.pcb_Net.getNetlist("JLCEDA")))!==expected)throw Error("PCB netlist");
if((await eda.pcb_Drc.check(true,false,true)).length||(await eda.pcb_Document.getRatlines({limit:20})).total)
 throw Error("DRC or ratlines");
const files=[];
for(const [name,fn] of [
 ["divider-Gerber.zip",()=>eda.pcb_ManufactureData.getGerberFile("divider-Gerber")],
 ["divider-BOM.xlsx",()=>eda.pcb_ManufactureData.getBomFile("divider-BOM","xlsx")],
 ["divider-PickPlace.xlsx",()=>eda.pcb_ManufactureData.getPickAndPlaceFile("divider-PickPlace","xlsx","mm")]
]){
 const f=await fn();if(!f||!f.size)throw Error("export failed "+name);
 if(!await eda.sys_FileSystem.saveFileToFileSystem(c.directory+"/"+name,f))throw Error("save failed "+name);
 files.push({name,size:f.size});
}
return {files,drc:0,rats:0,netlistVerified:true};
