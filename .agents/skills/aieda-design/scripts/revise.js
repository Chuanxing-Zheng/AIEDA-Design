// CONFIG is injected by revise.py. This file runs only in the copied project.
const c=CONFIG;
const activate=async id=>{
 try {
  const p=await eda.dmt_EditorControl.openDocument(id);
  await eda.dmt_EditorControl.waitForDocumentReady(p);
  await eda.dmt_EditorControl.activateDocument(p);
 } catch(e){throw Error("activate "+id+": "+String(e));}
};
await activate(c.page_uuid);
const infos=await eda.dmt_Schematic.getAllSchematicsInfo();
if(!infos.some(s=>s.parentProjectUuid===c.project_id && s.name===c.schematic_name &&
 s.page.some(p=>p.uuid===c.page_uuid && p.name===c.page_name)))throw Error("project identity mismatch");
const cs=(await eda.sch_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===c.ref);
if(cs.length!==1 || cs[0].getState_SupplierId()!==c.old_part)throw Error("target mismatch");
const ds=await eda.lib_Device.searchByProperties({supplierId:c.new_part},undefined,undefined,undefined,5,1);
if(ds.length!==1)throw Error("ambiguous library");
const d=ds[0], props=d.otherProperty;
const fp=cs[0].getState_Footprint()?.name;
if(fp!=="R"+props["Supplier Footprint"])throw Error("footprint mismatch");
for(const [k,v] of Object.entries(c.approved))if(props[k]!==v)throw Error("spec mismatch "+k);
for(const k of ["Value","Tolerance","Power(Watts)","Voltage-Supply(Max)","Supplier Footprint"])
 if(!c.approved[k])throw Error("missing approval "+k);
const oldProps=cs[0].getState_OtherProperty();
for(const [k,v] of Object.entries(c.approved))if(oldProps[k]!==v)throw Error("old spec mismatch "+k);
const net=async fn=>{
 const raw=await fn(); if(!raw)throw Error("empty netlist");
 const n=JSON.parse(raw); const rows=Object.values(n.components).filter(x=>x.props?.Designator)
 .map(x=>[x.props.Designator,Object.values(x.pinInfoMap||{}).map(p=>[p.number,p.net||""]).sort()])
 .sort((a,b)=>a[0].localeCompare(b[0]));
 if(!rows.length)throw Error("empty connectivity");return JSON.stringify(rows);
};
const schNet=await net(()=>eda.sch_Netlist.getNetlist("JLCEDA"));
await activate(c.pcb_uuid);
const pcbNet=await net(()=>eda.pcb_Net.getNetlist("JLCEDA"));
const geo=async()=>JSON.stringify((await eda.pcb_PrimitiveComponent.getAll())
 .map(x=>[x.getState_Designator(),x.getState_X(),x.getState_Y(),x.getState_Rotation(),x.getState_Footprint()?.name])
 .sort((a,b)=>String(a[0]).localeCompare(String(b[0]))));
const beforeGeo=await geo();
const boards=await eda.dmt_Pcb.getAllPcbsInfo();
if(!boards.some(b=>b.uuid===c.pcb_uuid && b.parentProjectUuid===c.project_id))throw Error("PCB identity mismatch");
await activate(c.page_uuid);
const res=await eda.sch_SourcePrimitiveComponent.replace({
 projectId:c.project_id,schematicName:c.schematic_name,pageName:c.page_name,
 primitiveId:cs[0].getState_PrimitiveId(),
 libraryUuid:await eda.lib_LibrariesList.getSystemLibraryUuid(),name:d.name
});
if(!res.ok)throw Error(JSON.stringify(res));
await new Promise(r=>setTimeout(r,1200));
const after=(await eda.sch_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===c.ref);
if(after.length!==1 || after[0].getState_SupplierId()!==c.new_part)throw Error("source readback failed");
if(await net(()=>eda.sch_Netlist.getNetlist("JLCEDA"))!==schNet)throw Error("schematic connectivity changed");
const saved=await eda.sch_Document.save(); if(!saved)throw Error("schematic save failed");
await activate(c.pcb_uuid);
const imported=await eda.pcb_Document.importChanges(undefined,true);
const target=(await eda.pcb_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===c.ref);
if(!imported || target.length!==1 || target[0].getState_SupplierId()!==c.new_part)throw Error("PCB sync failed");
if(await geo()!==beforeGeo || await net(()=>eda.pcb_Net.getNetlist("JLCEDA"))!==pcbNet)throw Error("PCB geometry or connectivity changed");
const drc=await eda.pcb_Drc.check(true,false,true),rats=await eda.pcb_Document.getRatlines({limit:20});
if(drc.length || rats.total)throw Error("DRC or rats failed");
const pcbSaved=await eda.pcb_Document.save(); if(!pcbSaved)throw Error("PCB save failed");
return {ref:c.ref,old:c.old_part,newPart:c.new_part,saved,imported,pcbSaved,geometryUnchanged:true,networksUnchanged:true,drc:0,rats:0};
