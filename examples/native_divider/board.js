let s=[],p=[];
for(let i=0;i<25;i++){
 s=await eda.dmt_Schematic.getAllSchematicsInfo()||[];
 p=await eda.dmt_Pcb.getAllPcbsInfo()||[];
 if(s.length&&p.length)break;
 await new Promise(r=>setTimeout(r,2000));
}
if(s.length!==1||p.length!==1||s[0].name!=="Divider"||p[0].name!=="DividerPCB"||s[0].parentProjectUuid!==p[0].parentProjectUuid)throw Error("tree");
const board=await eda.dmt_Board.createBoard(s[0].uuid,p[0].uuid);
if(!board)throw Error("board association failed");
await eda.dmt_Project.waitForReady();
await new Promise(r=>setTimeout(r,2000));
return {board,schematics:await eda.dmt_Schematic.getAllSchematicsInfo(),pcbs:await eda.dmt_Pcb.getAllPcbsInfo()};
