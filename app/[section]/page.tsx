import {notFound} from "next/navigation";
import Explorer from "../../components/Explorer";
import SectionPage from "../../components/SectionPage";
export default async function Page({params,searchParams}:{params:Promise<{section:string}>;searchParams:Promise<Record<string,string|string[]|undefined>>}){
 const {section}=await params;const q=await searchParams;
 const name=typeof q.name==="string"?q.name:"";const parent=typeof q.parent==="string"?q.parent:"";
 const selection=Object.fromEntries(["indicator","source","year","population","age","sex"].filter(k=>typeof q[k]==="string").map(k=>[k,q[k] as string]));
 if(section==="explore")return <Explorer selection={selection}/>;
 if(section==="state")return <Explorer profile selection={selection} initialArea={{name:name||"Karnataka",level:"state"}}/>;
 if(section==="district")return <Explorer profile selection={selection} initialArea={{name:name||"Mysuru",level:"district",parent:parent||"Karnataka",geoKey:typeof q.geoKey==="string"?q.geoKey:undefined}}/>;
 if(!["community","ai","insights","sources","surveys","about"].includes(section))notFound();
 return <SectionPage section={section}/>;
}

