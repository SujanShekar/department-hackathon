export type NutritionKind="biochemical"|"intake"|"adult_bmi"|"child_growth"|"dietary"|"food_security";
export type NutritionRow={
 kind:NutritionKind;indicator:string;geography:string;level:"national"|"state"|"district"|"community";
 parent:string;state:string;source:string;population:string;age_group:string;sex:string;year:number;reference:string;
 assessed:number;below?:number|null;within?:number|null;above?:number|null;
 underweight?:number;normal?:number;overweight?:number;obese?:number;mean_bmi?:number|null;
 percentages?:Record<string,number|null>
};
export type NutritionEstimate={geography:string;level:NutritionRow["level"];parent:string;state:string;source:string;population:string;age_group:string;sex:string;year:number;reference:string;indicator:string;kind:NutritionKind;value:number|null};
export type NutritionInsight={indicator:string;region:string;comparison:string;value:number;comparison_value:number;difference:number;source:string;year:number;reference:string};
export type NutritionResult={assessments:NutritionRow[];estimates:NutritionEstimate[];insights:NutritionInsight[];excluded:number;method:string};
export async function calculateNutrition(payload:unknown):Promise<NutritionResult>{
 const r=await fetch("/api/nutrition/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
 const result=await r.json();if(!r.ok||result.error)throw Error(result.error||result.detail||"Calculation failed");return result;
}

