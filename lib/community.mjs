export const communityColumns=["survey","state","district","village","households","individuals","indicator","value","population","year","source"];
export function validateCommunity(rows){
 const accepted=[],errors=[],seen=new Set(),counts=new Map();
 rows.forEach((raw,i)=>{
  const r=Object.fromEntries(communityColumns.map(k=>[k,String(raw[k]??"").trim()]));
  const households=Number(r.households),individuals=Number(r.individuals),value=Number(r.value),year=Number(r.year);
  const key=[r.survey,r.state,r.district,r.village,r.indicator,r.population,r.year,r.source].join("|");
  if(!r.survey||!r.state||!r.district||!r.village||!r.population||!r.source||
     !["stunting","wasting","underweight"].includes(r.indicator)||
     !Number.isInteger(households)||!Number.isInteger(individuals)||households<10||individuals<10||
     !r.value||!Number.isFinite(value)||value<0||value>100||!Number.isInteger(year)||year<1900||year>2100){
   errors.push("Row "+(i+2)+": invalid aggregate or group smaller than 10.");return;
  }
  if(seen.has(key)){errors.push("Row "+(i+2)+": duplicate estimate.");return;}
  const group=[r.survey,r.state,r.district,r.village,r.year,r.source].join("|");
  const size=households+"|"+individuals;
  if(counts.has(group)&&counts.get(group)!==size){errors.push("Row "+(i+2)+": inconsistent survey counts.");return;}
  counts.set(group,size);
  seen.add(key);accepted.push({...r,households,individuals,value,year});
 });
 return {accepted,errors};
}

