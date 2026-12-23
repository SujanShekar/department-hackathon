import {spawn} from "node:child_process";
export const runtime="nodejs";
export async function POST(request:Request){
 const body=await request.text();
 if(body.length>2_000_000)return Response.json({error:"Request is too large"},{status:413});
 try{JSON.parse(body)}catch{return Response.json({error:"Invalid JSON"},{status:400});}
 const base=process.env.ANALYTICS_URL;
 if(base){
  try{
   const result=await fetch(base+"/nutrition/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body,cache:"no-store"});
   return Response.json(await result.json(),{status:result.status});
  }catch{return Response.json({error:"Analytics service unavailable"},{status:503});}
 }
 return await new Promise<Response>(resolve=>{
  const child=spawn(/* turbopackIgnore: true */ process.env.PYTHON_EXECUTABLE||"python",["-m","backend.app.nutrition_cli"],{windowsHide:true});
  const timer=setTimeout(()=>{child.kill();resolve(Response.json({error:"Analytics calculation timed out"},{status:503}));},20000);
  let output="";
  child.stdout.on("data",chunk=>{output+=chunk.toString()});
  child.stderr.on("data",()=>{});
  child.on("error",()=>{clearTimeout(timer);resolve(Response.json({error:"Python analytics service could not start"},{status:503}));});
  child.on("close",code=>{
   clearTimeout(timer);
   try{
    const result=JSON.parse(output);
    resolve(Response.json(result,{status:result.error?422:200}));
   }catch{resolve(Response.json({error:code?"Python analytics service unavailable":"Invalid analytics response"},{status:503}));}
  });
  child.stdin.on("error",()=>{});
  child.stdin.end(body);
 });
}

