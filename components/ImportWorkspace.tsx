"use client";
import {useState} from "react";
import {Upload,Download,CheckCircle2,FileSpreadsheet} from "lucide-react";
import {columns,validateRows,parseCSV,type Aggregate} from "../lib/aggregate.mjs";
type Tab={name:string;raw:Record<string,unknown>[];accepted:Aggregate[];errors:string[]};
export default function ImportWorkspace(){
 const [tabs,setTabs]=useState<Tab[]>([]),[selected,setSelected]=useState(0),[message,setMessage]=useState(""),[published,setPublished]=useState(false);
 async function load(file:File|undefined){
  setMessage("");setTabs([]);setPublished(false);setSelected(0);
  if(!file)return;
  try{
   if(file.size>10_000_000)throw Error("Please use a file smaller than 10 MB.");
   let sheets:{name:string;raw:Record<string,unknown>[]}[];
   if(file.name.toLowerCase().endsWith(".csv"))sheets=[{name:"CSV",raw:parseCSV(await file.text())}];
   else if(/\.xlsx?$/i.test(file.name)){
    const x=await import("xlsx");const book=x.read(await file.arrayBuffer(),{type:"array"});
    sheets=book.SheetNames.map(name=>({name,raw:x.utils.sheet_to_json<Record<string,unknown>>(book.Sheets[name],{defval:""})}));
   } else throw Error("Choose a CSV or Excel file.");
   if(sheets.some(s=>s.raw.length>50000))throw Error("Please use at most 50,000 rows per tab.");
   setTabs(sheets.map(s=>({...s,...validateRows(s.raw)})));
  }catch(e){setMessage(e instanceof Error?e.message:"Unable to read file.");}
 }
 function template(){
  const blob=new Blob([columns.join(",")+"\n"],{type:"text/csv"});const url=URL.createObjectURL(blob);
  const a=document.createElement("a");a.href=url;a.download="poshan-aggregate-template.csv";a.click();URL.revokeObjectURL(url);
 }
 function publish(){
  if(!tabs.length||tabs.some(t=>t.errors.length))return;
  try{
   const all=tabs.flatMap(t=>t.accepted);
   const check=validateRows(all);
   if(check.errors.length)throw Error("Duplicate estimates across tabs. Remove duplicates and preview again.");
   localStorage.setItem("poshan-aggregates",JSON.stringify(check.accepted));setPublished(true);
   setMessage("Aggregate estimates saved in this browser. Select the source in Map explorer filters.");
  }catch(e){setMessage(e instanceof Error?e.message:"Could not save in this browser.");}
 }
 const tab=tabs[selected];
 const fields=tab?[...new Set(tab.raw.flatMap(r=>Object.keys(r)))]:[];
 return <section className="surface content-card"><h2>Aggregate import</h2><p>Preview normalized estimates from CSV or Excel. Each tab is checked independently. Only the documented aggregate fields are saved.</p>
  <div className="upload-zone"><Upload size={21}/><p>Choose a CSV or XLSX export</p><input aria-label="Aggregate estimate file" type="file" accept=".csv,.xlsx,.xls" onChange={e=>load(e.target.files?.[0])}/><button className="secondary-btn" onClick={template}><Download size={15}/> Download CSV template</button></div>
  {message&&<p className="notice" role="status">{message}</p>}
  {tab&&<div className="import-preview"><h2>Import preview</h2>
   <div className="tab-row">{tabs.map((t,i)=><button key={t.name} className={i===selected?"active":""} onClick={()=>setSelected(i)}><FileSpreadsheet size={14}/> {t.name}</button>)}</div>
   <p>{tab.raw.length} records · {tab.accepted.length} valid · {tab.errors.length} issues</p>
   <details className="audit-details"><summary>Column audit · {fields.length} fields</summary>
    <div className="table-scroll"><table className="data-table"><thead><tr><th>Column</th><th>Missing</th><th>Distinct values</th></tr></thead>
    <tbody>{fields.map(f=><tr key={f}><td>{f}</td><td>{tab.raw.filter(r=>r[f]===null||r[f]===undefined||String(r[f]).trim()==="").length}</td><td>{new Set(tab.raw.map(r=>String(r[f]??""))).size}</td></tr>)}</tbody></table></div>
    <p>Check geographic names, survey years, populations and units against the original documentation. This importer accepts the normalized aggregate schema only.</p>
   </details>
   {!!tab.errors.length&&<ul>{tab.errors.slice(0,8).map(e=><li key={e}>{e}</li>)}</ul>}
   <div className="table-scroll"><table className="data-table"><thead><tr>{columns.map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{tab.accepted.slice(0,8).map((r,i)=><tr key={i}>{columns.map(c=><td key={c}>{String(r[c as keyof Aggregate]??"—")}</td>)}</tr>)}</tbody></table></div>
   <button className="primary-btn" disabled={published||tabs.some(t=>t.errors.length)||!tabs.some(t=>t.accepted.length)} onClick={publish}><CheckCircle2 size={16}/> {published?"Saved locally":"Save validated aggregates"}</button>
  </div>}
 </section>;
}

