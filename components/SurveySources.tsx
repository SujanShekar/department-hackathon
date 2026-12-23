export default function SurveySources(){
 return <div className="content-grid">
 <section className="surface content-card"><h2>NFHS-5 observations</h2><p>2019–21 district and state fact-sheet aggregates from MoHFW and IIPS. District low-sample flags indicate one or more estimates based on 25–49 unweighted cases.</p><p>Children's growth indicators and women's BMI categories are reported separately. Individual height, weight and average BMI are unavailable.</p></section>
 <section className="surface content-card"><h2>CNNS biomarkers</h2><p>2016–18 laboratory survey results from MoHFW and UNICEF. Anaemia and iron refer to ages 5–9; vitamin A, D, zinc, B12, folate and iodine refer to ages 1–4.</p><p>Measurements are available for India and 30 states. District pages show state context only. Missing values appear grey.</p></section>
 <section className="surface content-card"><h2>Model outputs</h2><p>Saved ExtraTrees, Random Forest and clustering models analyse district aggregates. They provide planning estimates, classifications and pattern groups. They cannot diagnose individuals.</p></section>
 <section className="surface content-card"><h2>Documentation</h2><p>The supplied service includes the data audit, dictionary and limitations in <code>services/poshan-ai/docs/</code>.</p><p>Survey definitions, measurement methods and populations can differ. Compare compatible measures and interpret associations with local context.</p></section>
 </div>;
}
