"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Activity,Apple,ArrowUpRight,Beaker,BookOpen,ChevronDown,HeartPulse,Info,Leaf,Scale,Utensils} from "lucide-react";
import {Cell, Pie, PieChart, ResponsiveContainer, Tooltip} from "recharts";
import {nutrients,bmiCategories,nutrientForIndicator} from "../lib/nutrition-catalogue";
import {indicators,type Area} from "../lib/data";
import type {NutritionResult,NutritionRow} from "../lib/nutrition-types";
import ComparisonChart from "./ComparisonChart";
import {extendedIndicators} from "../lib/nutrition-catalogue";
type Props={area:Area;indicator:string;onIndicator:(id:string)=>void;source:string;year:string;population:string;age:string;sex:string;analysis:NutritionResult|null;error:string;childValue:(a:Area,i:string)=>number|null;onGroup:(g:"adult"|"under5"|"5-19")=>void;onArea:(a:Area)=>void};
function pct(v:number|null|undefined){return v==null?"—":v.toFixed(1)+"%";}
function Detail({row}:{row?:NutritionRow}){
 return <div className="detail-meta">{row?<><span>{row.assessed.toLocaleString()} assessed{row.below!=null?" · "+row.below.toLocaleString()+" below":""}</span><span>{row.population} · {row.year}</span><details><summary>Evidence & source</summary><p>{row.source}</p><p>{row.reference}</p><p>Unweighted assessed sample.</p></details></>:<span>Insufficient data to assess</span>}</div>;
}
function Donut({values,selected,onSelect}:{values:{name:string;value:number;color:string;id:string;count?:number}[];selected?:string;onSelect?:(id:string)=>void}){
 const total=values.reduce((s,v)=>s+v.value,0);
 return <div className="donut-layout">
  <div className="donut-chart"><ResponsiveContainer width="100%" height={180}><PieChart>
   <Pie data={values} dataKey="value" nameKey="name" innerRadius="62%" outerRadius="91%" paddingAngle={2} stroke="none" onClick={(_,i)=>onSelect?.(values[i].id)}>
    {values.map(v=><Cell key={v.id} fill={v.color} opacity={!selected||selected===v.id?1:.45}/>)}
   </Pie><Tooltip formatter={v=>String(v)+"%"}/>
  </PieChart></ResponsiveContainer><div className="donut-center">Distribution</div></div>
  <div className="donut-legend">{values.map(v=><button key={v.id} onClick={()=>onSelect?.(v.id)} className={selected===v.id?"active":""}><i style={{background:v.color}}/><span>{v.name}{v.count!=null&&<small>{v.count.toLocaleString()} adults</small>}</span><strong>{pct(v.value)}</strong></button>)}</div>
  <span className="sr-only">Total {total}%</span>
 </div>;
}
export default function NutritionDashboard({area,indicator,onIndicator,source,year,population,age,sex,analysis,error,childValue,onGroup,onArea}:Props){
 const fromMap=nutrientForIndicator(indicator);
 const [nutrient,setNutrient]=useState<string>("iron"),[mode,setMode]=useState<"biochemical"|"intake">("biochemical");
 const [all,setAll]=useState(false),[tab,setTab]=useState<"child"|"adult">("child");
 useEffect(()=>{
  if(fromMap){setNutrient(fromMap.id);setMode(indicator.includes("_intake")?"intake":"biochemical");}
  if(indicator.startsWith("bmi_"))setTab("adult");
  if(indicators.some(i=>i.id===indicator)||indicator==="thinness")setTab("child");
 },[indicator,fromMap]);
 const rows=(analysis?.assessments||[]).filter(r=>r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age&&r.sex===sex&&
  r.level===area.level&&r.geography===area.name&&(!["district","community"].includes(area.level)||r.parent===area.parent)&&(area.level!=="community"||r.state===area.state));
 const get=(kind:string,id:string)=>rows.find(r=>r.kind===kind&&r.indicator===id);
 const focusNutrient=(id:string,m:"biochemical"|"intake"=mode)=>{
  if(id==="protein"&&m==="biochemical")m="intake";
  setNutrient(id);setMode(m);onIndicator(id+(m==="biochemical"?"_status":"_intake"));
 };
 const adult=get("adult_bmi","adult_bmi");
 const child=age==="5–19"?[{id:"thinness",name:"BMI-for-age thinness",value:childValue(area,"thinness"),color:"#548b68"}]:
  indicators.map((i,n)=>({id:i.id,name:i.name,value:childValue(area,i.id),color:["#548b68","#d3a253","#c97869"][n]}));
 const scopeLabel=area.name+" · "+population+" · "+year;
 const risk=nutrients.find(n=>n.id===nutrient)||nutrients[0];
 const insights=(analysis?.insights||[]).filter(i=>i.region===area.name&&i.source===source&&String(i.year)===year);
 const candidates=(analysis?.estimates||[]).filter(r=>r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age&&r.sex===sex&&r.indicator===indicator&&r.value!==null&&
  (area.level==="national"?r.level==="state":area.level==="state"?r.level==="district"&&r.parent===area.name:false));
 const references=[...new Set(candidates.map(r=>r.reference))];
 const better=extendedIndicators.find(i=>i.id===indicator)?.higherBetter;
 const ranked=(references.length===1?candidates:[]).map(r=>({name:r.geography,value:r.value!,level:r.level,parent:r.parent})).sort((a,b)=>better?a.value-b.value:b.value-a.value).slice(0,8);
 return <div id="nutrition-analysis" className="nutrition-dashboard">
  <div className="dashboard-intro"><div><div className="eyebrow"><span className="eyebrow-line"/> NUTRITION INTELLIGENCE</div><h2>Nutrition analysis</h2><p>{scopeLabel} · {sex}</p></div>
   <Link className="method-link" href="/surveys#nutrition-import">Import measurements <ArrowUpRight size={15}/></Link></div>
  {source==="demo"&&<div className="notice dashboard-notice"><Info size={17}/> Synthetic child-growth demo. Nutrient and adult results require additional data.</div>}
  {error&&<div className="notice" role="status">Analytics service unavailable. {error}</div>}
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><Beaker size={20}/></span><div><h2>Nutrient Deficiency Analysis</h2><p>Biochemical status and dietary intake are assessed separately.</p></div></div>
   <div className="tab-row"><button className={mode==="biochemical"?"active":""} onClick={()=>{setMode("biochemical");if(nutrient!=="protein")focusNutrient(nutrient,"biochemical")}}>Measured status</button>
    <button className={mode==="intake"?"active":""} onClick={()=>focusNutrient(nutrient,"intake")}>Nutrient intake</button></div>
   <div className="nutrient-grid">{(all?nutrients:nutrients.slice(0,3)).map(n=>{
    const row=get(mode,n.id);const selected=nutrient===n.id;
    return <article className={"nutrient-card "+(selected?"chosen":"")} key={n.id}>
     <button className="nutrient-title" onClick={()=>focusNutrient(n.id)}><span className="nutrient-symbol">{n.name.slice(0,2)}</span><strong>{n.name}</strong><ArrowUpRight size={14}/></button>
     <div className={"nutrient-value "+(row?"":"unavailable")}>{row?pct(row.percentages?.below):"—"}</div>
     <div className="card-caption">{row?(mode==="biochemical"?"Below biochemical reference":"Intake below reference"):"Insufficient data to assess"}</div>
     <Detail row={row}/>
    </article>;
   })}</div>
   <button className="text-button" onClick={()=>setAll(!all)}>{all?"Show fewer nutrients":"View all "+nutrients.length+" nutrients"} <ChevronDown size={15}/></button>
  </section>
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><Leaf size={20}/></span><div><h2>Nutritional Adequacy – Nutrients Our Population Gets Enough Of</h2><p>Within-range values require an explicit, documented reference.</p></div></div>
   <div className="adequacy-list">{nutrients.map(n=>{
    const row=get(mode,n.id);const p=row?.percentages;return <button key={n.id} className="adequacy-row" onClick={()=>focusNutrient(n.id)}>
     <span>{n.name}</span>{p?<><i className="stacked-bar"><em style={{width:(p.below||0)+"%",background:"#c97869"}}/><em style={{width:(p.within||0)+"%",background:"#639574"}}/><em style={{width:(p.above||0)+"%",background:"#d5a453"}}/></i><strong>{pct(p.within)} within</strong>
      <small className="adequacy-values">Below {pct(p.below)} · Within {pct(p.within)} · Above {pct(p.above)}</small></>:<><i className="empty-bar"/><small>Data unavailable</small></>}
    </button>;
   })}</div><div className="bar-key"><span><i className="key-low"/>Below</span><span><i className="key-within"/>Within</span><span><i className="key-above"/>Above</span></div>
   <p className="analysis-note">Blank portions are unclassified or unavailable. Intake below a reference alone does not establish biochemical deficiency.</p>
  </section>
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><Scale size={20}/></span><div><h2>Population Nutritional Status</h2><p>Adult BMI and child growth use separate reference standards.</p></div></div>
   <div className="tab-row"><button className={tab==="adult"?"active":""} onClick={()=>{setTab("adult");onGroup("adult")}}>Adult BMI</button>
    <button className={tab==="child"?"active":""} onClick={()=>{setTab("child");onGroup(age==="5–19"?"5-19":"under5")}}>Child growth</button></div>
   {tab==="adult"?(adult?<><Donut values={bmiCategories.map(b=>{const key=b.id.replace("bmi_","") as "underweight"|"normal"|"overweight"|"obese";return {id:b.id,name:b.name,color:b.color,value:adult.percentages?.[key]||0,count:adult[key]}})} selected={indicator} onSelect={onIndicator}/>
    <div className="status-stat"><strong>{adult.assessed.toLocaleString()}</strong> adults assessed <span>· Average BMI {adult.mean_bmi==null?"unavailable":adult.mean_bmi.toFixed(1)+" kg/m²"}</span></div><Detail row={adult}/></>:
    <div className="empty-analysis"><Scale size={22}/><strong>Insufficient data to assess adult BMI</strong><p>Import eligible adult height and weight or documented BMI category counts.</p></div>):
    <><div className="tab-row age-tabs"><button className={age!=="5–19"?"active":""} onClick={()=>onGroup("under5")}>Under 5</button><button className={age==="5–19"?"active":""} onClick={()=>onGroup("5-19")}>Ages 5–19</button></div>
    <div className="child-stats">{child.map(c=><button className="child-stat" key={c.id} onClick={()=>onIndicator(c.id)}><Activity size={18}/><span>{c.name}</span><strong>{pct(c.value)}</strong></button>)}
     <p className="analysis-note">Under-five indicators may overlap. Age- and sex-specific WHO references are required. Ages 5–19 require separately assessed growth estimates.</p></div></>}
   <details className="evidence-detail"><summary>Classification reference</summary><p>Raw measurements use international adult BMI categories underweight &lt;18.5, normal 18.5–&lt;25, overweight 25–&lt;30 and obesity ≥30 kg/m². Pregnancy, postpartum and records outside the quality bounds are excluded. Imported counts use the reference supplied with the source.</p>
    <a href="https://www.who.int/docs/default-source/nutritionlibrary/events/9789241505529-eng.pdf">WHO BMI definitions <ArrowUpRight size={13}/></a>
    <a href="https://www.who.int/tools/child-growth-standards">WHO child growth standards <ArrowUpRight size={13}/></a></details>
  </section>
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><HeartPulse size={20}/></span><div><h2>Potential Health Risks Associated With Nutrient Deficiencies</h2><p>General evidence for {risk.name}. These are not observed disease rates in {area.name}.</p></div></div>
   <label className="risk-select">Nutrient <select className="form-select" value={nutrient} onChange={e=>focusNutrient(e.target.value)}>{nutrients.map(n=><option key={n.id} value={n.id}>{n.name}</option>)}</select></label>
   <div className="risk-card"><div className="risk-icon"><HeartPulse size={22}/></div><div><h3>{risk.name}</h3><p>{risk.role}</p><p><strong>Potential association</strong> · {risk.risk}</p>
    <details className="evidence-detail"><summary>Population considerations & evidence</summary><p>{risk.groups}</p><a href={risk.url} target="_blank" rel="noreferrer">Read source evidence <ArrowUpRight size={14}/></a></details></div></div>
  </section>
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><Utensils size={20}/></span><div><h2>Dietary Pattern Analysis</h2><p>Source-defined diversity and food-security measures.</p></div></div>
   <div className="nutrient-grid">{[["dietary","dietary_diversity","Low dietary diversity"],["food_security","food_insecurity","Food insecurity"]].map(([kind,id,name])=>{
    const row=get(kind,id);return <article className="nutrient-card" key={id}><button className="nutrient-title" onClick={()=>onIndicator(id)}><Apple size={18}/><strong>{name}</strong></button><div className="nutrient-value">{pct(row?.percentages?.below)}</div><Detail row={row}/></article>;
   })}</div>
  </section>
  <section className="analysis-section surface">
   <div className="analysis-heading"><span className="title-icon"><BookOpen size={20}/></span><div><h2>Understanding India’s Nutrition</h2><p>Descriptive insights from comparable assessed samples.</p></div></div>
   {insights.length?insights.slice(0,6).map((i,n)=><article className="insight-item" key={n}><strong>{i.region} has a {Math.abs(i.difference).toFixed(1)} percentage-point {i.difference>0?"higher":"lower"} value than {i.comparison}.</strong>
    <p>{i.indicator.replaceAll("_"," ")} · {pct(i.value)} vs {pct(i.comparison_value)} · {i.source}, {i.year}</p>
    <details className="evidence-detail"><summary>Calculation & reference</summary><p>{i.reference}. Difference of unweighted sample percentages. No significance test was performed.</p></details></article>):
    <div className="empty-analysis"><strong>No comparable assessment available</strong><p>Import matching regional and national assessments with the same reference, year and population to generate insights.</p></div>}
   {!!ranked.length&&<div className="regional-ranking"><h3>Regional comparison</h3><p className="analysis-note">{better?"Lower within-range values":"Higher values"} for the selected measure. Unweighted sample percentages.</p>
    <ComparisonChart data={ranked}/><div className="ranking-links">{ranked.map(r=><button key={r.name} onClick={()=>onArea({name:r.name,level:r.level,parent:r.parent})}>{r.name} · {pct(r.value)} <ArrowUpRight size={13}/></button>)}</div></div>}
  </section>
 </div>;
}

