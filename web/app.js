"use strict";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let cfg,study,defaults,validation,tab="overview",units="si",dirty=false,chartJobs=[];
const colors=["#07828a","#d17d44","#627fa4","#a091cd","#435d6b"];
const names={overview:["Overview","Pipeline study"],route:["Route & thermal","Route & thermal analysis"],pump:["Pumps","Pump performance"],economics:["Design economics","Diameter & life-cycle cost"],multi:["Multiphase & PVT","Fluid properties & multiphase"],validation:["Validation & export","Validation & exports"]};
const factors={
 flow:{si:[3600,"m³/h"],field:[86400/.158987294928,"bbl/d"]},
 pressure:{si:[1e-5,"barg"],field:[1/6894.757293168,"psig"]},
 differential:{si:[1e-5,"bar"],field:[1/6894.757293168,"psi"]},
 absolute:{si:[1e-5,"bara"],field:[1/6894.757293168,"psia"]},
 length:{si:[.001,"km"],field:[1/1609.344,"mi"]},
 diameter:{si:[1000,"mm"],field:[1/.0254,"in"]},
 head:{si:[1,"m"],field:[1/.3048,"ft"]},
 density:{si:[1,"kg/m³"],field:[1/16.01846337396,"lb/ft³"]},
 viscosity:{si:[1000,"cP"],field:[1000,"cP"]},
 power:{si:[1,"kW"],field:[1/.745699871582,"hp"]},
 velocity:{si:[1,"m/s"],field:[1/.3048,"ft/s"]},
 pct:{si:[100,"%"],field:[100,"%"]},
 roughness:{si:[1000,"mm"],field:[1/.0254,"in"]},
 temperature:{si:[1,"°C"],field:[1.8,"°F",32]}
};
const unit=k=>factors[k]?.[units]??[1,""];
const cv=(x,k)=>x===null||x===undefined?null:x*unit(k)[0]+(unit(k)[2]??0);
const num=(v,d=2)=>Number.isFinite(v)?v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d}):"—";
const disp=(v,k,d=2)=>num(cv(v,k),d);
const money=x=>num(x,0);
const val=(obj,path)=>path.split(".").reduce((o,p)=>o[p],obj);
const set=(obj,path,v)=>{let a=path.split("."),key=a.pop();a.reduce((o,p)=>o[p],obj)[key]=v;};
function field(path,label,k="",d=4,type="number"){
 const v=val(cfg,path),u=unit(k),shown=type==="number"?(v===null?"":Number(cv(v,k).toPrecision(10))):v;
 return '<div class="field"><label for="'+esc(path)+'">'+esc(label)+'</label><div class="input-wrap"><input id="'+esc(path)+'" type="'+type+'" '+(type==="number"?'step="any"':'')+' data-path="'+esc(path)+'" data-factor="'+u[0]+'" data-offset="'+(u[2]??0)+'" '+(u[1]?'data-unit="1"':'')+' value="'+esc(shown)+'" aria-label="'+esc(label)+'">'+(u[1]?'<span class="unit">'+esc(u[1])+'</span>':'')+'</div></div>';
}
function selectField(path,label,options){const v=val(cfg,path);return '<div class="field"><label for="'+esc(path)+'">'+esc(label)+'</label><select id="'+esc(path)+'" data-path="'+esc(path)+'">'+options.map(o=>'<option value="'+esc(o[0])+'" '+(v===o[0]?"selected":"")+'>'+esc(o[1])+'</option>').join("")+'</select></div>'}
function check(path,label){return '<label class="check"><input type="checkbox" data-path="'+esc(path)+'" '+(val(cfg,path)?"checked":"")+'>'+esc(label)+'</label>'}
function section(title,sub,body,extra=""){return '<article class="panel"><div class="panel-heading"><div><h2>'+esc(title)+'</h2>'+(sub?'<p>'+esc(sub)+'</p>':'')+'</div>'+extra+'</div>'+body+'</article>'}
function metric(label,v,k,sub="",cls="",precision=2){return '<div class="metric '+cls+'"><div class="label">'+esc(label)+'</div><strong>'+disp(v,k,precision)+' <span>'+esc(unit(k)[1])+'</span></strong><small>'+esc(sub)+'</small></div>'}
function metricRaw(label,v,sub="",cl=""){return '<div class="metric '+cl+'"><div class="label">'+esc(label)+'</div><strong>'+esc(v)+'</strong><small>'+esc(sub)+'</small></div>'}
function tag(t,c=""){return '<span class="tag '+c+'">'+esc(t)+'</span>'}
function warnings(ws,empty="No modeled screening violations."){return ws.length?'<div class="notice"><ul>'+ws.map(w=>'<li>'+esc(w)+'</li>').join("")+'</ul></div>':'<div class="notice good">'+esc(empty)+'</div>'}
function table(headers,rows){return '<div class="table-wrap"><table><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join("")+'</tr></thead><tbody>'+rows.map(r=>'<tr'+(r.best?' class="best"':'')+'>'+r.cells.map(c=>'<td>'+c+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>'}
function grid(fields){return '<div class="fields">'+fields.join("")+'</div>'}
function editableTable(path,columns,kind,extras=""){
 const rows=val(cfg,path);
 return table([...columns.map(c=>c[1]+(c[2]?" ("+unit(c[2])[1]+")":"")),""],rows.map((r,i)=>({cells:[...columns.map(c=>{
 const v=r[c[0]],u=unit(c[2]),type=c[3]||"number",d=type==="number"?(v===null?"":Number(cv(v,c[2]).toPrecision(10))):v;
 return '<input type="'+type+'" '+(type==="number"?'step="any"':'')+' aria-label="'+esc(c[1])+' row '+(i+1)+'" data-path="'+path+'.'+i+'.'+c[0]+'" data-factor="'+u[0]+'" data-offset="'+(u[2]??0)+'" value="'+esc(d)+'">';
 }),'<button class="remove" data-action="remove" data-array="'+esc(path)+'" data-index="'+i+'" aria-label="Remove row '+(i+1)+'">×</button>']})))+'<div class="actions note"><button class="smallbtn" data-action="add" data-array="'+path+'" data-kind="'+kind+'">+ Add row</button>'+extras+'</div>';
}
function chart(id,series,xlabel,ylabel,small=false){
 chartJobs.push({id,series,xlabel,ylabel});
 return '<canvas id="'+id+'" class="chart '+(small?"small":"")+'" role="img" aria-label="'+esc(ylabel+" versus "+xlabel)+'"></canvas><div class="legend">'+series.map((s,i)=>'<span><i class="swatch" data-color="'+(s.color||colors[i%colors.length])+'"></i>'+esc(s.name)+'</span>').join("")+'</div>';
}
function plot(job){
 const canvas=document.getElementById(job.id);if(!canvas)return;
 const rect=canvas.getBoundingClientRect();if(rect.width<20)return;
 const w=rect.width,h=rect.height,dpr=devicePixelRatio||1;
 canvas.width=w*dpr;canvas.height=h*dpr;const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);
 const left=64,right=15,top=13,bottom=47,pw=w-left-right,ph=h-top-bottom;
 const all=job.series.flatMap(s=>s.points).filter(p=>Number.isFinite(p[0])&&Number.isFinite(p[1]));if(!all.length)return;
 let xmin=Math.min(...all.map(p=>p[0])),xmax=Math.max(...all.map(p=>p[0])),ymin=Math.min(...all.map(p=>p[1])),ymax=Math.max(...all.map(p=>p[1]));
 if(xmin===xmax){xmin-=1;xmax+=1}if(ymin===ymax){ymin-=1;ymax+=1}
 const pad=(ymax-ymin)*.08;ymin-=pad;ymax+=pad;
 const X=x=>left+(x-xmin)/(xmax-xmin)*pw,Y=y=>top+(ymax-y)/(ymax-ymin)*ph;
 ctx.font="11px system-ui";ctx.fillStyle="#607688";ctx.strokeStyle="#e5edf0";ctx.lineWidth=1;
 const fmt=v=>Math.abs(v)>=1000000?(v/1000000).toFixed(2)+"M":Math.abs(v)>=1000?(v/1000).toFixed(1)+"k":Number(v.toPrecision(4)).toString();
 for(let i=0;i<=4;i++){const y=ymin+(ymax-ymin)*i/4,pos=Y(y);ctx.beginPath();ctx.moveTo(left,pos);ctx.lineTo(w-right,pos);ctx.stroke();ctx.textAlign="right";ctx.fillText(fmt(y),left-9,pos+3)}
 for(let i=0;i<=4;i++){const x=xmin+(xmax-xmin)*i/4,pos=X(x);ctx.beginPath();ctx.moveTo(pos,top);ctx.lineTo(pos,h-bottom);ctx.stroke();ctx.textAlign="center";ctx.fillText(fmt(x),pos,h-bottom+16)}
 ctx.textAlign="center";ctx.fillText(job.xlabel,left+pw/2,h-7);ctx.save();ctx.translate(13,top+ph/2);ctx.rotate(-Math.PI/2);ctx.fillText(job.ylabel,0,0);ctx.restore();
 ctx.save();ctx.beginPath();ctx.rect(left,top,pw,ph);ctx.clip();
 job.series.forEach((s,i)=>{const c=s.color||colors[i%colors.length];ctx.strokeStyle=c;ctx.fillStyle=c;ctx.lineWidth=2.4;ctx.lineJoin="round";ctx.lineCap="round";ctx.setLineDash(s.dash?[6,4]:[]);
 if(s.kind!=="points"){ctx.beginPath();let started=false;for(const p of s.points){if(!Number.isFinite(p[0])||!Number.isFinite(p[1])){started=false;continue}if(started)ctx.lineTo(X(p[0]),Y(p[1]));else {ctx.moveTo(X(p[0]),Y(p[1]));started=true}}ctx.stroke()}
 if(s.kind==="points"||s.markers){ctx.setLineDash([]);for(const p of s.points){if(!Number.isFinite(p[0])||!Number.isFinite(p[1]))continue;ctx.beginPath();ctx.arc(X(p[0]),Y(p[1]),4,0,2*Math.PI);ctx.fill();ctx.strokeStyle="white";ctx.lineWidth=1;ctx.stroke();ctx.strokeStyle=c;ctx.lineWidth=2.4}}
 });ctx.restore();
}
function renderCharts(){chartJobs.forEach(plot);$$("[data-color]").forEach(el=>{el.style.backgroundColor=el.dataset.color});$$("[data-width]").forEach(el=>{el.style.width=el.dataset.width+"%";el.style.backgroundColor=el.dataset.fill})}
function pressureSeries(r){
 const profile=r.profile;
 const p=profile.map(n=>[cv(n.distance_m,"length"),cv(n.pressure_pa,"pressure")]);
 const target=cv(study.case.required_pa,"pressure");
 const floor=cv(Math.max(study.case.min_pressure_pa,study.case.fluid.phase_limit_abs_pa-101325),"pressure");
 return [{name:"Unboosted / installed pumps",points:p},{name:"Outlet target (reference)",points:[[p[0][0],target],[p.at(-1)[0],target]],dash:true,color:"#d17d44"},
 {name:"Local pressure floor",points:[[p[0][0],floor],[p.at(-1)[0],floor]],dash:true,color:"#9aaeb5"}];
}
function overview(){
 const r=study.hydraulics,first=r.profile[0],lim=study.unboosted_outlet_flow_limit;
 const losses=[["Friction",r.friction_pa,colors[0]],["Fittings",r.minor_pa,colors[2]],["Elevation (signed)",r.elevation_pa,colors[1]],["Velocity change (signed)",r.kinetic_pa,colors[3]],["Installed pump gain",r.installed_boost_pa,colors[4]]];
 const sum=losses.slice(0,4).reduce((a,l)=>a+Math.abs(l[1]),0);
 const balance='<div class="pressure-split">'+losses.slice(0,4).filter(l=>Math.abs(l[1])>1).map(l=>'<span data-width="'+(Math.abs(l[1])/sum*100)+'" data-fill="'+l[2]+'"></span>').join("")+'</div>'+losses.map(l=>'<div class="balance-row"><span><i data-color="'+l[2]+'"></i>'+l[0]+'</span><strong>'+disp(l[1],"differential",3)+' '+unit("differential")[1]+'</strong></div>').join("");
 const sen=study.sensitivity,parameter=study.sensitivity_parameter,sk={flow:"flow",diameter:"diameter",roughness:"roughness",viscosity:"viscosity",density:"density",inlet_pa:"pressure",required_pa:"pressure",inlet_temperature_c:"temperature",pump_efficiency:"pct"}[parameter]||"";
 const x=sen.map(a=>cv(a.value,sk));const req=cv(study.case.required_pa,"pressure");const p=sen.map(a=>[cv(a.value,sk),cv(a.outlet_pa,"pressure")]);const valid=p.map((a,i)=>sen[i].outlet_pa>-101325?a:[a[0],null]), invalid=p.map((a,i)=>sen[i].outlet_pa<=-101325?a:[a[0],null]);
 const series=[{name:"Outlet pressure",points:valid},{name:"Target",points:[[x[0],req],[x.at(-1),req]],dash:true}];
 if(invalid.some(a=>a[1]!==null))series.push({name:"Nonphysical extrapolation",points:invalid,dash:true,color:"#8395a0"});
 return '<div class="metrics">'+metric("OUTLET PRESSURE",r.outlet_pa,"pressure","Target "+disp(study.case.required_pa,"pressure")+" "+unit("pressure")[1],r.meets_outlet?"good":"alert")+metric("TOTAL PRESSURE CHANGE",study.case.inlet_pa-r.outlet_pa,"differential","Inlet minus outlet")+metric("ADDITIONAL BOOST",r.required_boost_pa,"differential","Outlet + local floor duty",r.required_boost_pa>0?"alert":"good")+metric("ELECTRICAL POWER",r.required_electric_kw,"power","Additional booster estimate")+'</div><div class="layout"><div class="stack">'+section("Pressure profile","Ordered route, including local extrema",chart("pressure",pressureSeries(r),"Distance ("+unit("length")[1]+")","Pressure ("+unit("pressure")[1]+")"),tag(r.screening_pass?"Screening passes":"Review required",r.screening_pass?"":"warn"))+section("Sensitivity analysis","Change one parameter while holding the others constant",chart("sensitivity",series,parameter+" ("+(unit(sk)[1]||"SI")+")","Outlet pressure ("+unit("pressure")[1]+")",true)+grid([selectField("sensitivity.parameter","Parameter",[["flow","Flow"],["diameter","Uniform diameter"],["viscosity","Viscosity"],["density","Density"],["inlet_pa","Inlet pressure"],["inlet_temperature_c","Inlet temperature"],["pump_efficiency","Pump efficiency"]]),field("sensitivity.samples","Samples"),field("sensitivity.min","Minimum (SI)"),field("sensitivity.max","Maximum (SI)")]))+'</div><div class="stack">'+section("Operating inputs","Update the scenario and run the study",grid([field("case.flow","Flow rate","flow"),field("case.inlet_pa","Inlet pressure","pressure"),field("case.required_pa","Outlet target","pressure"),field("case.fluid.density","Oil density","density"),field("case.fluid.viscosity","Dynamic viscosity","viscosity"),selectField("case.friction_method","Darcy friction method",[["swamee-jain","Swamee–Jain"],["colebrook","Colebrook–White"],["haaland","Haaland"]]),field("case.pump_efficiency","Booster efficiency","pct"),field("case.motor_efficiency","Motor efficiency","pct")])+ '<div class="divider"></div>'+grid([field("case.segments.0.diameter","First segment ID","diameter"),field("case.segments.0.length","First segment length","length")])+ '<p class="note">Edit all segments, elevation and restrictions in Route &amp; thermal.</p>')+section("Pressure balance","Signed contributions, bar or psi",balance+'<div class="divider"></div><div class="balance-row"><span>Inlet velocity</span><strong>'+disp(first.velocity_m_s,"velocity",3)+' '+unit("velocity")[1]+'</strong></div><div class="balance-row"><span>Inlet Reynolds number</span><strong>'+num(first.reynolds,0)+'</strong></div><div class="balance-row"><span>Darcy friction factor</span><strong>'+(first.friction_factor===null?"Undefined":num(first.friction_factor,5))+'</strong></div>')+section("Design boundaries","Outlet-only, uniform diameter, isothermal screening",'<div class="balance-row"><span>Maximum unboosted flow</span><strong>'+ (lim===null?"Not available":disp(lim,"flow")+' '+unit("flow")[1])+'</strong></div><div class="balance-row"><span>Minimum unboosted ID</span><strong>'+ (study.unboosted_uniform_diameter_limit===null?"Not available":disp(study.unboosted_uniform_diameter_limit,"diameter")+' '+unit("diameter")[1])+'</strong></div><div class="balance-row"><span>Minimum inlet pressure</span><strong>'+disp(r.minimum_inlet_pa,"pressure")+' '+unit("pressure")[1]+'</strong></div><div class="balance-row"><span>Equivalent booster head</span><strong>'+disp(r.required_head_m,"head")+' '+unit("head")[1]+'</strong></div>'+warnings(r.warnings))+'</div></div>';
}
function route(){
 const r=study.hydraulics,p=r.profile;
 const dist=n=>cv(n.distance_m,"length");
 const temp=[{name:"Fluid temperature",points:p.map(n=>[dist(n),cv(n.temperature_c,"temperature")])}];
 const elevation=[{name:"Elevation",points:p.map(n=>[dist(n),cv(n.elevation_m,"head")]),color:"#627fa4"}];
 return '<div class="metrics">'+metric("ROUTE LENGTH",p.at(-1).distance_m,"length","Ordered pipe segments")+metric("MINIMUM PRESSURE",r.min_pa,"pressure","At "+disp(r.min_distance_m,"length")+" "+unit("length")[1])+metric("OUTLET TEMPERATURE",p.at(-1).temperature_c,"temperature",study.case.thermal?"Thermal mode enabled":"Isothermal model")+metric("MAX VELOCITY",Math.max(...r.segments.map(s=>s.velocity_m_s)),"velocity","Segment screening")+'</div><div class="stack">'+section("Route editor","Each row is a segment; diameter change and pump head at inlet, fittings loss at exit.",editableTable("case.segments",[["name","Segment","","text"],["length","Length","length"],["diameter","ID","diameter"],["roughness","Roughness","roughness"],["elevation_change","Δ elevation","head"],["minor_k","ΣK"],["ambient_c","Ambient","temperature"],["heat_transfer_u","U (W/m²K)"],["pump_head_m","Pump head","head"],["pump_efficiency","Efficiency","pct"]],"segment",'<button class="smallbtn" data-action="demo">Load 3-segment route</button><button class="smallbtn" data-action="routecsv">Import SI route CSV</button><input id="route-file" type="file" accept=".csv,text/csv" hidden>'))+
 '<div class="layout"><div class="stack">'+section("Elevation profile","Linear over each segment",chart("elevation",elevation,"Distance ("+unit("length")[1]+")","Elevation ("+unit("head")[1]+")",true))+section("Pressure profile","Check high points and pressure screening",chart("routepressure",pressureSeries(r),"Distance ("+unit("length")[1]+")","Pressure ("+unit("pressure")[1]+")"))+'</div><div class="stack">'+section("Thermal & pressure constraints","Illustrative thresholds; replace with project data.",check("case.thermal","Enable heat loss and temperature-dependent viscosity")+grid([field("case.inlet_temperature_c","Inlet temperature","temperature"),field("case.fluid.reference_temperature_c","Viscosity reference T","temperature"),field("case.fluid.viscosity_beta","Viscosity β (1/K)"),field("case.fluid.heat_capacity","Heat capacity (J/kg K)"),field("case.fluid.phase_limit_abs_pa","Phase pressure floor","absolute"),field("case.min_pressure_pa","Local minimum","pressure"),field("case.max_pressure_pa","Pressure ceiling","pressure"),field("case.max_velocity","Velocity ceiling","velocity"),field("case.steps_per_segment","Steps per segment")]))+section("Temperature profile","Constant ambient and heat transfer per segment",chart("temp",temp,"Distance ("+unit("length")[1]+")","Temperature ("+unit("temperature")[1]+")",true))+section("Screening warnings","Static-state and local pressure checks",warnings(r.warnings))+'</div></div>'+
 section("Segment results","Pressure balance and temperature by segment",table(["Segment","End distance","Outlet pressure","Friction loss","Elevation","Kinetic","Temperature"],r.segments.map(s=>({cells:[esc(s.name),disp(s.end_m,"length"),disp(s.outlet_pa,"pressure"),disp(s.friction_pa,"differential",3),disp(s.elevation_pa,"differential",3),disp(s.kinetic_pa,"differential",3),disp(s.outlet_temperature_c,"temperature")]}))))+'</div>';
}
function pumps(){
 const r=study.hydraulics,p=study.pump,points=p.points||[],curves=p.curves||[];
 const ser=curves.length?[{name:"Pump head",points:curves.map(n=>[cv(n.flow,"flow"),cv(n.pump_head,"head")])},{name:"System head",points:curves.map(n=>[cv(n.flow,"flow"),cv(n.system_head,"head")])},{name:"Operating point",kind:"points",points:points.map(o=>[cv(o.flow,"flow"),cv(o.head_m,"head")]),color:"#209a6e"}]:[];
 const first=points[0];
 return '<div class="metrics">'+metric("REQUIRED HEAD",r.required_head_m,"head","At design flow")+metric("HYDRAULIC POWER",r.required_hydraulic_kw,"power","Design-flow booster")+metric("SHAFT POWER",r.required_shaft_kw,"power","Excludes motor loss")+metric("CURVE OPERATING FLOW",first?.flow??null,"flow","First modeled intersection")+'</div><div class="layout"><div class="stack">'+section("Pump & system curves","Interpolated only within supplied data limits",ser.length?chart("pumpcurve",ser,"Flow ("+unit("flow")[1]+")","Head ("+unit("head")[1]+")"):'<div class="placeholder">No compatible curve analysis.</div>')+section("Operating points","NPSH comparison uses specified suction and margin",points.length?table(["Flow","Head","Efficiency","NPSHa","NPSHr","Power","Screen"],points.map(o=>({cells:[disp(o.flow,"flow"),disp(o.head_m,"head"),disp(o.efficiency,"pct",1)+"%",disp(o.npsha_m,"head"),disp(o.npshr_m,"head"),disp(o.electric_kw,"power"),tag(o.npsh_screen_pass&&o.pressure_screen_pass&&o.stable_intersection?"Pass":"Review",o.npsh_screen_pass&&o.pressure_screen_pass&&o.stable_intersection?"":"warn")]}))):'<div class="placeholder">No crossing in the supplied flow range.</div>')+section("Boost location screening","Single additional station at each eligible segment entrance",table(["Candidate","Distance","Head","Outlet","Minimum","Status"],study.boosters.map(o=>({cells:[esc(o.segment),disp(o.distance_m,"length"),disp(o.head_m,"head"),disp(o.outlet_pa,"pressure"),disp(o.min_pa,"pressure"),tag(o.feasible?"Pass":"Review",o.feasible?"":"warn")]}))))+'</div><div class="stack">'+section("Pump inputs","Identical pumps in series / parallel; illustrative default curve",grid([field("pump.name","Curve name","",0,"text"),field("pump.series","Series count"),field("pump.parallel","Parallel count"),field("pump.vapor_abs_pa","Absolute vapor pressure","absolute"),field("pump.npsh_margin_m","NPSH margin","head")])+warnings([p.note]))+section("Curve data","Replace example points with manufacturer data at the relevant liquid and speed.",editableTable("pump.points",[["flow","Flow","flow"],["head","Head","head"],["efficiency","η","pct"],["npshr","NPSHr","head"]],"pump"))+'</div></div>'
}
function economics(){
 const e=study.economics,b=e.best,rows=e.rows;
 const ser=[{name:"CAPEX",points:rows.map(o=>[cv(o.diameter,"diameter"),o.capex]),markers:true},{name:"Discounted OPEX",points:rows.map(o=>[cv(o.diameter,"diameter"),o.discounted_opex]),markers:true},{name:"Life-cycle cost",points:rows.map(o=>[cv(o.diameter,"diameter"),o.life_cycle_cost]),markers:true}];
 if(b)ser.push({name:"Lowest cost feasible option",kind:"points",points:[[cv(b.diameter,"diameter"),b.life_cycle_cost]],color:"#209a6e"});
 return '<div class="metrics">'+metric("LOWEST COST ID",b?.diameter??null,"diameter","Feasible options only")+metricRaw("LIFE-CYCLE COST",b?money(b.life_cycle_cost):"—",e.currency)+metricRaw("ANNUAL ENERGY",b?money(b.energy_kwh_year):"—","kWh/year")+metric("BOOST POWER",b?.electric_kw??null,"power","Selected alternative")+'</div><div class="stack"><div class="layout"><div class="stack">'+section("Cost versus internal diameter","Real discount rate; annual energy + maintenance present value",chart("cost",ser,"Internal diameter ("+unit("diameter")[1]+")","Cost (currency units)"))+section("Alternative pipe options","Illustrative internal diameters, not a catalog or market quotation.",editableTable("diameters",[["label","Option","","text"],["diameter","ID","diameter"],["pipe_cost_per_m","Pipe / m"],["installation_cost_per_m","Install / m"]],"diameter"))+'</div>'+section("Economic assumptions","Greenfield comparison: existing fixed pumps removed.",grid([field("economics.currency","Currency / source","",0,"text"),field("economics.electricity_per_kwh","Electricity / kWh"),field("economics.operating_hours","Hours per year"),field("economics.years","Project years"),field("economics.discount_rate","Real discount rate","pct"),field("economics.annual_maintenance_fraction","Maintenance / CAPEX","pct"),field("economics.pump_fixed_cost","Pump fixed cost"),field("economics.pump_cost_per_kw","Pump cost / shaft kW")])+warnings(["Illustrative cost and pressure ceilings. Replace all assumptions with project estimates and verify pipe class, pump selection and operating constraints."]))+'</div>'+section("Design comparison","Feasibility rechecked after calculated inlet boost.",table(["ID","Unboosted outlet","Boost","Power","CAPEX","Annual energy","PV OPEX","Life-cycle cost","Screen"],rows.map(o=>({best:b&&b.label===o.label,cells:[esc(o.label),disp(o.unboosted_outlet_pa,"pressure"),disp(o.boost_pa,"differential"),disp(o.electric_kw,"power"),money(o.capex),money(o.annual_energy),money(o.discounted_opex),money(o.life_cycle_cost),tag(o.feasible?"Pass":"Review",o.feasible?"":"warn")]}))))+'</div>';
}
function multiphase(){
 const m=study.multiphase,p=study.pvt;
 return '<div class="metrics">'+metric("MIXTURE DENSITY",m.density,"density","Frozen in-situ fractions")+metric("MIXTURE VISCOSITY",m.viscosity,"viscosity","Volume weighted")+metric("MIXTURE OUTLET",m.outlet_pa,"pressure","No-slip screening only")+metric("API REFERENCE DENSITY",p.reference_density,"density","At reference conditions")+'</div><div class="layout"><div class="stack">'+section("Homogeneous phase inputs","Total volumetric fractions at specified in-situ conditions must sum to 1.",editableTable("phases",[["name","Phase","","text"],["fraction","Volume fraction","pct"],["density","Density","density"],["viscosity","Viscosity","viscosity"]],"phase"))+section("Mixture pressure profile","Compare to the single-phase calculation; not a flow-regime model",chart("mixture",[{name:"Single phase",points:study.hydraulics.profile.map(n=>[cv(n.distance_m,"length"),cv(n.pressure_pa,"pressure")])},{name:"No-slip mixture",points:m.profile.map(n=>[cv(n.distance_m,"length"),cv(n.pressure_pa,"pressure")])}],"Distance ("+unit("length")[1]+")","Outlet / local pressure ("+unit("pressure")[1]+")"))+'</div><div class="stack">'+section("API gravity & property sensitivity","Separate screening estimate; not coupled PVT or flash.",grid([field("pvt.api","API gravity (°API)"),field("pvt.pressure_abs_pa","Pressure","absolute"),field("pvt.ref_pressure_abs_pa","Reference pressure","absolute"),field("pvt.temperature_c","Temperature","temperature"),field("pvt.reference_c","Reference T","temperature"),field("pvt.compressibility_pa_inv","Compressibility (1/Pa)"),field("pvt.expansion_k_inv","Thermal expansion (1/K)")])+ '<div class="divider"></div><div class="balance-row"><span>Estimated density</span><strong>'+disp(p.estimated_density,"density")+' '+unit("density")[1]+'</strong></div>')+section("Model limitations","Explicitly preliminary; no gas expansion or phase slip.",warnings(m.warnings))+'</div></div>';
}
function validations(){
 return '<div class="layout"><div class="stack">'+section("Analytic benchmarks","Independent equation and regression tests — not external HYSYS validation.",table(["Check","Computed","Reference","Unit","Result"],validation.map(v=>({cells:[esc(v.check),esc(Number(v.computed.toPrecision(8))),esc(Number(v.reference.toPrecision(8))),esc(v.unit),tag(v.pass?"PASS":"FAIL",v.pass?"":"fail")]}))))+section("External comparison","Enter a genuine reference result with the same gauge basis and scenario.",'<div class="fields"><div class="field"><label for="ref">External separator pressure (barg)</label><input id="ref" type="number" step="any" placeholder="Enter measured / HYSYS result"></div></div><div class="actions note"><button class="smallbtn" data-action="compare">Compare reference</button></div><div id="comparison" class="note"></div>'+warnings(["No vendor, HYSYS or field measurements are bundled. Do not treat analytic consistency as industrial validation."]))+'</div>'+section("Export current study","Downloads use the last successfully run scenario.",'<div class="report-list">'+[["scenario","Scenario JSON","Reusable full configuration"],["results","Study results JSON","Complete model outputs"],["profile","Pressure profile CSV","Distances, pressures and temperatures"],["economics","Diameter options CSV","Feasibility and cost breakdown"],["sensitivity","Sensitivity CSV","Parameter sweep"],["benchmarks","Benchmarks CSV","Independent comparison checks"],["print","Print / PDF","Print this report section as PDF"]].map(x=>'<button class="export-tile" data-export="'+x[0]+'"><strong>'+x[1]+'</strong><small>'+x[2]+'</small></button>').join("")+'</div>')+'</div>';
}
let solvedConfig;
function render(){chartJobs=[];$("#crumb").textContent=names[tab][0];$("#page-title").textContent=names[tab][1];$$("nav button").forEach(b=>b.classList.toggle("selected",b.dataset.tab===tab));$("#content").innerHTML=({overview,route,pump:pumps,economics,multi:multiphase,validation:validations}[tab])();requestAnimationFrame(renderCharts)}
function status(message,kind=""){$("#status").textContent=message;$("#status").className="status "+kind}
function markDirty(){dirty=true;status("Inputs changed · Run study to refresh results.","dirty")}
async function run(){
 const button=$("#run");button.disabled=true;status("Calculating hydraulic profiles and design alternatives…");
 const snapshot=structuredClone(cfg);
 try{const response=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(snapshot)});const body=await response.json();if(!response.ok)throw Error(body.error);study=body;solvedConfig=snapshot;dirty=JSON.stringify(cfg)!==JSON.stringify(snapshot);render();if(dirty)markDirty();else status("Study updated · "+study.hydraulics.profile.length+" pressure stations · "+study.economics.rows.length+" design alternatives.")}
 catch(error){status("Input / model error: "+error.message,"error")}
 finally{button.disabled=false}
}
function csv(rows){if(!rows.length)return "";const keys=Object.keys(rows[0]);const cell=v=>'"'+String(v===null?"":typeof v==="object"?JSON.stringify(v):v).replace(/"/g,'""')+'"';return [keys.map(cell).join(","),...rows.map(r=>keys.map(k=>cell(r[k])).join(","))].join("\r\n")}
function download(filename,data,mime){const a=document.createElement("a");const url=URL.createObjectURL(new Blob([data],{type:mime}));a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
function parseCSV(text){
 let rows=[],row=[],field="",quoted=false;const t=text.replace(/^\uFEFF/,"");
 for(let i=0;i<t.length;i++){let c=t[i];if(c==='"'){if(quoted&&t[i+1]==='"'){field+='"';i++}else quoted=!quoted}else if(!quoted&&c===","){row.push(field);field=""}else if(!quoted&&(c==="\n"||c==="\r")){if(c==="\r"&&t[i+1]==="\n")i++;row.push(field);if(row.some(v=>v.trim()))rows.push(row);row=[];field=""}else field+=c}
 if(quoted)throw Error("Unclosed CSV quote");row.push(field);if(row.some(v=>v.trim()))rows.push(row);if(rows.length<2)throw Error("CSV needs header and data");
 const keys=rows.shift().map(x=>x.trim());return rows.map(r=>Object.fromEntries(keys.map((k,i)=>[k,(r[i]??"").trim()]).filter(([,v])=>v!=="")));
}
document.addEventListener("input",e=>{
 const el=e.target;if(!el.dataset.path)return;
 let next;if(el.type==="checkbox")next=el.checked;else if(el.type==="number")next=el.value===""?null:(Number(el.value)-Number(el.dataset.offset||0))/Number(el.dataset.factor||1);else next=el.value;
 set(cfg,el.dataset.path,next);
 if(el.dataset.path==="sensitivity.parameter"){const ranges={flow:[0,.04],diameter:[.1,.25],viscosity:[.002,.04],density:[700,1000],inlet_pa:[1e6,4e6],inlet_temperature_c:[10,80],pump_efficiency:[.4,.95]};[cfg.sensitivity.min,cfg.sensitivity.max]=ranges[next];render()}
 markDirty()
});
document.addEventListener("click",async e=>{
 const nav=e.target.closest("[data-tab]");if(nav){tab=nav.dataset.tab;render();return}
 const btn=e.target.closest("[data-action]");if(btn){
 const action=btn.dataset.action;
 if(action==="add"){const arr=val(cfg,btn.dataset.array);const last=arr.at(-1);let newRow;
 if(btn.dataset.kind==="segment")newRow={...defaults.case.segments[0],name:"Segment "+(arr.length+1),length:1000,elevation_change:0,minor_k:0};
 if(btn.dataset.kind==="pump")newRow={flow:(last?.flow??0)+.005,head:Math.max(0,(last?.head??50)-5),efficiency:.65,npshr:4};
 if(btn.dataset.kind==="diameter")newRow={diameter:(last?.diameter??.15)+.025,pipe_cost_per_m:(last?.pipe_cost_per_m??45)+10,installation_cost_per_m:34,label:"New option"};
 if(btn.dataset.kind==="phase")newRow={name:"Additional phase",fraction:0,density:1000,viscosity:.001};
 arr.push(newRow);render();markDirty()}
 else if(action==="remove"){const arr=val(cfg,btn.dataset.array);if(arr.length<=(btn.dataset.array==="pump.points"?2:1)){status("At least the minimum number of rows must remain.","error");return}arr.splice(Number(btn.dataset.index),1);render();markDirty()}
 else if(action==="demo"){cfg.case.segments=[{...defaults.case.segments[0],name:"Rising section",length:4000,elevation_change:85,minor_k:3,heat_transfer_u:3},{...defaults.case.segments[0],name:"Valley section",length:6000,elevation_change:-65,minor_k:4,diameter:.16,heat_transfer_u:4},{...defaults.case.segments[0],name:"Separator section",length:5000,elevation_change:10,minor_k:3,diameter:.15,heat_transfer_u:3}];cfg.case.thermal=true;render();markDirty()}
 else if(action==="routecsv")$("#route-file").click();
 else if(action==="compare"){if(!$("#ref").value){$("#comparison").textContent="Enter a genuine reference pressure first.";return}try{const result=await fetch("/api/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({case:solvedConfig.case,reference_outlet_bar:Number($("#ref").value)})});const d=await result.json();if(!result.ok)throw Error(d.error);$("#comparison").textContent="Model: "+num(d.model_outlet_barg,3)+" barg. Absolute error: "+num(d.absolute_error_bar,3)+" bar. Relative error: "+(d.relative_error_percent===null?"undefined":num(d.relative_error_percent,2)+"%")+". (Last solved case.)"}catch(err){$("#comparison").textContent=err.message}}
 return}
 const exportBtn=e.target.closest("[data-export]");if(exportBtn){const k=exportBtn.dataset.export;
 if(k==="print"){window.print();return}
 const files={scenario:["scenario.json",solvedConfig],results:["study.json",study],profile:["profile.csv",study.hydraulics.profile],economics:["diameter_options.csv",study.economics.rows],sensitivity:["sensitivity.csv",study.sensitivity],benchmarks:["validation.csv",validation]};
 const [filename,data]=files[k];download(filename,filename.endsWith(".json")?JSON.stringify(data,null,2):csv(data),filename.endsWith(".json")?"application/json":"text/csv")}
});
document.addEventListener("change",async e=>{
 if(e.target.id==="route-file"&&e.target.files[0])try{const rows=parseCSV(await e.target.files[0].text());cfg.case.segments=rows.map(r=>({...defaults.case.segments[0],...Object.fromEntries(Object.entries(r).map(([k,v])=>[k,k==="name"?v:Number(v)]))}));render();markDirty()}catch(err){status("CSV error: "+err.message,"error")}
});
$("#units").addEventListener("change",e=>{units=e.target.value;render()});
$("#run").addEventListener("click",run);
$("#import-button").addEventListener("click",()=>$("#import-file").click());
$("#import-file").addEventListener("change",async e=>{if(!e.target.files[0])return;try{const raw=JSON.parse(await e.target.files[0].text());cfg=raw.case?{...structuredClone(defaults),...raw}:{...structuredClone(defaults),case:{...defaults.case,...raw}};await run()}catch(err){status("Import error: "+err.message,"error")}finally{e.target.value=""}});
let resizeTimer;window.addEventListener("resize",()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(renderCharts,100)});
(async()=>{try{[defaults,validation]=await Promise.all([fetch("/api/defaults").then(r=>r.json()),fetch("/api/validation").then(r=>r.json())]);cfg=structuredClone(defaults);await run()}catch(err){status("Unable to initialize dashboard: "+err.message,"error")}})();
