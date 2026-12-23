import {NextResponse} from "next/server";
export async function GET(){
 const base=process.env.ANALYTICS_URL;
 if(!base)return NextResponse.json({estimates:[],configured:false});
 try{
  const response=await fetch(base+"/catalogue",{cache:"no-store"});
  if(!response.ok)throw Error("Analytics unavailable");
  return NextResponse.json({estimates:await response.json(),configured:true});
 }catch{return NextResponse.json({estimates:[],configured:true,unavailable:true});}
}

