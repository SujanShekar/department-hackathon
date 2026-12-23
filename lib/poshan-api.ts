export const nfhsIndicators = [
 ["child_stunting_pct","Child stunting","Children under 5"],
 ["child_wasting_pct","Child wasting","Children under 5"],
 ["child_severe_wasting_pct","Severe child wasting","Children under 5"],
 ["child_underweight_pct","Child underweight","Children under 5"],
 ["child_overweight_pct","Child overweight","Children under 5"],
 ["child_anaemia_pct","Child anaemia","Children aged 6–59 months"],
 ["women_anaemia_pct","Women with anaemia","Women aged 15–49"],
 ["pregnant_anaemia_pct","Pregnant women with anaemia","Pregnant women aged 15–49"],
 ["women_bmi_below_normal_pct","Women with below-normal BMI","Women aged 15–49"],
 ["women_overweight_obese_pct","Women with overweight or obesity","Women aged 15–49"]
] as const;
export const programmeIndicators = [
 ["adequate_diet_children_pct","Adequate child diet","Children aged 6–23 months"],
 ["exclusive_breastfeeding_pct","Exclusive breastfeeding","Infants under 6 months"],
 ["iodized_salt_pct","Households using iodized salt","Households"],
 ["mothers_ifa_100days_pct","Iron and folic acid for 100 days","Mothers"],
 ["mothers_4plus_anc_pct","Four or more antenatal visits","Mothers"],
 ["women_10plus_schooling_pct","Women with 10 or more years of schooling","Women"],
 ["women_married_before_18_pct","Women married before age 18","Women aged 20–24"],
 ["improved_sanitation_pct","Improved sanitation","Population"],
 ["improved_water_pct","Improved drinking water","Population"],
 ["clean_cooking_fuel_pct","Clean cooking fuel","Households"],
 ["child_diarrhoea_pct","Child diarrhoea","Children under 5"],
 ["child_ari_pct","Child acute respiratory symptoms","Children under 5"],
 ["men_overweight_obese_pct","Men with overweight or obesity","Men"]
] as const;
export const cnnsIndicators = [
 ["anaemia_any_5_9_pct","Anaemia","Children aged 5–9"],
 ["anaemia_mild_5_9_pct","Mild anaemia","Children aged 5–9"],
 ["anaemia_moderate_5_9_pct","Moderate anaemia","Children aged 5–9"],
 ["anaemia_severe_5_9_pct","Severe anaemia","Children aged 5–9"],
 ["crp_elevated_5_9_pct","Elevated CRP","Children aged 5–9"],
 ["iron_deficiency_5_9_pct","Iron deficiency","Children aged 5–9"],
 ["vitamin_a_deficiency_1_4_pct","Vitamin A deficiency","Children aged 1–4"],
 ["vitamin_d_deficiency_1_4_pct","Vitamin D deficiency","Children aged 1–4"],
 ["zinc_deficiency_1_4_pct","Zinc deficiency","Children aged 1–4"],
 ["vitamin_b12_deficiency_1_4_pct","Vitamin B12 deficiency","Children aged 1–4"],
 ["folate_deficiency_1_4_pct","Folate deficiency","Children aged 1–4"],
 ["urinary_iodine_low_1_4_pct","Low urinary iodine","Children aged 1–4"]
] as const;
export type Numeric = number | null;
export type Observation = {nfhs5_total:Numeric; nfhs5_urban:Numeric; nfhs5_rural:Numeric; nfhs4_total:Numeric; change_pp:Numeric};
export type StateList = {indicator:string; states:{state:string; nfhs5_total:Numeric; nfhs5_urban:Numeric; nfhs5_rural:Numeric}[]};
export type Biomarker = {state:string; indicator:string; value:Numeric; population_cohort:string; survey_period:string; measurement_type:string; sample_size:Numeric; sample_size_type:string; source:string};
export type CnnsList = {national:Biomarker|null; states:Biomarker[]};
export type Insight = {indicator_key:string; nutrient:string; prevalence_pct:Numeric; population_group:string; measurement_type:string; associated_health_risks:string; nutrition_education:string; evidence_source:string};
export type CnnsPanel = {available:boolean; state:string; insights:Insight[]};
export type Cluster = {cluster_id:number; label:string; district_count:number; mean_indicators:Record<string,Numeric>; is_outlier_group:boolean};
export type Overview = {districts_covered:number; states_covered:number; kpis:Record<string,Observation>; cnns_national:CnnsPanel; clustering_summary:{profiles:Cluster[]}};
export type DistrictRow = {geo_key:string; state:string; district:string; has_low_sample_caveat:boolean; [key:string]:string|number|boolean|null};
export type StateProfile = {state:string; indicators:Record<string,Observation>; cnns_deficiencies:CnnsPanel; districts:DistrictRow[]};
export type Prediction = {imputed_features:string[]; regression:{predicted_value:number; prediction_interval_90:{lower:number;upper:number}; model_used:string; metrics:Record<string,number>}; classification:{predicted_who_tier:string; class_probabilities:Record<string,number>; reference_standard:string; model_used:string; metrics:Record<string,number>}};
export type DistrictProfile = {geo_key:string; state:string; district:string; indicators:DistrictRow; benchmarks:{state_nfhs5_total:Record<string,Numeric>; india_nfhs5_total:Record<string,Numeric>}; ml_intelligence:{predicted_child_stunting_pct:number; prediction_interval_90:{lower:number;upper:number}; predicted_who_stunting_tier:string; cluster_assignment:Cluster|null}; state_level_cnns_context:CnnsPanel};
export type ClusterResult = {cluster_id:number; is_outlier:boolean; profile:Cluster};
export type Metadata = {regression:{features:string[]; feature_medians:Record<string,number>; metrics:Record<string,number>; selected_algorithm:string}; classification:{metrics:Record<string,number>; selected_algorithm:string}; clustering:{profiles:Cluster[]}};
export type DistrictGeo = GeoJSON.FeatureCollection<GeoJSON.Geometry,{state:string; district:string; geo_key:string}>;
const cache = new Map<string,Promise<unknown>>();
export function numberOrNull(value:unknown):Numeric {
 return typeof value==="number" && Number.isFinite(value) ? value : null;
}
async function request<T>(path:string, body?:unknown):Promise<T> {
 const response=await fetch("/api/poshan/"+path,{method:body===undefined?"GET":"POST",...(body===undefined?{}:{headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})});
 if(!response.ok)throw new Error("PoshanAI service returned "+response.status);
 return await response.json() as T;
}
export function getPoshan<T>(path:string):Promise<T> {
 let pending=cache.get(path);
 if(!pending){pending=request<T>(path).catch(e=>{cache.delete(path);throw e});cache.set(path,pending)}
 return pending as Promise<T>;
}
export function postPoshan<T>(path:string,body:unknown):Promise<T>{return request<T>(path,body)}
export const api = {
 locations:(query:string)=>getPoshan<{locations:import("./data").Area[]}>("locations?"+new URLSearchParams({query})),
 overview:()=>getPoshan<Overview>("india/overview"),
 states:(indicator:string)=>getPoshan<StateList>("states?"+new URLSearchParams({indicator})),
 cnns:(indicator:string)=>getPoshan<CnnsList>("cnns/states?"+new URLSearchParams({indicator})),
 state:(state:string)=>getPoshan<StateProfile>("states/"+encodeURIComponent(state)),
 district:(key:string)=>getPoshan<DistrictProfile>("districts/"+encodeURIComponent(key)),
 geo:(state:string)=>getPoshan<DistrictGeo>("geo/districts?"+new URLSearchParams({state})),
 metadata:()=>getPoshan<Metadata>("ml/metadata"),
 predict:(features:Record<string,Numeric>)=>postPoshan<Prediction>("ml/predict-and-classify",features),
 cluster:(indicators:Record<string,number>)=>postPoshan<ClusterResult>("ml/assign-cluster",{indicators}),
 privacy:(metrics:{indicator:string;sample_size:number;value:number|null}[])=>postPoshan<{results:{indicator:string;value:Numeric;suppressed:boolean}[]}>("community/apply-privacy",metrics)
};
