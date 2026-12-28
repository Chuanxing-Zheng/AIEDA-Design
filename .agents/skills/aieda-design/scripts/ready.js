const s=await eda.dmt_Schematic.getAllSchematicsInfo();
const p=await eda.dmt_Pcb.getAllPcbsInfo();
return {schematics:s||[],pcbs:p||[]};
