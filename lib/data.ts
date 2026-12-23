import {extendedIndicators,nutritionColor} from "./nutrition-catalogue";
export type ChildIndicator = "stunting" | "wasting" | "underweight";
export type Indicator = string;
export type Area = {name:string; level:"national"|"state"|"district"|"community"; parent?:string; state?:string; geoKey?:string};
export const indicators: {id:ChildIndicator; name:string; description:string; color:string}[] = [
 {id:"stunting",name:"Stunting",description:"Height-for-age below −2 SD",color:"#407c5d"},
 {id:"wasting",name:"Wasting",description:"Weight-for-height below −2 SD",color:"#bd8050"},
 {id:"underweight",name:"Underweight",description:"Weight-for-age below −2 SD",color:"#689363"}
];
export function indicatorInfo(id:Indicator){
 const child=indicators.find(i=>i.id===id);
 return child?{...child,category:"Child nutrition"}:extendedIndicators.find(i=>i.id===id)||{id,name:id,description:"",category:"Other"};
}
function hash(s:string){let h=2166136261;for(const c of s){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;}
export function demoValue(area:Area, id:Indicator):number|null {
 if(!indicators.some(i=>i.id===id))return null;
 const childId=id as ChildIndicator;
 if(area.level==="community")return null;
 if(area.level==="district" && (area.parent!=="Karnataka" || !["Mysuru","Bengaluru Urban","Belagavi","Mandya","Mysuru"].includes(area.name))) return null;
 const national={stunting:31.4,wasting:17.2,underweight:28.6};
 if(area.level==="national") return national[childId];
 if(area.name==="Karnataka") return {stunting:30.2,wasting:18.4,underweight:27.1}[childId];
 if(area.name==="Mysuru") return {stunting:26.8,wasting:15.6,underweight:23.4}[childId];
 const n=hash(area.name+childId)%180;
 return Math.round((national[childId]-9+n/10)*10)/10;
}
export function mapColor(v:number|null,id="stunting"){return nutritionColor(v,id);}
export const national:Area={name:"India",level:"national"};
export const legend=[["< 15%","#dce9c8"],["15–22%","#b6d19f"],["22–29%","#86b47d"],["29–36%","#55936a"],["36%+","#28684e"]];
export function areaKey(a:Area){return a.level+":"+a.name;}

