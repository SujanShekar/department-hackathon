"use client";
import {useCallback,useEffect,useMemo,useState} from "react";
import Link from "next/link";
import {motion,useReducedMotion} from "framer-motion";
import {useRouter} from "next/navigation";
import {Map,MapPin,Search,ChevronDown,SlidersHorizontal,ArrowUpRight,ArrowRight,Globe2,Layers3,Info,ChartNoAxesColumnIncreasing,Activity,Leaf,Scale,Check,ChevronRight,X,FileText} from "lucide-react";
import GeoMap from "./GeoMap";
import {Button} from "./ui/button";
import {Area,Indicator,indicators,indicatorInfo,demoValue,legend,national} from "../lib/data";
import type {Aggregate} from "../lib/aggregate.mjs";
import type {CommunityRow} from "../lib/community.mjs";
import {extendedIndicators,mapBands} from "../lib/nutrition-catalogue";
import {calculateNutrition,type NutritionRow,type NutritionResult} from "../lib/nutrition-types";
import NutritionDashboard from "./NutritionDashboard";
import SurveyExplorer from "./SurveyExplorer";
import type {FeatureCollection,Geometry} from "geojson";

type Geo=FeatureCollection<Geometry,{name:string;state?:string}>;
function legacyAge(population:string){return /under 5|under five|0.?4/i.test(population)?"Under 5":"All ages";}
type ExplorerProps={initialArea?:Area;profile?:boolean;selection?:{indicator?:string;source?:string;year?:string;population?:string;age?:string;sex?:string}};
export default function Explorer(props:ExplorerProps){
 const [local,setLocal]=useState(Boolean(props.selection?.source && props.selection.source!=="survey"));
 return <><div className="workspace-switch"><button className={!local?"active":""} onClick={()=>setLocal(false)}>Published surveys</button>
 <button className={local?"active":""} onClick={()=>setLocal(true)}>Local workspace</button></div>
 {local?<LocalExplorer {...props}/>:<SurveyExplorer {...props}/>}</>;
}
function LocalExplorer({initialArea=national,profile=false,selection}:ExplorerProps){
 const router=useRouter();
 const reducedMotion=useReducedMotion();
 const allIndicators=[...indicators.map(i=>({...i,category:"Child nutrition"})),...extendedIndicators];
 const [area,setArea]=useState<Area>(initialArea),[indicator,setIndicator]=useState<Indicator>(allIndicators.some(i=>i.id===selection?.indicator)?selection!.indicator as Indicator:"stunting");
 const [states,setStates]=useState<Area[]>([]),[districts,setDistricts]=useState<Area[]>([]);
 const [legacyCommunities,setCommunities]=useState<Area[]>([]);
 const [query,setQuery]=useState(""),[searchOpen,setSearchOpen]=useState(false),[filters,setFilters]=useState(false);
 const [tableQuery,setTableQuery]=useState(""),[tablePage,setTablePage]=useState(0);
 const [rows,setRows]=useState<Aggregate[]>([]),[source,setSource]=useState(selection?.source||"demo"),[year,setYear]=useState(selection?.year||"2024"),[population,setPopulation]=useState(selection?.population||"Children under 5");
 const [age,setAge]=useState(selection?.age||"Under 5"),[sex,setSex]=useState(selection?.sex||"All");
 const [nutritionRows,setNutritionRows]=useState<NutritionRow[]>([]),[analysis,setAnalysis]=useState<NutritionResult|null>(null),[analysisError,setAnalysisError]=useState("");
 useEffect(()=>{
  Promise.all(["states","districts"].map(n=>fetch("/geo/"+n+".json").then(r=>r.json()))).then(([s,d]:Geo[])=>{
   setStates(s.features.map(f=>({name:f.properties.name,level:"state"})).sort((a,b)=>a.name.localeCompare(b.name)) as Area[]);
   setDistricts(d.features.map(f=>({name:f.properties.name,level:"district",parent:f.properties.state})).sort((a,b)=>a.name.localeCompare(b.name)) as Area[]);
  }).catch(()=>{});
  let local:Aggregate[]=[];
  try{
   setNutritionRows(JSON.parse(localStorage.getItem("poshan-nutrition")||"[]"));
   local=JSON.parse(localStorage.getItem("poshan-aggregates")||"[]");
   const villages:CommunityRow[]=JSON.parse(localStorage.getItem("poshan-community")||"[]");
   const unique=new globalThis.Map<string,Area>();
   villages.forEach(r=>{
    unique.set([r.state,r.district,r.village].join("|"),{name:r.village,level:"community",parent:r.district,state:r.state});
    local.push({geography:r.village,level:"community",parent:r.district,state:r.state,indicator:r.indicator,value:r.value,population:r.population,year:r.year,source:r.source});
   });
   setCommunities([...unique.values()]);
  }catch{}
  setRows(local);
  fetch("/api/catalogue").then(r=>r.json()).then(data=>{if(Array.isArray(data.estimates))setRows([...data.estimates,...local])}).catch(()=>{});
 },[]);
 useEffect(()=>{
  let live=true;
  calculateNutrition({rows:nutritionRows,scope:{source,year:Number(year),population,age_group:age,sex,level:area.level,geography:area.name,
   ...(area.level==="district"||area.level==="community"?{parent:area.parent}:{}),...(area.level==="community"?{state:area.state}:{})}})
   .then(result=>{if(live){setAnalysis(result);setAnalysisError("")}})
   .catch(e=>{if(live)setAnalysisError(e instanceof Error?e.message:"Analytics unavailable")});
  return ()=>{live=false};
 },[nutritionRows,source,year,population,age,sex,area]);
 const value=useCallback((a:Area,i:Indicator)=>{
  if(source==="demo")return age==="Under 5"&&sex==="All"?demoValue(a,i):null;
  const measured=analysis?.estimates.find(r=>r.geography===a.name&&r.level===a.level&&
   (!["district","community"].includes(a.level)||r.parent===a.parent)&&(a.level!=="community"||r.state===a.state)&&
   r.indicator===i&&r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age&&r.sex===sex);
  if(measured)return measured.value;
  if(sex!=="All" || age!==legacyAge(population))return null;
  return rows.find(r=>r.geography===a.name&&r.level===a.level&&(!["district","community"].includes(a.level)||r.parent===a.parent)&&(a.level!=="community"||r.state===a.state)&&r.indicator===i&&r.source===source&&String(r.year)===year&&r.population===population)?.value??null;
 },[rows,analysis,source,year,population,age,sex]);
 const communities=useMemo(()=>{
  const unique=new globalThis.Map<string,Area>();
  [...legacyCommunities,...nutritionRows.filter(r=>r.level==="community").map(r=>({name:r.geography,level:"community" as const,parent:r.parent,state:r.state}))].forEach(a=>unique.set([a.state,a.parent,a.name].join("|"),a));
  return [...unique.values()];
 },[legacyCommunities,nutritionRows]);
 const choose=(a:Area)=>{
  if(a.level==="community"){
   const measured=nutritionRows.find(r=>r.level==="community"&&r.geography===a.name&&r.parent===a.parent&&r.state===a.state);
   if(measured){setSource(measured.source);setYear(String(measured.year));setPopulation(measured.population);setAge(measured.age_group);setSex(measured.sex);
    const e=analysis?.estimates.find(r=>r.geography===a.name&&r.parent===a.parent&&r.state===a.state&&r.source===measured.source&&r.indicator!=="adult_bmi");
    if(e)setIndicator(e.indicator);
   }
   const row=rows.find(r=>r.level==="community"&&r.geography===a.name&&r.parent===a.parent&&r.state===a.state);
   if(row&&!measured){setSource(row.source);setYear(String(row.year));setPopulation(row.population);setAge(legacyAge(row.population));setSex("All");
    if(indicators.some(i=>i.id===row.indicator))setIndicator(row.indicator as Indicator);
   }
  }
  setArea(a);setQuery("");setSearchOpen(false);
 };
 const metadata=[...rows.map(r=>({...r,age_group:legacyAge(r.population),sex:"All"})),...nutritionRows];
 const sources=[...new Set(metadata.map(r=>r.source))];
 const years=source==="demo"?["2024"]:[...new Set(metadata.filter(r=>r.source===source).map(r=>String(r.year)))].sort().reverse();
 const populations=[...new Set([population,...(source==="demo"?["Children under 5"]:metadata.filter(r=>r.source===source&&String(r.year)===year).map(r=>r.population))])];
 const ages=[...new Set([age,...(source==="demo"?["Under 5"]:metadata.filter(r=>r.source===source&&String(r.year)===year&&r.population===population).map(r=>r.age_group))])];
 const sexes=[...new Set([sex,...(source==="demo"?["All"]:metadata.filter(r=>r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===age).map(r=>r.sex))])];
 const searchResults=useMemo(()=>query.trim()? [national,...communities,...states,...districts].filter(a=>(a.name+" "+(a.parent||"")).toLowerCase().includes(query.toLowerCase())).slice(0,8):states.slice(0,8),[query,states,districts,communities]);
 const current= value(area,indicator);
 const comparison=(area.level==="national"?states:area.level==="state"?districts.filter(a=>a.parent===area.name):area.level==="community"?[]:[national,{name:area.parent||"",level:"state" as const}])
  .filter(a=>value(a,indicator)!==null).slice(0,500);
 const preferred=comparison.filter(a=>["Karnataka","Maharashtra","Tamil Nadu","Uttar Pradesh","Bihar"].includes(a.name));
 const compare=area.level==="national"?(source==="demo"?preferred:comparison).slice(0,4):comparison.filter(a=>a.name!==area.name).slice(0,4);
 const setSourceChoice=(s:string)=>{
  setSource(s);
  if(s==="demo"){setYear("2024");setPopulation("Children under 5");setAge("Under 5");setSex("All");setIndicator("stunting");}
  else {const r=metadata.find(r=>r.source===s);if(r){setYear(String(r.year));setPopulation(r.population);setAge(r.age_group);setSex(r.sex);
    const e=analysis?.estimates.find(e=>e.source===s&&e.year===r.year&&e.population===r.population&&e.age_group===r.age_group&&e.sex===r.sex&&e.value!==null);
    setIndicator(e?.indicator||("indicator" in r?r.indicator:"stunting"));
  }}
 };
 const selectGroup=(group:"adult"|"under5"|"5-19")=>{
  const label=group==="adult"?"Adults 18+":group==="under5"?"Under 5":"5–19";
  const match=nutritionRows.find(r=>r.source===source&&String(r.year)===year&&
    (group==="adult"?r.kind==="adult_bmi":r.kind==="child_growth"&&r.age_group===label));
  if(match){setPopulation(match.population);setAge(match.age_group);setSex(match.sex);}
  else {setAge(label);setSex("All");setPopulation(group==="adult"?"Adults 18+":group==="under5"?"Children under 5":"Children 5–19");}
  setIndicator(group==="adult"?"bmi_normal":group==="under5"?"stunting":"thinness");
 };
 const goProfile=()=>{
  if(area.level==="national"){setSearchOpen(true);document.getElementById("geo-search")?.focus();return;}
  if(area.level==="community"){router.push("/community?"+new URLSearchParams({district:area.parent||"",village:area.name,surveySource:source}).toString());return;}
  const params=new URLSearchParams({name:area.name,parent:area.parent||"",indicator,source,year,population,age,sex});
  router.push("/"+(area.level==="state"?"state":"district")+"?"+params.toString());
 };
 const info=indicatorInfo(indicator);
 const iconList=[Leaf,Activity,Scale];
 return <main className="page-shell">
  <div className="hero">
   <div><div className="eyebrow"><span className="eyebrow-line"/> NUTRITION EXPLORER</div>
    <h1>{profile?area.name+" Nutrition Profile":"India Nutrition Map"}</h1>
    <p>Explore nutrition patterns across India, from national trends to local communities.</p></div>
   <Link className="method-link" href="/sources"><FileText size={16}/> Data methodology <ArrowUpRight size={15}/></Link>
  </div>
  <div className="explorer-grid">
   <section className="map-card surface">
    <div className="map-card-head"><div className="section-title"><span className="title-icon"><Map size={20}/></span><div><h2>Geographic explorer</h2><p>Explore boundaries and indicator values</p></div></div>
     <div className="search-wrap" onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node))setSearchOpen(false)}}><Search size={17}/><input id="geo-search" placeholder="Search location" value={query} onFocus={()=>setSearchOpen(true)} onKeyDown={e=>{if(e.key==="Escape")setSearchOpen(false)}} onChange={e=>{setQuery(e.target.value);setSearchOpen(true)}}/>
      {query&&<button aria-label="Clear search" onClick={()=>setQuery("")}><X size={14}/></button>}
      {searchOpen&&<div className="search-results">{searchResults.length?searchResults.map((a,i)=><button key={i} onMouseDown={e=>e.preventDefault()} onClick={()=>choose(a)}><MapPin size={15}/><span>{a.name}<small>{a.parent||a.level}</small></span></button>):<p>No matching locations.</p>}</div>}
     </div>
    </div>
    <div className="map-toolbar">
     <div className="select-wrap indicator-select"><Layers3 size={16}/><select aria-label="Nutrition indicator" value={indicator} onChange={e=>setIndicator(e.target.value)}>
      {[...new Set(allIndicators.map(i=>i.category))].map(category=><optgroup label={category} key={category}>{allIndicators.filter(i=>i.category===category).map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</optgroup>)}
     </select><ChevronDown size={15}/></div>
     <div className="filter-anchor"><button className={"filter-btn "+(filters?"pressed":"")} onClick={()=>setFilters(!filters)} aria-expanded={filters}><SlidersHorizontal size={16}/> Filters <ChevronDown size={14}/></button>
      {filters&&<div className="filter-pop surface"><div className="popover-heading">Map filters <button onClick={()=>setFilters(false)} aria-label="Close filters"><X size={16}/></button></div>
       <label>Country<select value="India" onChange={()=>choose(national)}><option>India</option></select></label>
       <label>State<select value={area.level==="national"?"":area.level==="state"?area.name:area.level==="community"?area.state||"":area.parent||""} onChange={e=>choose(e.target.value?{name:e.target.value,level:"state"}:national)}>
        <option value="">All India</option>{states.map(s=><option key={s.name}>{s.name}</option>)}</select></label>
       <label>District<select value={area.level==="district"?area.name:area.level==="community"?area.parent||"":""} onChange={e=>{const state=area.level==="state"?area.name:area.level==="community"?area.state:area.parent;
        if(e.target.value)choose({name:e.target.value,level:"district",parent:state});else if(state)choose({name:state,level:"state"});}}>
        <option value="">Select district</option>{districts.filter(d=>d.parent===(area.level==="state"?area.name:area.level==="community"?area.state:area.parent)).map((d,i)=><option key={i}>{d.name}</option>)}</select></label>
       <label>Community<select value={area.level==="community"?area.name:""} onChange={e=>{const c=communities.find(c=>c.name===e.target.value&&c.parent===(area.level==="community"?area.parent:area.name));if(c)choose(c);}}>
        <option value="">Select community</option>{communities.filter(c=>c.parent===(area.level==="community"?area.parent:area.level==="district"?area.name:"")).map(c=><option key={c.name}>{c.name}</option>)}</select></label>
       <label>Category<select value={indicatorInfo(indicator).category} onChange={e=>{const i=allIndicators.find(i=>i.category===e.target.value);if(i)setIndicator(i.id)}}>{[...new Set(allIndicators.map(i=>i.category))].map(c=><option key={c}>{c}</option>)}</select></label>
       <label>Population<select value={population} onChange={e=>{setPopulation(e.target.value);const r=metadata.find(r=>r.source===source&&String(r.year)===year&&r.population===e.target.value);if(r){setAge(r.age_group);setSex(r.sex)}}}>{populations.map(p=><option key={p}>{p}</option>)}</select></label>
       <label>Survey year<select value={year} onChange={e=>{setYear(e.target.value);const r=metadata.find(r=>r.source===source&&String(r.year)===e.target.value);if(r){setPopulation(r.population);setAge(r.age_group);setSex(r.sex)}}}>{years.map(y=><option key={y}>{y}</option>)}</select></label>
       <label>Data source<select value={source} onChange={e=>setSourceChoice(e.target.value)}><option value="demo">Synthetic demo</option>{sources.map(s=><option key={s}>{s}</option>)}</select></label>
       <label>Age group<select value={age} onChange={e=>{setAge(e.target.value);const r=metadata.find(r=>r.source===source&&String(r.year)===year&&r.population===population&&r.age_group===e.target.value);if(r)setSex(r.sex)}}>{ages.map(a=><option key={a}>{a}</option>)}</select></label>
       <label>Sex<select value={sex} onChange={e=>setSex(e.target.value)}>{sexes.map(s=><option key={s}>{s}</option>)}</select></label>
      </div>}
     </div>
     <span className="toolbar-spacer"/>
     <span className="demo-badge"><span/> {source==="demo"?"Demo data":"Imported data"}</span>
    </div>
    <div className="map-breadcrumb"><button onClick={()=>choose(national)}>India</button>{area.level!=="national"&&<><ChevronRight size={14}/><button onClick={()=>choose({name:area.level==="state"?area.name:area.level==="community"?area.state||"":area.parent||"",level:"state"})}>{area.level==="state"?area.name:area.level==="community"?area.state:area.parent}</button></>}{area.level==="community"&&<><ChevronRight size={14}/><button onClick={()=>choose({name:area.parent||"",level:"district",parent:area.state})}>{area.parent}</button></>}{(area.level==="district"||area.level==="community")&&<><ChevronRight size={14}/><strong>{area.name}</strong></>}<span>{area.level==="national"?"State view":area.level==="state"?"District view":area.level==="community"?"District context":"District profile"}</span></div>
     <GeoMap area={area} indicator={indicator} onSelect={choose} value={value} demo={source==="demo"}/>
    <div className="legend-bar"><span className="legend-title">Display bands</span><div className="legend-items">{mapBands(indicator).map(b=><span key={b.label}><i style={{background:b.color}}/>{b.label}</span>)}<span><i style={{background:"#d5d9d2"}}/>No data</span></div></div>
   </section>
   <aside className="snapshot surface">
    <div className="snapshot-heading"><span className="title-icon"><Globe2 size={20}/></span><div><h2>Area snapshot</h2><p>Selected geography</p></div></div>
    <motion.div className="snapshot-body" key={area.level+area.name} initial={reducedMotion?false:{opacity:.75,y:3}} animate={{opacity:1,y:0}} transition={{duration:.22}}>
     <div className="area-label"><MapPin size={15}/> {area.level==="national"?"National":area.level==="state"?"State":area.level==="community"?"Community":"District"} overview</div>
     <h3>{area.name}</h3><p className="area-sub">{area.level==="national"?"All states and union territories":area.level==="district"||area.level==="community"?area.parent:"State / union territory"}</p>
     <div className="metric-box"><div className="metric-label">{info.name} <Info size={14}><title>{info.description}</title></Info></div>
      <div className="metric-number">{current===null?"—":current.toFixed(1)}{current!==null&&<span>%</span>}</div>
      <div className="metric-track"><i style={{width:(current??0)+"%"}}/></div>
      <div className="metric-meta">{population} <span>·</span> {year}</div>
     </div>
     <div className="comparison"><div className="comparison-title"><ChartNoAxesColumnIncreasing size={17}/><h4>{area.level==="national"?"State comparison":area.level==="state"?"District comparison":"Regional comparison"}</h4></div>
      {compare.length?compare.map(a=><button className="compare-row" key={a.name} onClick={()=>choose(a)}><span><b>{a.name}</b><strong>{value(a,indicator)?.toFixed(1)}%</strong></span><i><em style={{width:(value(a,indicator)??0)+"%"}}/></i></button>):<p className="empty-note">No comparable estimates available.</p>}
     </div>
     <Button onClick={goProfile}>{area.level==="national"?"Explore a state":"Open "+area.level+" profile"} <ArrowRight size={17}/></Button>
     {area.level==="community"&&<div className="source-note"><Info size={15}/> Village boundary unavailable. Map shows district context.</div>}
     <div className="source-note"><Info size={15}/><span>{source==="demo"?"Synthetic demo values. Not survey estimates.":"User-provided estimates · unverified."}</span></div>
    </motion.div>
   </aside>
  </div>
  <section className="overview"><div className="overview-head"><div><div className="eyebrow"><span className="eyebrow-line"/> AT A GLANCE</div><h2>{area.name} nutrition indicators</h2></div><span className="subtle-tag">{population} · {year}</span></div>
   <div className="metric-cards">{indicators.map((i,n)=>{const Icon=iconList[n];const v=value(area,i.id);return <button key={i.id} className={"metric-card surface "+(indicator===i.id?"selected":"")} onClick={()=>setIndicator(i.id)}><span className="card-icon"><Icon size={19}/></span><span className="card-main"><b>{i.name}</b><small>{population} · {year}</small><small>{area.name} · {source==="demo"?"Synthetic demo":source}</small></span><strong>{v===null?"—":v.toFixed(1)+"%"}</strong>{indicator===i.id?<Check className="card-check" size={15}/>:<ArrowUpRight className="card-check" size={15}/>}</button>})}</div>
   <div className="overview-note"><Info size={15}/><span>{source==="demo"?"Illustrative data for interface development. Values are synthetic.":"Imported aggregate values have not been independently verified."} <Link href="/sources">View sources and limitations</Link></span></div>
  </section>
  <NutritionDashboard area={area} indicator={indicator} onIndicator={setIndicator} source={source} year={year} population={population} age={age} sex={sex}
   analysis={analysis} error={analysisError} childValue={value} onGroup={selectGroup} onArea={choose}/>
  {profile&&<section className="surface content-card profile-details"><h2>Nutrition Deficiency & Health Risk Insights</h2>
   <p><strong>{info.name}</strong> · {population} · {area.name} · {year}</p>
   <p>{info.description}. {source==="demo"?"The displayed value is synthetic and has no health interpretation.":"Further assessment may be appropriate after verifying the source and reference standard."}</p>
   <p>Growth indicators do not establish biochemical deficiency or disease prevalence. <a href="https://www.who.int/tools/child-growth-standards">WHO Child Growth Standards</a></p>
   {area.level==="district"&&<p><Link href={"/community?district="+encodeURIComponent(area.name)}>Explore available community surveys <ArrowRight size={14}/></Link></p>}
  </section>}
  {profile&&(area.level==="state"||area.level==="district")&&<section className="surface content-card profile-details">
   <h2>{area.level==="state"?"District comparison":"Regional comparison"}</h2>
   <p>{info.name} · {population} · {year} · {source==="demo"?"Synthetic demo":source}</p>
   {area.level==="state"&&<input className="table-search" placeholder="Filter districts" value={tableQuery} onChange={e=>{setTableQuery(e.target.value);setTablePage(0)}}/>}
   <div className="table-scroll"><table className="data-table"><thead><tr><th>Geography</th><th>Value</th><th>Unit</th><th>Survey year</th><th>Availability</th></tr></thead>
   <tbody>{(area.level==="state"?districts.filter(a=>a.parent===area.name&&a.name.toLowerCase().includes(tableQuery.toLowerCase())):[national,{name:area.parent||"",level:"state" as const},area]).slice(tablePage*10,tablePage*10+10).map((a,i)=>{
    const v=value(a,indicator);return <tr key={i}><td><button className="table-link" onClick={()=>choose(a)}>{a.name}</button></td><td>{v===null?"—":v.toFixed(1)}</td><td>%</td><td>{year}</td><td>{v===null?"Unavailable":"Available"}</td></tr>;
   })}</tbody></table></div>
   {area.level==="state"&&<div className="table-pagination"><button className="secondary-btn" disabled={!tablePage} onClick={()=>setTablePage(p=>Math.max(0,p-1))}>Previous</button>
   <span>Page {tablePage+1}</span><button className="secondary-btn" disabled={(tablePage+1)*10>=districts.filter(a=>a.parent===area.name&&a.name.toLowerCase().includes(tableQuery.toLowerCase())).length} onClick={()=>setTablePage(p=>p+1)}>Next</button></div>}
  </section>}
 </main>;
}

