"use client";
import {useEffect,useMemo,useState,useCallback} from "react";
import Link from "next/link";
import {useRouter} from "next/navigation";
import {Map as MapIcon,MapPin,Globe2,Layers3,Info,ArrowRight,ArrowUpRight,FileText,Search,ChevronRight,Activity,SlidersHorizontal,ChevronDown} from "lucide-react";
import GeoMap from "./GeoMap";
import {national,type Area,type Indicator} from "../lib/data";
import {mapBands} from "../lib/nutrition-catalogue";
import {api,nfhsIndicators,programmeIndicators,cnnsIndicators,numberOrNull,type Overview,type StateList,type CnnsList,type StateProfile,type DistrictProfile,type DistrictGeo,type Metadata,type Prediction,type ClusterResult,type CnnsPanel} from "../lib/poshan-api";

function useResource<T>(key:string|null,load:()=>Promise<T>){
 const [result,setResult]=useState<{key:string;data?:T;error?:string}|null>(null);
 useEffect(()=>{if(!key)return;let active=true;
  load().then(data=>{if(active)setResult({key,data})}).catch(e=>{if(active)setResult({key,error:e instanceof Error?e.message:"Service unavailable"})});
  return ()=>{active=false};
 // The key identifies the request.
 // eslint-disable-next-line react-hooks/exhaustive-deps
 },[key]);
 return result?.key===key?result:null;
}
const canonical=(name:string)=>name==="Delhi"?"NCT Delhi":name==="Dadra and Nagar Haveli and Daman and Diu"?"Dadra & Nagar Haveli and Daman & Diu":name;
const fmt=(v:unknown)=>numberOrNull(v)===null?"—":numberOrNull(v)!.toFixed(1)+"%";
const label=(id:string)=>nfhsIndicators.find(i=>i[0]===id)?.[1]||programmeIndicators.find(i=>i[0]===id)?.[1]||cnnsIndicators.find(i=>i[0]===id)?.[1]||id;
const featureLabel=(id:string)=>id.replace(/_pct$/,"").replaceAll("_"," ");
type Props={initialArea?:Area;profile?:boolean;selection?:{indicator?:string}};
export default function SurveyExplorer({initialArea=national,profile=false,selection}:Props){
 const router=useRouter();
 const [area,setArea]=useState<Area>(initialArea);
 const [indicator,setIndicator]=useState<string>([...nfhsIndicators,...programmeIndicators,...cnnsIndicators].some(i=>i[0]===selection?.indicator)?selection!.indicator!:"child_stunting_pct");
 const [query,setQuery]=useState(""),[search,setSearch]=useState(false),[filters,setFilters]=useState(false);
 const [lookup,setLookup]=useState("");
 useEffect(()=>{const timer=setTimeout(()=>setLookup(query.trim()),180);return ()=>clearTimeout(timer)},[query]);
 const locations=useResource<{locations:Area[]}>(lookup.length>=2?"locations:"+lookup:null,()=>api.locations(lookup));
 const [prediction,setPrediction]=useState<{key:string;data?:Prediction;error?:string}|null>(null);
 const [assignment,setAssignment]=useState<{key:string;data?:ClusterResult;error?:string}|null>(null);
 const cnns=cnnsIndicators.some(i=>i[0]===indicator);
 const overview=useResource<Overview>("overview",api.overview);
 const metadata=useResource<Metadata>("metadata",api.metadata);
 const stateList=useResource<StateList>(cnns?null:"states:"+indicator,()=>api.states(indicator));
 const cnnsList=useResource<CnnsList>(cnns?"cnns:"+indicator:null,()=>api.cnns(indicator));
 const stateName=area.level==="state"?canonical(area.name):area.level==="district"?canonical(area.parent||""):null;
 const state=useResource<StateProfile>(stateName?"state:"+stateName:null,()=>api.state(stateName!));
 const geo=useResource<DistrictGeo>(stateName?"geo:"+stateName:null,()=>api.geo(stateName!));
 const districtKey=area.level==="district"?(area.geoKey||state?.data?.districts.find(d=>d.district===area.name||((area.name==="Mysuru")&&d.district==="Mysore"))?.geo_key):null;
 const district=useResource<DistrictProfile>(districtKey?"district:"+districtKey:null,()=>api.district(districtKey!));
 const mapGeo=useMemo(()=>{
  if(!geo?.data)return null;
  return {...geo.data,features:geo.data.features.map(f=>({...f,properties:{...f.properties,name:f.properties.district}}))};
 },[geo?.data]);
 const choose=useCallback((a:Area)=>{
  if(a.level==="state")setArea({name:canonical(a.name),level:"state"});
  else setArea(a);
  setQuery("");setSearch(false);
 },[]);
 const value=useCallback((a:Area,id:Indicator):number|null=>{
  if(cnnsIndicators.some(i=>i[0]===id)){
   if(a.level==="national")return numberOrNull(cnnsList?.data?.national?.value);
   if(a.level==="state")return numberOrNull(cnnsList?.data?.states.find(r=>canonical(r.state)===canonical(a.name))?.value);
   return null;
  }
  if(a.level==="national")return numberOrNull(overview?.data?.kpis[id]?.nfhs5_total);
  if(a.level==="state")return numberOrNull(stateList?.data?.states.find(r=>r.state===canonical(a.name))?.nfhs5_total ?? (state?.data?.state===canonical(a.name)?state.data.indicators[id]?.nfhs5_total:null));
  if(a.level==="district"){
   const row=state?.data?.districts.find(r=>a.geoKey?r.geo_key===a.geoKey:r.district===a.name&&r.state===a.parent);
   return numberOrNull(row?.[id]);
  }
  return null;
 },[cnnsList?.data,overview?.data,stateList?.data,state?.data]);
 const current=value(area,indicator);
 const observation=area.level==="national"?overview?.data?.kpis[indicator]:area.level==="state"?state?.data?.indicators[indicator]:undefined;
 const contextPanel: CnnsPanel|undefined=area.level==="national"?overview?.data?.cnns_national:area.level==="district"?district?.data?.state_level_cnns_context:state?.data?.cnns_deficiencies;
 const nationalInsights=overview?.data?.cnns_national.insights;
 const selectedRow=district?.data?.indicators;
 const predictDistrict=async()=>{
  if(!selectedRow||!metadata?.data||!districtKey)return;
  const features=metadata.data.regression.features;
  try{const data=await api.predict(Object.fromEntries(features.map(f=>[f,numberOrNull(selectedRow[f])])));setPrediction({key:districtKey,data})}
  catch(e){setPrediction({key:districtKey,error:String(e)})}
 };
 useEffect(()=>{
  if(!districtKey||!selectedRow||!metadata?.data)return;
  let active=true;
  const features=metadata.data.regression.features;
  api.predict(Object.fromEntries(features.map(f=>[f,numberOrNull(selectedRow[f])])))
   .then(data=>{if(active)setPrediction({key:districtKey,data})}).catch(e=>{if(active)setPrediction({key:districtKey,error:String(e)})});
  return ()=>{active=false};
 },[districtKey,selectedRow,metadata?.data]);
 const assign=async()=>{
  if(!selectedRow||!districtKey)return;
  const fields=["child_stunting_pct","child_wasting_pct","child_anaemia_pct","women_bmi_below_normal_pct","women_overweight_obese_pct","improved_sanitation_pct"];
  if(fields.some(f=>numberOrNull(selectedRow[f])===null)){setAssignment({key:districtKey,error:"Cluster inputs are incomplete."});return;}
  try{const data=await api.cluster(Object.fromEntries(fields.map(f=>[f,numberOrNull(selectedRow[f])!])));setAssignment({key:districtKey,data})}
  catch(e){setAssignment({key:districtKey,error:String(e)})}
 };
 const areas=useMemo<Area[]>(()=>[
  ...(stateList?.data?.states||cnnsList?.data?.states||[]).map(r=>({name:r.state,level:"state" as const})),
  ...(state?.data?.districts||[]).map(r=>({name:r.district,level:"district" as const,parent:r.state,geoKey:r.geo_key}))
 ],[stateList?.data,cnnsList?.data,state?.data]);
 const matches=(query.trim().length>=2?(lookup===query.trim()?locations?.data?.locations||[]:[]):areas.filter(a=>a.level==="state"&&a.name.toLowerCase().includes(query.toLowerCase()))).slice(0,8);
 const comparison=area.level==="national"?areas.filter(a=>a.level==="state"):area.level==="state"&&!cnns?areas.filter(a=>a.level==="district"):[national,{name:stateName||"",level:"state" as const}];
 const comparisons=comparison.filter(a=>value(a,indicator)!==null&&a.name!==area.name).slice(0,4);
 const activePrediction=prediction?.key===districtKey?prediction:null;
 const activeAssignment=assignment?.key===districtKey?assignment:null;
 const error=overview?.error||stateList?.error||cnnsList?.error||state?.error||geo?.error||district?.error;
 const loading=!overview||!(cnns?cnnsList:stateList)||(stateName&&!state)||(area.level==="district"&&districtKey&&!district);
 const openProfile=()=>{
  if(area.level==="national"){setSearch(true);document.getElementById("survey-search")?.focus();return;}
  const params=new URLSearchParams({name:area.name,parent:area.parent||"",indicator,source:"survey",...(districtKey?{geoKey:districtKey}:{})});
  router.push("/"+(area.level==="state"?"state":"district")+"?"+params);
 };
 const activeInfo=[...nfhsIndicators,...programmeIndicators,...cnnsIndicators].find(i=>i[0]===indicator);
 return <main className="page-shell">
  <div className="hero"><div><div className="eyebrow"><span className="eyebrow-line"/> NUTRITION EXPLORER</div>
   <h1>{profile?area.name+" Nutrition Profile":"India Nutrition Map"}</h1><p>Explore published nutrition surveys across India, states and districts.</p></div>
   <Link className="method-link" href="/sources"><FileText size={16}/> Data methodology <ArrowUpRight size={15}/></Link></div>
  {error&&<div className="notice" role="alert">Published survey data could not be loaded. Check that the FastAPI service is running. {error}</div>}
  <div className="explorer-grid">
   <section className="map-card surface">
    <div className="map-card-head"><div className="section-title"><span className="title-icon"><MapIcon size={20}/></span><div><h2>Geographic explorer</h2><p>Explore boundaries and indicator values</p></div></div>
     <div className="search-wrap" onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node))setSearch(false)}}><Search size={17}/><input id="survey-search" placeholder="Search location" value={query} onFocus={()=>setSearch(true)} onChange={e=>{setQuery(e.target.value);setSearch(true)}}/>
      {search&&<div className="search-results">{matches.length?matches.map(a=><button key={a.geoKey||a.name} onMouseDown={e=>e.preventDefault()} onClick={()=>choose(a)}><MapPin size={15}/><span>{a.name}<small>{a.parent||"State"}</small></span></button>):<p>{query.trim().length>=2&&(!locations||lookup!==query.trim())?"Searching…":locations?.error?"Search unavailable.":"No matching locations."}</p>}</div>}</div>
    </div>
    <div className="map-toolbar"><div className="select-wrap indicator-select"><Layers3 size={16}/><select aria-label="Nutrition indicator" value={indicator} onChange={e=>setIndicator(e.target.value)}>
     <optgroup label="NFHS-5 · 2019–21">{nfhsIndicators.map(i=><option key={i[0]} value={i[0]}>{i[1]}</option>)}</optgroup>
     <optgroup label="NFHS-5 programme indicators">{programmeIndicators.map(i=><option key={i[0]} value={i[0]}>{i[1]}</option>)}</optgroup>
     <optgroup label="CNNS · 2016–18">{cnnsIndicators.map(i=><option key={i[0]} value={i[0]}>{i[1]}</option>)}</optgroup>
    </select></div>
     <div className="filter-anchor"><button className="filter-btn" aria-expanded={filters} onClick={()=>setFilters(!filters)}><SlidersHorizontal size={16}/> Filters <ChevronDown size={14}/></button>
      {filters&&<div className="filter-pop surface"><div className="popover-heading">Map filters <button onClick={()=>setFilters(false)}>Close</button></div>
       <label>State<select aria-label="State" value={stateName||""} onChange={e=>choose(e.target.value?{name:e.target.value,level:"state"}:national)}>
        <option value="">All India</option>{(stateList?.data?.states||cnnsList?.data?.states||[]).map(s=><option key={s.state} value={canonical(s.state)}>{canonical(s.state)}</option>)}</select></label>
       <label>District<select aria-label="District" value={districtKey||""} disabled={!stateName||!state?.data} onChange={e=>{
        const d=state?.data?.districts.find(r=>r.geo_key===e.target.value);
        if(d)choose({name:d.district,level:"district",parent:d.state,geoKey:d.geo_key});
        else if(stateName)choose({name:stateName,level:"state"});
       }}><option value="">Select district</option>{state?.data?.districts.map(d=><option key={d.geo_key} value={d.geo_key}>{d.district}</option>)}</select></label>
      </div>}
     </div><span className="toolbar-spacer"/><span className="demo-badge"><span/> {cnns?"Biomarker measurement":"Survey observation"}</span></div>
    <div className="map-breadcrumb"><button onClick={()=>choose(national)}>India</button>{stateName&&<><ChevronRight size={14}/><button onClick={()=>choose({name:stateName,level:"state"})}>{stateName}</button></>}{area.level==="district"&&<><ChevronRight size={14}/><strong>{area.name}</strong></>}<span>{area.level==="national"?"State view":"District view"}</span></div>
    <GeoMap area={cnns?national:area} indicator={indicator} onSelect={choose} value={value} demo={false} sourceLabel={cnns?"CNNS":"NFHS-5"} surveyDistricts={mapGeo}/>
    <div className="legend-bar"><span className="legend-title">Display bands</span><div className="legend-items">{mapBands(indicator).map(b=><span key={b.label}><i style={{background:b.color}}/>{b.label}</span>)}<span><i style={{background:"#d5d9d2"}}/>No data</span></div></div>
    {cnns&&<p className="source-note">CNNS maps show state and national measurements only. Select an NFHS-5 indicator to explore district boundaries.</p>}
   </section>
   <aside className="snapshot surface"><div className="snapshot-heading"><span className="title-icon"><Globe2 size={20}/></span><div><h2>Area snapshot</h2><p>Selected geography</p></div></div>
    <div className="snapshot-body"><div className="area-label"><MapPin size={15}/> {area.level} overview</div><h3>{area.name}</h3>
     <p className="area-sub">{area.level==="national"?"All states and union territories":area.parent||"State / union territory"}</p>
     <div className="metric-box"><div className="metric-label">{label(indicator)} <Info size={14}/></div>
      <div className="metric-number">{current===null?"—":current.toFixed(1)}{current!==null&&<span>%</span>}</div>
      <div className="metric-track"><i style={{width:(current??0)+"%"}}/></div>
      <div className="metric-meta">{activeInfo?.[2]} · {cnns?"CNNS 2016–18":"NFHS-5 2019–21"}</div></div>
     {!cnns&&observation&&<p className="source-note">Urban {fmt(observation.nfhs5_urban)} · Rural {fmt(observation.nfhs5_rural)}</p>}
     <div className="comparison"><div className="comparison-title"><Activity size={17}/><h4>{area.level==="national"?"State comparison":area.level==="state"&&!cnns?"District comparison":"Regional comparison"}</h4></div>
      {comparisons.length?comparisons.map(a=><button key={a.geoKey||a.name} className="compare-row" onClick={()=>choose(a)}><span><b>{a.name}</b><strong>{fmt(value(a,indicator))}</strong></span><i><em style={{width:(value(a,indicator)??0)+"%"}}/></i></button>):<p className="empty-note">No comparable estimates available.</p>}</div>
     <button className="primary-btn" onClick={openProfile}>{area.level==="national"?"Explore a state":"Open "+area.level+" profile"} <ArrowRight size={17}/></button>
     <div className="source-note"><Info size={15}/><span>{loading?"Loading published data…":cnns?"CNNS lab biomarker measurement.":"NFHS-5 survey observation."}</span></div>
    </div></aside>
  </div>
  <section className="overview"><div className="overview-head"><div><div className="eyebrow"><span className="eyebrow-line"/> AT A GLANCE</div><h2>{area.name} nutrition indicators</h2></div><span className="subtle-tag">NFHS-5 · 2019–21</span></div>
   <div className="metric-cards">{nfhsIndicators.map(i=><button key={i[0]} className={"metric-card surface "+(indicator===i[0]?"selected":"")} onClick={()=>setIndicator(i[0])}>
    <span className="card-icon"><Activity size={19}/></span><span className="card-main"><b>{i[1]}</b><small>{i[2]}</small><small>Survey observation · {area.name}</small></span><strong>{fmt(value(area,i[0]))}</strong><ArrowUpRight className="card-check" size={15}/></button>)}</div>
   {district?.data?.indicators.has_low_sample_caveat&&<p className="source-note">Low sample caveat applies to one or more district indicators. Interpret with caution.</p>}
   {area.level==="district"&&district?.data&&<div className="table-scroll"><table className="data-table"><thead><tr><th>Indicator</th><th>District</th><th>State</th><th>India</th></tr></thead><tbody>{nfhsIndicators.map(i=><tr key={i[0]}><td>{i[1]}</td><td>{fmt(district.data!.indicators[i[0]])}</td><td>{fmt(district.data!.benchmarks.state_nfhs5_total[i[0]])}</td><td>{fmt(district.data!.benchmarks.india_nfhs5_total[i[0]])}</td></tr>)}</tbody></table></div>}
  </section>
  <section className="overview"><div className="overview-head"><div><div className="eyebrow"><span className="eyebrow-line"/> BIOMARKER MEASUREMENTS</div>
   <h2>{area.level==="district"?stateName+" state context":area.name} nutrient deficiencies</h2></div><span className="subtle-tag">CNNS · 2016–18</span></div>
   {area.level==="district"&&<p className="source-note">State-level context only. These biomarkers were not measured for the selected district.</p>}
   {!contextPanel?.available?<p className="empty-note">{stateName?"No CNNS state measurements available for this region.":"Loading biomarker measurements…"}</p>:
    <div className="metric-cards">{contextPanel.insights.map(i=>{
     const nationalValue=numberOrNull(nationalInsights?.find(n=>n.indicator_key===i.indicator_key)?.prevalence_pct);
     const regionalValue=numberOrNull(i.prevalence_pct);
     return <article className="surface content-card biomarker-card" key={i.indicator_key}>
      <h3>{label(i.indicator_key)}</h3><p>{i.population_group}</p><small>Lab biomarker · CNNS 2016–18</small>
      <div className="biomarker-bars">
       {(contextPanel.state==="India"?[["India",nationalValue] as const]:[[contextPanel.state,regionalValue] as const,["India",nationalValue] as const]).map(([region,v])=><div key={region}>
        <div><span>{region}</span><strong>{fmt(v)}</strong></div><div className="biomarker-track"><i style={{width:(v??0)+"%"}}/></div>
       </div>)}
      </div>
      <details className="evidence-detail"><summary>Health associations</summary><p>{i.associated_health_risks}</p><p>{i.nutrition_education}</p><p>{i.measurement_type} · {i.evidence_source}</p></details>
      <button className="secondary-btn" onClick={()=>{setIndicator(i.indicator_key);document.querySelector(".map-card")?.scrollIntoView({block:"start"})}}>Map this biomarker</button>
     </article>;
    })}</div>}
  </section>
  {area.level==="district"&&district?.data&&<section className="overview"><div className="overview-head"><div><div className="eyebrow"><span className="eyebrow-line"/> DISTRICT INTELLIGENCE</div><h2>Model results</h2></div></div>
   <div className="content-grid"><article className="surface content-card"><h2>Stunting prediction</h2><span className="subtle-tag">ML estimate · ExtraTrees</span>
    <p>{fmt(district.data.ml_intelligence.predicted_child_stunting_pct)} predicted for children under 5</p>
    <p>90% prediction interval {fmt(district.data.ml_intelligence.prediction_interval_90.lower)}–{fmt(district.data.ml_intelligence.prediction_interval_90.upper)}</p>
    <p>RMSE {metadata?.data?.regression.metrics.rmse??"—"} · MAE {metadata?.data?.regression.metrics.mae??"—"} · R² {metadata?.data?.regression.metrics.r2??"—"}</p>
    {prediction&&prediction.key===districtKey&&prediction.error&&<p>{prediction.error}</p>}
    <button className="secondary-btn" onClick={predictDistrict}>Refresh prediction</button></article>
    <article className="surface content-card"><h2>Stunting classification</h2><span className="subtle-tag">Classification · Random Forest</span>
     <p>{activePrediction?.data?.classification.predicted_who_tier||district.data.ml_intelligence.predicted_who_stunting_tier}</p>
     {activePrediction?.data&&<><p>{activePrediction.data.classification.reference_standard}</p>{Object.entries(activePrediction.data.classification.class_probabilities).map(([k,v])=><p key={k}>{k} · {(v*100).toFixed(1)}%</p>)}</>}
     {!!activePrediction?.data?.imputed_features.length&&<p className="source-note">Model imputation used for missing inputs: {activePrediction.data.imputed_features.map(featureLabel).join(", ")}.</p>}
     <p>Macro precision {metadata?.data?.classification.metrics.macro_precision??"—"} · recall {metadata?.data?.classification.metrics.macro_recall??"—"} · F1 {metadata?.data?.classification.metrics.macro_f1??"—"}</p></article>
    <article className="surface content-card"><h2>District pattern</h2><span className="subtle-tag">Cluster assignment</span>
     <p>{district.data.ml_intelligence.cluster_assignment?.label||"Unavailable"}</p>
     <p>{district.data.ml_intelligence.cluster_assignment?.district_count??"—"} districts in group</p>
     {Object.entries(district.data.ml_intelligence.cluster_assignment?.mean_indicators||{}).map(([k,v])=><p key={k}>{featureLabel(k)} · {fmt(v)}</p>)}
     <button className="secondary-btn" onClick={assign}>Evaluate cluster assignment</button>
     {activeAssignment?.data&&<p>Model assignment: {activeAssignment.data.profile.label}</p>}{activeAssignment?.error&&<p>{activeAssignment.error}</p>}</article></div>
   <p className="overview-note">District aggregate patterns for planning. Model outputs do not diagnose individuals.</p>
  </section>}
  {overview?.data&&<section className="overview"><div className="overview-head"><h2>District pattern groups</h2><span className="subtle-tag">Cluster assignments · NFHS-5</span></div>
   <div className="metric-cards">{overview.data.clustering_summary.profiles.map(p=><article className="metric-card surface" key={p.cluster_id}><span className="card-main"><b>{p.label}</b><small>{p.district_count} districts</small>
    <details className="evidence-detail"><summary>Group characteristics</summary>{Object.entries(p.mean_indicators).map(([k,v])=><p key={k}>{featureLabel(k)} · {fmt(v)}</p>)}</details></span></article>)}</div>
   <p className="overview-note">{overview.data.states_covered} states and {overview.data.districts_covered} districts in the supplied dataset. <Link href="/sources">Sources and limitations</Link></p>
  </section>}
 </main>;
}
