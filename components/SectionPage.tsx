"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Activity,ArrowRight,BookOpen,ChartNoAxesColumnIncreasing,ChevronRight,Database,FileText,Globe2,Info,Layers3,MapPin,Users} from "lucide-react";
import ImportWorkspace from "./ImportWorkspace";
import ComparisonChart from "./ComparisonChart";
import {CommunityImport,CommunityView} from "./CommunityWorkspace";
import Module2Assessment from "./Module2Assessment";
import NutritionImport from "./NutritionImport";
import ModelCentre from "./ModelCentre";
import SurveySources from "./SurveySources";
import {demoValue,indicators,indicatorInfo,type Indicator} from "../lib/data";
import {extendedIndicators} from "../lib/nutrition-catalogue";
import {calculateNutrition,type NutritionRow,type NutritionResult} from "../lib/nutrition-types";
import type {Aggregate} from "../lib/aggregate.mjs";
type State={name:string;level:"state"};
const titles:Record<string,[string,string]>={
 community:["Community & Individual Nutrition","Individual nutrition assessment with 3D AI Fitness Avatar (Module 2) and community aggregate survey analytics."],
 ai:["AI Intelligence Centre","Review the requirements and availability of analytical models."],
 insights:["Nutrition Insights","Explore comparable indicators and regional patterns."],
 sources:["Data Sources & Methodology","Understand the provenance, definitions and limits of the data."],
 surveys:["Survey Management","Prepare aggregate imports and review survey metadata."],
 about:["About PoshanAI","India’s nutrition intelligence workspace."]
};
function Card({title,children}:{title:string;children:React.ReactNode}){return <section className="surface content-card"><h2>{title}</h2>{children}</section>}
function Insights(){
 const [indicator,setIndicator]=useState<Indicator>("stunting"),[states,setStates]=useState<State[]>([]);
 const [rows,setRows]=useState<Aggregate[]>([]),[source,setSource]=useState("demo"),[year,setYear]=useState("2024"),[population,setPopulation]=useState("Children under 5");
 const [nutrition,setNutrition]=useState<NutritionRow[]>([]),[result,setResult]=useState<NutritionResult|null>(null),[age,setAge]=useState("Under 5"),[sex,setSex]=useState("All"),[region,setRegion]=useState("Karnataka");
 useEffect(()=>{
  fetch("/geo/states.json").then(r=>r.json()).then(j=>setStates(j.features.map((f:{properties:{name:string}})=>({name:f.properties.name,level:"state"})))).catch(()=>{});
  let local:Aggregate[]=[];try{local=JSON.parse(localStorage.getItem("poshan-aggregates")||"[]");setNutrition(JSON.parse(localStorage.getItem("poshan-nutrition")||"[]"))}catch{}
  setRows(local);fetch("/api/catalogue").then(r=>r.json()).then(d=>{if(Array.isArray(d.estimates))setRows([...d.estimates,...local])}).catch(()=>{});
 },[]);
 useEffect(()=>{let live=true;
  calculateNutrition({rows:nutrition,scope:{source,year:Number(year),population,age_group:age,sex,level:"state",geography:region}})
   .then(r=>{if(live)setResult(r)}).catch(()=>{if(live)setResult(null)});
  return ()=>{live=false};
 },[nutrition,source,year,population,age,sex,region]);
 const sources=[...new Set([...rows,...nutrition].map(r=>r.source))];
 const meta=[...rows.map(r=>({...r,age_group:"Under 5",sex:"All"})),...nutrition];
 const years=[...new Set(meta.filter(r=>r.source===source).map(r=>String(r.year)))].sort().reverse();
 const populations=[...new Set(meta.filter(r=>r.source===source&&String(r.year)===year).map(r=>r.population))];
 const ages=[...new Set(meta.filter(r=>r.source===source&&String(r.year)===year&&r.population===population).map(r=>r.age_group))];
 const sexes=[...new Set(meta.filter(r=>r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age).map(r=>r.sex))];
 const references=[...new Set((result?.estimates||[]).filter(r=>r.level==="state"&&r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age&&r.sex===sex&&r.indicator===indicator&&r.value!==null).map(r=>r.reference))];
 const ranked=states.map(a=>({...a,value:source==="demo"?demoValue(a,indicator):
  (references.length>1?null:(result?.estimates.find(r=>r.level==="state"&&r.geography===a.name&&r.indicator===indicator&&r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age&&r.sex===sex)?.value??
  (sex==="All"?rows.find(r=>r.level==="state"&&r.geography===a.name&&r.indicator===indicator&&r.source===source&&String(r.year)===year&&r.population===population)?.value:null)??null))}))
  .filter((a):a is State & {value:number}=>a.value!==null).sort((a,b)=>b.value-a.value);
 const selectMeta=(r:typeof meta[number])=>{setYear(String(r.year));setPopulation(r.population);setAge(r.age_group);setSex(r.sex);
  const e=result?.estimates.find(x=>x.source===r.source&&x.year===r.year&&x.population===r.population&&x.age_group===r.age_group&&x.sex===r.sex&&x.value!==null);
  setIndicator(e?.indicator||(extendedIndicators.some(i=>i.id===r.indicator)?r.indicator:indicators.some(i=>i.id===r.indicator)?r.indicator:"stunting"));
 };
 const changeSource=(s:string)=>{setSource(s);if(s==="demo"){setYear("2024");setPopulation("Children under 5");setAge("Under 5");setSex("All");setIndicator("stunting");}else{const r=meta.find(x=>x.source===s);if(r)selectMeta(r);}};
 const trendRows=[...(result?.estimates||[]),...rows].filter(r=>r.level==="national"&&r.source===source&&r.population===population&&r.indicator===indicator&&r.value!==null&&
  ("age_group" in r?(r.age_group===age&&"sex" in r&&r.sex===sex):sex==="All"));
 const trendRefs=[...new Set(trendRows.map(r=>"reference" in r?r.reference:"legacy"))];
 const nationalTrend=source==="demo"||trendRefs.length>1?[]:trendRows.sort((a,b)=>a.year-b.year);
 return <><div className="notice">{source==="demo"?"Synthetic demonstration only. Rankings below are fictional and must not guide programme decisions.":"User-provided estimates are unverified. Review definitions and sampling methods before making comparisons."}</div>
 <div className="draft-form"><label>Data source<select className="form-select" value={source} onChange={e=>changeSource(e.target.value)}><option value="demo">Synthetic demo</option>{sources.map(s=><option key={s}>{s}</option>)}</select></label>
 {source!=="demo"&&<><label>Year<select className="form-select" value={year} onChange={e=>{const r=meta.find(x=>x.source===source&&String(x.year)===e.target.value);if(r)selectMeta(r);}}>{years.map(y=><option key={y}>{y}</option>)}</select></label>
 <label>Population<select className="form-select" value={population} onChange={e=>{const r=meta.find(x=>x.source===source&&String(x.year)===year&&x.population===e.target.value);if(r)selectMeta(r);}}>{populations.map(p=><option key={p}>{p}</option>)}</select></label>
 <label>Age group<select className="form-select" value={age} onChange={e=>{const r=meta.find(x=>x.source===source&&String(x.year)===year&&x.population===population&&x.age_group===e.target.value);if(r)selectMeta(r);}}>{ages.map(a=><option key={a}>{a}</option>)}</select></label>
 <label>Sex<select className="form-select" value={sex} onChange={e=>setSex(e.target.value)}>{sexes.map(s=><option key={s}>{s}</option>)}</select></label></>}</div>
 <div className="draft-form"><label>Indicator<select className="form-select" value={indicator} onChange={e=>setIndicator(e.target.value)}>
  {[...indicators,...extendedIndicators].map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</select></label></div>
 <div className="content-grid"><Card title="State comparison"><p>{indicatorInfo(indicator).name} by state · {source==="demo"?"synthetic demo":"assessed sample"}</p>
 {ranked.length>0&&<ComparisonChart data={ranked.slice(0,8)}/>}
 <div className="ranking">{ranked.slice(0,8).map(a=><div className="rank-row" key={a.name}><span>{a.name}</span><strong>{a.value.toFixed(1)}%</strong><i><em style={{width:a.value+"%"}}/></i></div>)}</div></Card>
 <Card title="Programme planning"><p>{source!=="demo"&&ranked.length?"Review the selected measure for "+ranked[0].name+" ("+ranked[0].value.toFixed(1)+"%) with local teams. Check sampling uncertainty and local context before prioritising interventions.":"Use verified, comparable estimates to identify areas for further assessment. Review sampling uncertainty and local context before prioritising interventions."}</p>
 <label className="risk-select">Region<select className="form-select" value={region} onChange={e=>setRegion(e.target.value)}>{states.map(s=><option key={s.name}>{s.name}</option>)}</select></label>
 {(result?.insights||[]).filter(i=>i.indicator===indicator).map(i=><div className="insight-item" key={i.indicator}><strong>{i.region}: {Math.abs(i.difference).toFixed(1)} percentage points {i.difference>0?"higher":"lower"} than {i.comparison}</strong>
  <p>{i.value}% vs {i.comparison_value}% · {i.source} · {i.year}</p><details className="evidence-detail"><summary>Reference</summary><p>{i.reference}</p></details></div>)}
 {references.length>1&&<p>Multiple references are present. Regional ranking is unavailable until definitions are harmonised.</p>}
 <p>{nationalTrend.length>1?"Available national observations":"Historical comparisons require at least two compatible survey years."}</p>
 {nationalTrend.length>1&&<ul>{nationalTrend.map((r,i)=><li key={i}>{r.year} · {r.value}%</li>)}</ul>}
 <p>Food-group consumption is unavailable in the current indicator catalogue.</p><Link href="/sources">Read methodology</Link></Card></div></>;
}
function Surveys(){
 const [drafts,setDrafts]=useState<string[]>([]),[name,setName]=useState(""),[location,setLocation]=useState("");
 useEffect(()=>{try{setDrafts(JSON.parse(localStorage.getItem("poshan-drafts")||"[]"))}catch{}},[]);
 function save(e:React.FormEvent){e.preventDefault();if(!name.trim()||!location.trim())return;const next=[...drafts,name.trim()+" · "+location.trim()];setDrafts(next);localStorage.setItem("poshan-drafts",JSON.stringify(next));setName("");setLocation("");}
 return <><div className="notice">Local prototype workspace. Do not enter personal or individual health records. Imports remain in this browser.</div>
 <NutritionImport/><ImportWorkspace/><CommunityImport/><div className="surface content-card" style={{marginTop:16}}><h2>Survey drafts</h2><form className="draft-form" onSubmit={save}>
 <label>Survey name<input required value={name} onChange={e=>setName(e.target.value)} placeholder="Community survey"/></label>
 <label>Geography<input required value={location} onChange={e=>setLocation(e.target.value)} placeholder="State / district / village"/></label>
 <button className="primary-btn">Create draft</button></form>
 {drafts.map((d,i)=><p key={i}>{d}</p>)}</div></>;
}
function CommunityHub(){
 const [mode,setMode]=useState<"individual"|"aggregates">("individual");
 useEffect(()=>{
  const q=new URLSearchParams(window.location.search);
  if(q.get("village")||q.get("district"))setMode("aggregates");
 },[]);
 return <>
  <div className="tab-row">
   <button type="button" className={mode==="individual"?"active":""} onClick={()=>setMode("individual")}>Individual Assessment &amp; 3D Avatar (Module 2)</button>
   <button type="button" className={mode==="aggregates"?"active":""} onClick={()=>setMode("aggregates")}>Community Aggregate Surveys</button>
  </div>
  {mode==="individual"?<Module2Assessment/>:<CommunityView/>}
 </>;
}
export default function SectionPage({section}:{section:string}){
 const [title,subtitle]=titles[section];
 return <main className="content-page"><div className="breadcrumb"><Link href="/">Home</Link><ChevronRight size={14}/>{title}</div>
 <div className="hero"><div><div className="eyebrow"><span className="eyebrow-line"/> POSHANAI WORKSPACE</div><h1>{title}</h1><p>{subtitle}</p></div></div>
 {section==="ai"&&<ModelCentre/>}
 {section==="insights"&&<Insights/>}
 {section==="surveys"&&<Surveys/>}
 {section==="community"&&<CommunityHub/>}
 {section==="sources"&&<SurveySources/>}
 {section==="about"&&<div className="content-grid"><Card title="PoshanAI"><p>Understand Nutrition. Discover Patterns. Improve Communities.</p><p>PoshanAI is a map-led prototype for exploring nutrition indicators and geographic differences.</p></Card><Card title="Prototype scope"><p>The application uses illustrative data until verified aggregate estimates are supplied. Clinical interpretation and model results require validated data and review.</p></Card></div>}
 </main>;
}

