"use client";
import {useEffect,useState} from "react";
import {communityColumns,validateCommunity,type CommunityRow} from "../lib/community.mjs";
import {parseCSV} from "../lib/aggregate.mjs";
import {indicators} from "../lib/data";
import {Button} from "./ui/button";
import Link from "next/link";
import {api} from "../lib/poshan-api";
export function CommunityImport(){
 const [rows,setRows]=useState<CommunityRow[]>([]),[errors,setErrors]=useState<string[]>([]),[status,setStatus]=useState("");
 async function read(file?:File){
  setRows([]);setErrors([]);setStatus("");if(!file)return;
  try{
   if(file.size>10_000_000)throw Error("Use a file smaller than 10 MB.");
   let raw:Record<string,unknown>[];
   if(file.name.toLowerCase().endsWith(".csv"))raw=parseCSV(await file.text());
   else if(/\.xlsx?$/i.test(file.name)){const x=await import("xlsx");const book=x.read(await file.arrayBuffer(),{type:"array"});raw=book.SheetNames.flatMap(n=>x.utils.sheet_to_json<Record<string,unknown>>(book.Sheets[n],{defval:""}));}
   else throw Error("Choose CSV or Excel.");
   const result=validateCommunity(raw);setRows(result.accepted);setErrors(result.errors);setStatus(raw.length+" aggregate rows reviewed.");
  }catch(e){setStatus(e instanceof Error?e.message:"Could not read file.");}
 }
 function save(){try{localStorage.setItem("poshan-community",JSON.stringify(rows));setStatus("Community aggregates saved locally.");}catch{setStatus("Could not save in this browser.");}}
 function template(){const url=URL.createObjectURL(new Blob([communityColumns.join(",")+"\n"],{type:"text/csv"}));const a=document.createElement("a");a.href=url;a.download="community-aggregate-template.csv";a.click();URL.revokeObjectURL(url);}
 return <section className="surface content-card" style={{marginTop:16}}><h2>Community aggregate import</h2>
  <p>Use village-level summaries only. Groups below 10 households or 10 individuals are withheld. Review disclosure risks before sharing any results.</p>
  <div className="upload-zone"><input aria-label="Community aggregate file" type="file" accept=".csv,.xlsx,.xls" onChange={e=>read(e.target.files?.[0])}/><br/><Button variant="outline" onClick={template}>Download community template</Button></div>
  {status&&<p role="status">{status}</p>}{errors.slice(0,5).map(e=><p className="notice" key={e}>{e}</p>)}
  {!!rows.length&&<><p>{rows.length} valid aggregate rows · {errors.length} issues</p><div className="table-scroll"><table className="data-table"><thead><tr><th>Survey</th><th>Village</th><th>Indicator</th><th>Value</th></tr></thead><tbody>{rows.slice(0,6).map((r,i)=><tr key={i}><td>{r.survey}</td><td>{r.village}</td><td>{r.indicator}</td><td>{r.value}%</td></tr>)}</tbody></table></div>
  <Button disabled={!!errors.length} onClick={save}>Save community aggregates locally</Button></>}
 </section>;
}
export function CommunityView(){
 const [rows,setRows]=useState<CommunityRow[]>([]),[survey,setSurvey]=useState(""),[village,setVillage]=useState(""),[district,setDistrict]=useState("");
 useEffect(()=>{try{const r:CommunityRow[]=JSON.parse(localStorage.getItem("poshan-community")||"[]");setRows(r);const q=new URLSearchParams(location.search);const d=q.get("district")||"";setDistrict(d);const first=r.find(x=>(!d||x.district===d)&&(!q.get("village")||x.village===q.get("village"))&&(!q.get("surveySource")||x.source===q.get("surveySource")))||r.find(x=>!d||x.district===d);if(first){setSurvey(first.survey);setVillage(first.state+" / "+first.district+" / "+first.village);}}catch{}},[]);
 const surveys=[...new Set(rows.filter(r=>!district||r.district===district).map(r=>r.survey))];
 const inSurvey=rows.filter(r=>r.survey===survey&&(!district||r.district===district));
 const villages=[...new Set(inSurvey.map(r=>r.state+" / "+r.district+" / "+r.village))];
 const selected=inSurvey.filter(r=>r.state+" / "+r.district+" / "+r.village===village);
 const selectedKey=JSON.stringify(selected.map(r=>({indicator:r.indicator,sample_size:Math.min(r.households,r.individuals),value:r.value})));
 const [review,setReview]=useState<{key:string;values:Record<string,number|null>;error?:string}|null>(null);
 useEffect(()=>{
  const metrics=JSON.parse(selectedKey) as {indicator:string;sample_size:number;value:number}[];
  if(!metrics.length)return;
  let active=true;
  api.privacy(metrics).then(result=>{if(active)setReview({key:selectedKey,values:Object.fromEntries(result.results.map(r=>[r.indicator,r.suppressed?null:r.value]))})})
   .catch(()=>{if(active)setReview({key:selectedKey,values:{},error:"Community review service unavailable."})});
  return ()=>{active=false};
 },[selectedKey]);
 if(!rows.length||!surveys.length)return <div className="content-grid"><section className="surface content-card"><h2>Community survey availability</h2><div className="notice">No published community aggregates</div><p>Import reviewed village-level summaries to explore local results.</p><Link href="/surveys">Open survey workspace</Link></section><section className="surface content-card"><h2>Privacy and small groups</h2><p>Only aggregated results are displayed. Groups below the minimum size are withheld.</p></section></div>;
 return <section className="surface content-card"><div className="notice">User-provided local aggregates · unverified</div>
 <div className="draft-form"><label>Survey<select className="form-select" value={survey} onChange={e=>{setSurvey(e.target.value);setVillage("");}}>{surveys.map(s=><option key={s}>{s}</option>)}</select></label>
 <label>Village<select className="form-select" value={village} onChange={e=>setVillage(e.target.value)}><option value="">Select village</option>{villages.map(v=><option key={v}>{v}</option>)}</select></label></div>
 {selected.length>0&&<><h2>{selected[0].village}</h2><p>{selected[0].households} households · {selected[0].individuals} individuals surveyed</p>
 <div className="metric-cards">{selected.map((r,i)=><div className="surface content-card" key={i}><h4>{indicators.find(x=>x.id===r.indicator)?.name}</h4><div className="metric-number">{r.value}%</div><p>{r.population} · {r.year}</p><p>{r.source}</p></div>)}</div></>}
 </section>;
}

