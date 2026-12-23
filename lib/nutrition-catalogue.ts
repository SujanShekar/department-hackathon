export const nutrients=[
 {id:"iron",name:"Iron",role:"Supports oxygen transport in blood.",risk:"Iron-deficiency anaemia can be associated with fatigue and reduced physical capacity.",groups:"Young children, adolescents and people during pregnancy may have higher requirements.",url:"https://ods.od.nih.gov/factsheets/iron-HealthProfessional/"},
 {id:"vitamin_a",name:"Vitamin A",role:"Supports vision and immune function.",risk:"Deficiency can lead to night blindness and xerophthalmia and increase susceptibility to infections.",groups:"Young children and people with malabsorption may be vulnerable.",url:"https://ods.od.nih.gov/factsheets/VitaminA-HealthProfessional/"},
 {id:"vitamin_d",name:"Vitamin D",role:"Supports calcium absorption and bone mineralisation.",risk:"Deficiency can contribute to rickets in children and osteomalacia in adults.",groups:"Infants, older adults and people with limited sun exposure may be vulnerable.",url:"https://ods.od.nih.gov/factsheets/Vitamind-HealthProfessional/"},
 {id:"vitamin_b12",name:"Vitamin B12",role:"Supports red blood cell formation and nerve function.",risk:"Deficiency can cause megaloblastic anaemia and neurological changes.",groups:"Older adults and people with impaired absorption or low dietary intake may be vulnerable.",url:"https://ods.od.nih.gov/factsheets/VitaminB12-HealthProfessional/"},
 {id:"folate",name:"Folate (B9)",role:"Supports DNA synthesis and cell division.",risk:"Deficiency can cause megaloblastic anaemia. Inadequate maternal folate status is associated with neural tube defects.",groups:"People who may become pregnant have particular folate requirements.",url:"https://ods.od.nih.gov/factsheets/folate-HealthProfessional/"},
 {id:"calcium",name:"Calcium",role:"Supports bone structure and muscle function.",risk:"Prolonged inadequate intake can reduce bone strength; bone disorders have multiple causes.",groups:"Growing children and older adults may be vulnerable to inadequate intake.",url:"https://ods.od.nih.gov/factsheets/Calcium-HealthProfessional/"},
 {id:"zinc",name:"Zinc",role:"Supports growth, immune function and wound healing.",risk:"Deficiency can impair growth and immune function and delay wound healing.",groups:"Children and people with malabsorption may be vulnerable.",url:"https://ods.od.nih.gov/factsheets/Zinc-HealthProfessional/"},
 {id:"iodine",name:"Iodine",role:"Supports thyroid hormone production.",risk:"Deficiency can contribute to goitre and thyroid dysfunction. Severe deficiency during pregnancy can impair neurological development.",groups:"Pregnant people and young children have particular developmental needs.",url:"https://ods.od.nih.gov/factsheets/Iodine-HealthProfessional/"},
 {id:"protein",name:"Protein",role:"Provides amino acids for tissue growth and repair.",risk:"Inadequate protein and energy intake can contribute to impaired growth and loss of tissue.",groups:"Growing children and people with increased nutritional needs may be vulnerable.",url:"https://www.who.int/health-topics/malnutrition"}
] as const;
export const bmiCategories=[
 {id:"bmi_underweight",name:"Adult underweight",color:"#b98156"},
 {id:"bmi_normal",name:"Normal BMI range",color:"#589477"},
 {id:"bmi_overweight",name:"Adult overweight",color:"#d2a153"},
 {id:"bmi_obese",name:"Adult obesity",color:"#c46d60"}
];
export type MapIndicator={id:string;name:string;description:string;category:string;higherBetter?:boolean};
export const extendedIndicators:MapIndicator[]=[
 ...bmiCategories.map(b=>({id:b.id,name:b.name,description:"Documented adult BMI classification",category:"Adult BMI",higherBetter:b.id==="bmi_normal"})),
 ...nutrients.flatMap(n=>[
  ...(n.id==="protein"?[]:[{id:n.id+"_status",name:n.name+" · measured status",description:"Below the documented biochemical reference",category:"Nutrient status"}]),
  {id:n.id+"_intake",name:n.name+" · intake below reference",description:"Intake below the documented reference",category:"Nutrient intake"},
  {id:n.id+"_status_within",name:n.name+" · status within range",description:"Within the documented biochemical reference",category:"Nutrient adequacy",higherBetter:true},
  {id:n.id+"_intake_within",name:n.name+" · intake within range",description:"Within the documented intake reference",category:"Nutrient adequacy",higherBetter:true},
  {id:n.id+"_status_above",name:n.name+" · status above range",description:"Above the documented biochemical reference",category:"Nutrient status"},
  {id:n.id+"_intake_above",name:n.name+" · intake above range",description:"Above the documented intake reference",category:"Nutrient intake"}
 ]).filter(i=>i.id!=="protein_status_within"&&i.id!=="protein_status_above"),
 {id:"dietary_diversity",name:"Low dietary diversity",description:"Below the source-defined diversity threshold",category:"Dietary patterns"},
 {id:"food_insecurity",name:"Food insecurity",description:"Below the source-defined food security reference",category:"Food security"},
 {id:"thinness",name:"Child thinness",description:"BMI-for-age below the source-defined reference",category:"Child nutrition"}
];
export function nutrientForIndicator(id:string){return nutrients.find(n=>id.startsWith(n.id+"_"));}
export function mapBands(id:string){
 const better=extendedIndicators.find(i=>i.id===id)?.higherBetter;
 return better
  ? [{label:"< 20%",color:"#bd695e"},{label:"20–<40%",color:"#d58a70"},{label:"40–<60%",color:"#d5a453"},{label:"60–<80%",color:"#a2b981"},{label:"80%+",color:"#639574"}]
  : [{label:"< 15%",color:"#83ad87"},{label:"15–<25%",color:"#a2b981"},{label:"25–<35%",color:"#d5a453"},{label:"35–<45%",color:"#d58a70"},{label:"45%+",color:"#bd695e"}];
}
export function nutritionColor(value:number|null,id:string){
 if(value===null)return "#d5d9d2";
 const bands=mapBands(id),limits=extendedIndicators.find(i=>i.id===id)?.higherBetter?[20,40,60,80]:[15,25,35,45];
 const index=limits.findIndex(limit=>value<limit);return bands[index<0?4:index].color;
}

