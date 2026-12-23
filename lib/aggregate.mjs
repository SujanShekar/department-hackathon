export const columns=["geography","level","parent","indicator","value","population","year","source"];
export function validateRows(rows){
 const errors=[], accepted=[], seen=new Set();
 rows.forEach((r,i)=>{
  const line=i+2;
  const row=Object.fromEntries(columns.map(k=>[k,String(r[k]??"").trim()]));
  const n=Number(row.value),year=Number(row.year);
  if(!row.geography || !["national","state","district"].includes(row.level) || !["stunting","wasting","underweight"].includes(row.indicator) || !row.population || !row.source || row.source==="demo" || !Number.isInteger(year) || year<1900 || year>2100 || (row.level==="district"&&!row.parent) || (row.value!==""&&(!Number.isFinite(n)||n<0||n>100))){
   errors.push("Row "+line+": missing or invalid fields.");return;
  }
  const key=[row.geography,row.level,row.parent,row.indicator,row.population,row.year,row.source].join("|");
  if(seen.has(key)){errors.push("Row "+line+": duplicate estimate.");return;}
  seen.add(key);accepted.push({...row,value:row.value===""?null:n,year});
 });
 return {accepted,errors};
}
export function parseCSV(text){
 const rows=[];let row=[],cell="",quoted=false;
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++;}else quoted=!quoted;}
  else if(c===","&&!quoted){row.push(cell);cell="";}
  else if((c==="\n"||c==="\r")&&!quoted){if(c==="\r"&&text[i+1]==="\n")i++;row.push(cell);if(row.some(v=>v.trim()))rows.push(row);row=[];cell="";}
  else cell+=c;
 }
 if(quoted)throw Error("An opening quote has no matching closing quote.");
 row.push(cell);if(row.some(v=>v.trim()))rows.push(row);
 if(!rows.length)return [];
 const headers=rows.shift().map(s=>s.replace(/^\uFEFF/,"").trim());
 return rows.map(r=>Object.fromEntries(headers.map((h,i)=>[h,r[i]??""])));
}

