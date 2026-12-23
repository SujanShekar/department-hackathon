"use client";
import {useState} from "react";
import Link from "next/link";
import {Download,Upload} from "lucide-react";
import {parseCSV} from "../lib/aggregate.mjs";
import {calculateNutrition,type NutritionRow,type NutritionResult} from "../lib/nutrition-types";
import {Button} from "./ui/button";
const columns=["kind","indicator","geography","level","parent","state","source","population","age_group","sex","year","reference","assessed","below","within","above","underweight","normal","overweight","obese","mean_bmi"];
const adultColumns=["age_years","height_cm","weight_kg","pregnant","postpartum","sex"];
function download(cols:string[],name:string){
 const url=URL.createObjectURL(new Blob([cols.join(",")+"\n"],{type:"text/csv"}));
 const a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);
}
export default function NutritionImport(){
 const [mode,setMode]=useState<"aggregate"|"adult_measurements">("aggregate");
 const [result,setResult]=useState<NutritionResult|null>(null),[message,setMessage]=useState(""),[saved,setSaved]=useState(false),[busy,setBusy]=useState(false);
 const [meta,setMeta]=useState({geography:"India",level:"national",parent:"",state:"",source:"",population:"Adults 18+",age_group:"Adults 18+",sex:"All",year:""});
 async function load(file?:File){
  setResult(null);setMessage("");setSaved(false);if(!file)return;
  setBusy(true);
  try{
   if(file.size>2_000_000)throw Error("Use a file smaller than 2 MB.");
   let raw:Record<string,unknown>[];
   if(file.name.toLowerCase().endsWith(".csv"))raw=parseCSV(await file.text());
   else if(/\.xlsx?$/i.test(file.name)){const x=await import("xlsx");const book=x.read(await file.arrayBuffer(),{type:"array"});raw=book.SheetNames.flatMap(n=>x.utils.sheet_to_json<Record<string,unknown>>(book.Sheets[n],{defval:""}));}
   else throw Error("Choose CSV or Excel.");
   if(!raw.length)throw Error("The file has no records.");
   const bool=(v:unknown)=>String(v).trim().toLowerCase()==="true"?true:String(v).trim().toLowerCase()==="false"?false:null;
   const records=raw.map(r=>({age_years:r.age_years,height_cm:r.height_cm,weight_kg:r.weight_kg,pregnant:bool(r.pregnant),postpartum:bool(r.postpartum),sex:r.sex}));
   const response=await calculateNutrition(mode==="aggregate"?{rows:raw.map(r=>Object.fromEntries(columns.map(c=>[c,r[c]??""])))}:{mode,metadata:meta,records});
   setResult(response);setMessage(response.assessments.length+" assessments calculated"+(mode==="adult_measurements"?" · "+response.excluded+" records excluded":"")+". Review before saving.");
  }catch(e){setMessage(e instanceof Error?e.message:"Import failed.");}
  finally{setBusy(false);}
 }
 async function persist(){
  if(!result)return;setBusy(true);
  try{
   let previous:NutritionRow[]=[];try{previous=JSON.parse(localStorage.getItem("poshan-nutrition")||"[]")}catch{}
   const key=(r:NutritionRow)=>[r.source,r.year,r.level,r.geography,r.parent,r.state,r.population,r.age_group,r.sex,r.kind,r.indicator].join("|");
   const merged=new Map(previous.map(r=>[key(r),r]));
   result.assessments.forEach(r=>merged.set(key(r),r));
   const checked=await calculateNutrition({rows:[...merged.values()]});
   localStorage.setItem("poshan-nutrition",JSON.stringify(checked.assessments));
   setSaved(true);setMessage("Saved calculated aggregates locally. Raw measurements were discarded.");
  }catch(e){setMessage(e instanceof Error?e.message:"Could not save.");}
  finally{setBusy(false);}
 }
 const changeMode=(m:"aggregate"|"adult_measurements")=>{setMode(m);setResult(null);setMessage("");setSaved(false)};
 return <section id="nutrition-import" className="surface content-card nutrition-import">
  <h2>Nutrient & BMI data import</h2><p>Calculate descriptive, unweighted summaries from documented aggregate counts or eligible adult measurements.</p>
  <div className="tab-row"><button className={mode==="aggregate"?"active":""} onClick={()=>changeMode("aggregate")}>Assessment counts</button>
   <button className={mode==="adult_measurements"?"active":""} onClick={()=>changeMode("adult_measurements")}>Adult height & weight</button></div>
  {mode==="aggregate"?<details className="evidence-detail"><summary>Accepted fields and definitions</summary>
   <p>Use kind biochemical or intake with a nutrient ID, adult_bmi with indicator adult_bmi, child_growth with stunting, wasting, underweight or thinness, dietary with dietary_diversity, or food_security with food_insecurity.</p>
   <p>Provide source, reference, geography, level, population, age_group, sex, year and assessed. Districts require parent. Communities also require state. For nutrient, child and dietary rows provide below and optionally within and above counts. Adult BMI requires underweight, normal, overweight and obese counts summing to assessed.</p>
   <p>Use source-defined thresholds and compatible populations. Counts must describe the same assessed sample. Community groups below ten are withheld.</p></details>:
   <><p className="analysis-note">Provide one eligible population group per file. Records require explicit pregnant and postpartum values of false. Ages below 18, missing values and measurements outside quality bounds are excluded. No identifiers are needed.</p>
    <div className="import-fields">{Object.entries(meta).map(([k,v])=><label key={k}>{k.replaceAll("_"," ")}
     {k==="level"?<select value={v} onChange={e=>setMeta({...meta,[k]:e.target.value})}>{["national","state","district","community"].map(x=><option key={x}>{x}</option>)}</select>:
      k==="age_group"?<select value={v} onChange={e=>setMeta({...meta,[k]:e.target.value})}>{["Adults 18+","Adults 18–59","Adults 60+"].map(x=><option key={x}>{x}</option>)}</select>:
      <input value={v} onChange={e=>setMeta({...meta,[k]:e.target.value})}/>}</label>)}</div></>}
  <div className="upload-zone"><Upload size={19}/><input key={mode} aria-label="Nutrition data file" type="file" accept=".csv,.xlsx,.xls" disabled={busy} onChange={e=>load(e.target.files?.[0])}/>
   <Button variant="outline" onClick={()=>download(mode==="aggregate"?columns:adultColumns,mode==="aggregate"?"nutrition-assessments.csv":"adult-measurements.csv")}><Download size={15}/> Download template</Button></div>
  {message&&<p className="notice" role="status">{message}</p>}
  {result&&<><div className="table-scroll"><table className="data-table"><thead><tr><th>Geography</th><th>Indicator</th><th>Assessed</th><th>Source</th></tr></thead>
   <tbody>{result.assessments.slice(0,10).map((r,i)=><tr key={i}><td>{r.geography}</td><td>{r.indicator}</td><td>{r.assessed}</td><td>{r.source}</td></tr>)}</tbody></table></div>
   <Button disabled={saved||busy} onClick={persist}>{saved?"Saved locally":"Save calculated aggregates"}</Button>
   {saved&&<Link className="method-link" href={"/explore?"+new URLSearchParams({source:result.assessments[0].source,year:String(result.assessments[0].year),population:result.assessments[0].population,age:result.assessments[0].age_group,sex:result.assessments[0].sex}).toString()}>Explore imported source</Link>}</>}
 </section>;
}

