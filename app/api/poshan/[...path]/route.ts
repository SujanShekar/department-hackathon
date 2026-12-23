import {NextRequest,NextResponse} from "next/server";
type Context={params:Promise<{path:string[]}>};
async function forward(request:NextRequest,context:Context){
 const {path}=await context.params;
 const allowed= /^(india\/overview|locations|states(?:\/[^/]+)?|districts\/[^/]+|cnns\/states|geo\/districts|ml\/(?:metadata|predict-and-classify|assign-cluster)|community\/apply-privacy)$/;
 const endpoint=path.join("/");
 if(!allowed.test(endpoint))return NextResponse.json({detail:"Unknown endpoint"},{status:404});
 const base=process.env.POSHAN_API_BASE_URL || process.env.NEXT_PUBLIC_POSHAN_API_BASE_URL || "http://127.0.0.1:8000";
 try{
  const upstream=await fetch(base.replace(/\/$/,"")+"/api/v1/"+path.map(encodeURIComponent).join("/")+request.nextUrl.search,{
   method:request.method,cache:"no-store",
   ...(request.method==="POST"?{headers:{"Content-Type":"application/json"},body:await request.text()}:{})
  });
  return new NextResponse(await upstream.text(),{status:upstream.status,headers:{"Content-Type":"application/json"}});
 }catch{return NextResponse.json({detail:"PoshanAI service unavailable"},{status:503})}
}
export const GET=forward;
export const POST=forward;
