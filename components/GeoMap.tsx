"use client";
import {useEffect,useMemo,useRef,useState} from "react";
import type {Feature,FeatureCollection,Geometry} from "geojson";
import type {Map as LibreMap, GeoJSONSource} from "maplibre-gl";
import {Plus,Minus,LocateFixed,Compass} from "lucide-react";
import {Area,Indicator,demoValue,mapColor,national} from "../lib/data";

type Props={area:Area; indicator:Indicator; onSelect:(a:Area)=>void; value:(a:Area,i:Indicator)=>number|null;demo:boolean; surveyDistricts?:Collection|null; sourceLabel?:string};
type Collection=FeatureCollection<Geometry,{name:string;state?:string;geo_key?:string}>;
const empty:Collection={type:"FeatureCollection",features:[]};
function extent(g:Geometry):[number,number,number,number] {
 let box:[number,number,number,number]=[Infinity,Infinity,-Infinity,-Infinity];
 function visit(v:unknown):void {
  if(!Array.isArray(v))return;
  if(typeof v[0]==="number" && typeof v[1]==="number"){
   box=[Math.min(box[0],v[0]),Math.min(box[1],v[1]),Math.max(box[2],v[0]),Math.max(box[3],v[1])];
  } else v.forEach(visit);
 }
 if(g.type!=="GeometryCollection")visit(g.coordinates);
 return box;
}
function areaFor(f:Feature,level:"state"|"district"):Area {
 const p=f.properties as {name:string;state?:string;geo_key?:string};
 return {name:p.name,level,parent:level==="district"?p.state:undefined,geoKey:p.geo_key};
}
function svgPath(g:Geometry,project:(p:number[])=>number[]){
 if(g.type!=="Polygon" && g.type!=="MultiPolygon")return "";
 const polys=g.type==="Polygon"?[g.coordinates]:g.coordinates;
 return polys.map(p=>p.map(r=>r.map((c,i)=>{const [x,y]=project(c);return (i?"L":"M")+x.toFixed(1)+","+y.toFixed(1)}).join("")+"Z").join("")).join("");
}
export default function GeoMap({area,indicator,onSelect,value,demo,surveyDistricts,sourceLabel}:Props){
 const container=useRef<HTMLDivElement>(null), map=useRef<LibreMap|null>(null);
 const latest=useRef({area,indicator,onSelect,value});latest.current={area,indicator,onSelect,value};
 const [states,setStates]=useState<Collection>(empty),[districts,setDistricts]=useState<Collection>(empty),[lines,setLines]=useState<Collection>(empty);
 const [ready,setReady]=useState(false),[failed,setFailed]=useState(false);
 const [hover,setHover]=useState<{name:string;value:number|null;x:number;y:number}|null>(null);
 const [fallbackZoom,setFallbackZoom]=useState(1);
 const markers=useRef<import("maplibre-gl").Marker[]>([]);
 const surveyMode=surveyDistricts!==undefined;
 useEffect(()=>{let live=true;
  Promise.all(["states",...(surveyMode?[]:["districts"]),"state-lines"].map(n=>fetch("/geo/"+n+".json").then(r=>{if(!r.ok)throw Error("Map unavailable");return r.json()})))
   .then(items=>surveyMode?[items[0],empty,items[1]]:items)
   .then(([s,d,l])=>{if(live){setStates(s);setDistricts(d);setLines(l)}}).catch(()=>{if(live)setFailed(true)});
  return ()=>{live=false};
 },[surveyMode]);
 useEffect(()=>{if(!container.current)return;let cancelled=false;let instance:LibreMap|undefined;
  import("maplibre-gl").then(lib=>{
   if(cancelled || !container.current)return;
   try {
    lib.setWorkerUrl(window.location.origin+"/maplibre-worker.mjs");
    instance=new lib.Map({container:container.current,style:{version:8,sources:{},layers:[{id:"background",type:"background",paint:{"background-color":"#eef2e7","background-opacity":0}}]},center:[82,23],zoom:3,attributionControl:false,renderWorldCopies:false});
    map.current=instance;
    instance.on("error",()=>{setFailed(true)});
    instance.on("load",()=>{
     if(!instance)return;
     instance.addSource("areas",{type:"geojson",data:empty});
     instance.addSource("outlines",{type:"geojson",data:empty});
     instance.addLayer({id:"areas-fill",type:"fill",source:"areas",paint:{"fill-color":["get","shade"],"fill-opacity":1}});
     instance.addLayer({id:"area-lines",type:"line",source:"outlines",paint:{"line-color":"#f7f8e9","line-width":1.3}});
     instance.addLayer({id:"selected-line",type:"line",source:"areas",paint:{"line-color":"#24573f","line-width":2.4},filter:["==",["get","name"],"__none__"]});
     setReady(true);
    });
    instance.on("mousemove","areas-fill",e=>{
      if(!instance || !e.features?.[0])return;
      instance.getCanvas().style.cursor="pointer";
      const p=e.features[0].properties as {name:string;state?:string;geo_key?:string};
      const a:Area={name:p.name,level:latest.current.area.level==="national"?"state":"district",parent:p.state,geoKey:p.geo_key};
      setHover({name:p.name,value:latest.current.value(a,latest.current.indicator),x:e.point.x,y:e.point.y});
    });
    instance.on("mouseleave","areas-fill",()=>{if(instance)instance.getCanvas().style.cursor="";setHover(null)});
    instance.on("click","areas-fill",e=>{
      if(!e.features?.[0])return;
      const p=e.features[0].properties as {name:string;state?:string;geo_key?:string};
      latest.current.onSelect({name:p.name,level:latest.current.area.level==="national"?"state":"district",parent:p.state,geoKey:p.geo_key});
      setHover(null);
    });
   } catch {setFailed(true)}
  }).catch(()=>setFailed(true));
  return ()=>{cancelled=true;instance?.remove();map.current=null};
 },[]);
 const districtSource=surveyDistricts===undefined?districts:surveyDistricts||empty;
 const visible=useMemo(()=>area.level==="national"?states:{...districtSource,features:districtSource.features.filter(f=>f.properties.state===(area.level==="state"?area.name:area.level==="community"?area.state:area.parent))},[states,districtSource,area]);
 useEffect(()=>{
  if(!ready || !map.current)return;
  const m=map.current;
  const level=area.level==="national"?"state":"district";
  const colored={...visible,features:visible.features.map(f=>({...f,properties:{...f.properties,shade:mapColor(value(areaFor(f,level),indicator),indicator)}}))};
  (m.getSource("areas") as GeoJSONSource).setData(colored);
  let outline:Collection;
  if(area.level==="national")outline=lines;
  else {
   const fs=visible.features.map(f=>{const g=f.geometry;const ps=g.type==="Polygon"?[g.coordinates]:g.type==="MultiPolygon"?g.coordinates:[];return {type:"Feature" as const,properties:f.properties,geometry:{type:"MultiLineString" as const,coordinates:ps.flatMap(p=>p)}}});
   outline={type:"FeatureCollection",features:fs};
  }
  (m.getSource("outlines") as GeoJSONSource).setData(outline);
  m.setFilter("selected-line",["==",["get","name"],area.level==="district"?area.name:area.level==="community"?area.parent||"__none__":"__none__"]);
 },[ready,visible,lines,area,indicator,value]);
 useEffect(()=>{
  if(!ready || !map.current || !states.features.length)return;
  const m=map.current;
  const target=area.level==="national"?null:area.level==="state"?states.features.find(f=>f.properties.name===area.name):districtSource.features.find(f=>area.geoKey?f.properties.geo_key===area.geoKey:f.properties.name===(area.level==="community"?area.parent:area.name) && f.properties.state===(area.level==="community"?area.state:area.parent));
  const b=target?extent(target.geometry):[68,7.5,97.5,37.5];
  let frame=0;
  const fit=(duration:number)=>{
   if(!container.current?.clientWidth||!container.current.clientHeight||!b.every(Number.isFinite))return;
   m.resize();
   m.fitBounds([[b[0],b[1]],[b[2],b[3]]],{padding:area.level==="national"?{top:16,bottom:20,left:40,right:40}:55,duration,maxZoom:8});
  };
  frame=requestAnimationFrame(()=>fit(area.level==="national"?0:700));
  const observer=new ResizeObserver(()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>fit(0));});
  if(container.current)observer.observe(container.current);
  setHover(null);setFallbackZoom(1);
  return ()=>{cancelAnimationFrame(frame);observer.disconnect()};
 },[ready,area,states,districtSource]);
 useEffect(()=>{
  if(!ready || !map.current)return;
  let cancelled=false;
  import("maplibre-gl").then(lib=>{
   if(cancelled || !map.current)return;
   markers.current.forEach(m=>m.remove());markers.current=[];
   if(area.level!=="national")return;
   const labels:[string,number,number][]=[
    ["Rajasthan",73.8,26.8],["Uttar Pradesh",80.6,27.1],
    ["Maharashtra",76.4,19.4],["Karnataka",75.8,14.8],
    ["Tamil Nadu",78.3,11.1],["Assam",92.7,26.1]
   ];
   labels.forEach(([name,lng,lat])=>{
    const el=document.createElement("span");el.className="map-state-label";el.textContent=name;
    markers.current.push(new lib.Marker({element:el,anchor:"center"}).setLngLat([lng,lat]).addTo(map.current!));
   });
  });
  return ()=>{cancelled=true;markers.current.forEach(m=>m.remove());markers.current=[]};
 },[ready,area.level]);
 const fallback=useMemo(()=>{
  const target=area.level==="district"||area.level==="community"?districtSource.features.find(f=>area.geoKey?f.properties.geo_key===area.geoKey:f.properties.name===(area.level==="community"?area.parent:area.name) && f.properties.state===(area.level==="community"?area.state:area.parent)):area.level==="state"?states.features.find(f=>f.properties.name===area.name):null;
  const b=target?extent(target.geometry):[68,7.5,97.5,37.5];
  const merc=(lat:number)=>Math.log(Math.tan(Math.PI/4+lat*Math.PI/360))*180/Math.PI;
  const y0=merc(b[1]),y1=merc(b[3]),scale=Math.min(560/(b[2]-b[0]),430/(y1-y0));
  return (p:number[])=>[350+(p[0]-(b[0]+b[2])/2)*scale*fallbackZoom,250-(merc(p[1])-(y0+y1)/2)*scale*fallbackZoom];
 },[area,states,districtSource,fallbackZoom]);
 return <div className="map-stage">
  {(!ready || failed) && <svg className="fallback-map" viewBox="0 0 700 500" aria-label="Interactive geographic map">
   {visible.features.map((f,i)=>{const a=areaFor(f,area.level==="national"?"state":"district");return <path key={i} d={svgPath(f.geometry,fallback)} fill={mapColor(value(a,indicator),indicator)} stroke="#f7f8e9" strokeWidth="1.3" fillRule="evenodd" tabIndex={0} role="button" aria-label={"Explore "+a.name} onClick={()=>onSelect(a)} onKeyDown={e=>{if(e.key==="Enter")onSelect(a)}}><title>{a.name}</title></path>})}
  </svg>}
  <div ref={container} className={"map-canvas "+(ready&&!failed?"ready":"")} />
  <div className="map-compass" aria-hidden="true"><Compass size={19}/><span>N</span></div>
  <div className="map-controls">
   <button aria-label="Zoom in" onClick={()=>ready?map.current?.zoomIn():setFallbackZoom(z=>Math.min(3,z*1.25))}><Plus size={17}/></button>
   <button aria-label="Zoom out" onClick={()=>ready?map.current?.zoomOut():setFallbackZoom(z=>Math.max(.6,z/1.25))}><Minus size={17}/></button>
   <button aria-label="Reset to India" onClick={()=>{onSelect(national);setFallbackZoom(1);if(area.level==="national")map.current?.fitBounds([[68,7.5],[97.5,37.5]],{padding:45,duration:600})}}><LocateFixed size={16}/></button>
  </div>
  {hover && <div className="map-tooltip" style={{left:Math.min(hover.x+12,(container.current?.clientWidth||500)-140),top:Math.max(8,hover.y-46)}}><strong>{hover.name}</strong><span>{hover.value===null?"Unavailable":hover.value.toFixed(1)+"% · "+(sourceLabel||(demo?"Demo":"Imported"))}</span></div>}
  {failed && !states.features.length && <div className="map-error">Map boundaries could not be loaded.</div>}
 </div>;
}

