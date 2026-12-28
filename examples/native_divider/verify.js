let s=[],p=[];
for(let i=0;i<25;i++){s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];p=await eda.dmt_Pcb.getAllPcbsInfo()||[];if(s.length&&p.length)break;await new Promise(r=>setTimeout(r,2000));}
if(s.length!==1||p.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||s[0].parentBoardName!=="Divider"||p[0].parentBoardName!=="Divider")throw Error("tree");
const activate=async id=>{const t=await eda.dmt_EditorControl.openDocument(id);await eda.dmt_EditorControl.waitForDocumentReady(t);await eda.dmt_EditorControl.activateDocument(t);};
const rows=n=>Object.values(JSON.parse(n).components).filter(c=>c.props?.Designator).map(c=>[c.props.Designator,Object.values(c.pinInfoMap||{}).map(p=>[p.number,p.net]).sort()]).sort();
const expected=JSON.stringify([["R1",[["1","VIN"],["2","MID"]]],["R2",[["1","MID"],["2","GND"]]]]);
await activate(s[0].page[0].uuid);
if(JSON.stringify(rows(await eda.sch_Netlist.getNetlist("JLCEDA")))!==expected)throw Error("schematic netlist");
await activate(p[0].uuid);
if(JSON.stringify(rows(await eda.pcb_Net.getNetlist("JLCEDA")))!==expected)throw Error("PCB netlist");
const drc=await eda.pcb_Drc.check(true,false,true),rats=await eda.pcb_Document.getRatlines({limit:20});
if(drc.length||rats.total)throw Error("DRC or ratlines");
return {page_uuid:s[0].page[0].uuid,pcb_uuid:p[0].uuid,drc:0,rats:0,netlistVerified:true};
