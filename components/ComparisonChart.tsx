"use client";
import {ResponsiveContainer,BarChart,Bar,XAxis,YAxis,CartesianGrid,Tooltip} from "recharts";
export default function ComparisonChart({data}:{data:{name:string;value:number}[]}){
 return <div className="comparison-chart" aria-label="Regional indicator comparison chart">
  <ResponsiveContainer width="100%" height={260}>
   <BarChart data={data} layout="vertical" margin={{top:12,right:18,bottom:8,left:0}}>
    <CartesianGrid stroke="#e2e9dc" horizontal={false}/>
    <XAxis type="number" domain={[0,100]} tick={{fontSize:11,fill:"#647568"}} unit="%"/>
    <YAxis type="category" dataKey="name" width={112} tick={{fontSize:11,fill:"#45604b"}}/>
    <Tooltip formatter={v=>[String(v)+"%","Prevalence"]}/>
    <Bar dataKey="value" fill="#60966d" radius={[0,5,5,0]} maxBarSize={17}/>
   </BarChart>
  </ResponsiveContainer>
 </div>;
}

