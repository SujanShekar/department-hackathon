"use client";
import {useEffect,useState} from "react";
import {api,type Metadata,type Prediction,type ClusterResult} from "../lib/poshan-api";
const clusterFields=["child_stunting_pct","child_wasting_pct","child_anaemia_pct","women_bmi_below_normal_pct","women_overweight_obese_pct","improved_sanitation_pct"];
const name=(s:string)=>s.replace(/_pct$/,"").replaceAll("_"," ");
export default function ModelCentre(){
 const [meta,setMeta]=useState<Metadata|null>(null),[error,setError]=useState(""),[tab,setTab]=useState<"prediction"|"cluster">("prediction");
 const [values,setValues]=useState<Record<string,string>>({}),[prediction,setPrediction]=useState<Prediction|null>(null),[cluster,setCluster]=useState<ClusterResult|null>(null),[busy,setBusy]=useState(false);
 useEffect(()=>{let active=true;api.metadata().then(m=>{if(active){setMeta(m);setValues(Object.fromEntries(Object.entries(m.regression.feature_medians).map(([k,v])=>[k,String(v)])))}}).catch(()=>{if(active)setError("Model service unavailable.")});return ()=>{active=false}},[]);
 const fields=tab==="prediction"?meta?.regression.features||[]:clusterFields;
 async function submit(e:React.FormEvent){
  e.preventDefault();setError("");setBusy(true);
  const input=Object.fromEntries(fields.map(f=>[f,Number(values[f])]));
  try{if(tab==="prediction")setPrediction(await api.predict(input));else setCluster(await api.cluster(input))}
  catch{setError("The model service could not evaluate these inputs.")}finally{setBusy(false)}
 }
 return <><div className="tab-row"><button className={tab==="prediction"?"active":""} onClick={()=>setTab("prediction")}>Prediction and classification</button>
 <button className={tab==="cluster"?"active":""} onClick={()=>setTab("cluster")}>District clustering</button></div>
 <section className="surface content-card"><h2>District aggregate models</h2><p>Explore statistical estimates for district-level indicators. These outputs do not diagnose individuals.</p>
 {error&&<p role="alert">{error}</p>}{!meta&&!error&&<p>Loading model metadata…</p>}
 {meta&&<form onSubmit={submit}><p>{tab==="prediction"?"Initial inputs use the saved training feature medians. Edit them to explore a district scenario.":"Enter district indicator percentages to evaluate a pattern assignment."}</p><div className="import-fields">{fields.map(f=><label key={f}>{name(f)} (%)
  <input type="number" min="0" max="100" step="any" required value={values[f]??""} onChange={e=>{setValues({...values,[f]:e.target.value});setPrediction(null);setCluster(null)}}/></label>)}</div>
 <button className="primary-btn" disabled={busy}>{busy?"Evaluating…":"Run model"}</button></form>}
 {tab==="prediction"&&prediction&&<div className="content-grid"><article className="surface content-card"><h3>ML estimate · ExtraTrees</h3>
 <p>{prediction.regression.predicted_value}% predicted child stunting</p><p>90% interval {prediction.regression.prediction_interval_90.lower}%–{prediction.regression.prediction_interval_90.upper}%</p>
 <p>RMSE {prediction.regression.metrics.rmse} · MAE {prediction.regression.metrics.mae} · R² {prediction.regression.metrics.r2}</p></article>
 <article className="surface content-card"><h3>Classification · Random Forest</h3><p>{prediction.classification.predicted_who_tier}</p>
 <p>{prediction.classification.reference_standard}</p>{Object.entries(prediction.classification.class_probabilities).map(([k,v])=><p key={k}>{k} · {(v*100).toFixed(1)}%</p>)}
 <p>Macro precision {prediction.classification.metrics.macro_precision} · recall {prediction.classification.metrics.macro_recall} · F1 {prediction.classification.metrics.macro_f1}</p></article></div>}
 {tab==="cluster"&&cluster&&<div className="notice"><b>{cluster.profile.label}</b><p>{cluster.profile.district_count} districts in saved group</p>
 {Object.entries(cluster.profile.mean_indicators).map(([k,v])=><p key={k}>{name(k)} · {v==null?"—":v+"%"}</p>)}</div>}
 </section>
 {meta&&<section className="overview"><h2>Saved district pattern groups</h2><div className="metric-cards">{meta.clustering.profiles.map(p=><article className="surface content-card" key={p.cluster_id}><h3>{p.label}</h3><p>{p.district_count} districts</p>
 {Object.entries(p.mean_indicators).map(([k,v])=><p key={k}>{name(k)} · {v==null?"—":v+"%"}</p>)}</article>)}</div></section>}</>;
}
