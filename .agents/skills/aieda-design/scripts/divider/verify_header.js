const design=DESIGN_CONFIG;
const s=await eda.dmt_Schematic.getAllSchematicsInfo(),p=await eda.dmt_Pcb.getAllPcbsInfo();
if(s?.length!==1||p?.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||
 s[0].parentProjectUuid!==p[0].parentProjectUuid)throw Error("tree");
const activate=async id=>{const t=await eda.dmt_EditorControl.openDocument(id);
 await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);};
const parts=cs=>{
 const rows=cs.map(c=>({ref:c.getState_Designator(),part:c.getState_SupplierId()})).sort((a,b)=>a.ref.localeCompare(b.ref));
 const expected=[{ref:"J1",part:"C56435377"},{ref:"R1",part:design.top.part},{ref:"R2",part:design.bottom.part}];
 if(JSON.stringify(rows)!==JSON.stringify(expected))throw Error("parts "+JSON.stringify(rows));
 return rows;
};
const nets=n=>Object.values(JSON.parse(n).components).filter(c=>c.props?.Designator)
 .map(c=>[c.props.Designator,Object.values(c.pinInfoMap||{}).map(p=>[p.number,p.net]).sort()]).sort();
const expected=JSON.stringify([["J1",[["1","VIN"],["2","MID"],["3","GND"]]],
 ["R1",[["1","VIN"],["2","MID"]]],["R2",[["1","MID"],["2","GND"]]]]);
await activate(s[0].page[0].uuid);
const schematic=parts(await eda.sch_PrimitiveComponent.getAll());
if(JSON.stringify(nets(await eda.sch_Netlist.getNetlist("JLCEDA")))!==expected)throw Error("schematic netlist");
await activate(p[0].uuid);
const pcb=parts(await eda.pcb_PrimitiveComponent.getAll());
if(JSON.stringify(nets(await eda.pcb_Net.getNetlist("JLCEDA")))!==expected)throw Error("PCB netlist");
if((await eda.pcb_Drc.check(true,false,true)).length||(await eda.pcb_Document.getRatlines({limit:20})).total)
 throw Error("DRC or ratlines");
return {netlistVerified:true,drc:0,rats:0,parts:{schematic,pcb}};
