import {test,expect} from "@playwright/test";
test("explore state and district using search",async({page})=>{
 await page.goto("/");
 await expect(page.getByRole("heading",{name:"India Nutrition Map"})).toBeVisible();
 await page.getByRole("button",{name:"Local workspace"}).click();
 await expect(page.getByText("Synthetic demo values. Not survey estimates.")).toBeVisible();
 await page.getByPlaceholder("Search location").fill("Karnataka");
 await page.locator(".search-results").getByRole("button",{name:/Karnataka/}).first().click();
 await expect(page.locator(".snapshot h3")).toHaveText("Karnataka");
 await page.getByPlaceholder("Search location").fill("Mysuru");
 await page.locator(".search-results").getByRole("button",{name:/Mysuru/}).first().click();
 await expect(page.locator(".snapshot h3")).toHaveText("Mysuru");
 await page.getByLabel("Nutrition indicator").selectOption("wasting");
 await expect(page.locator(".metric-label")).toContainText("Wasting");
 await page.getByRole("button",{name:"Open district profile"}).click();
 await expect(page.getByRole("heading",{name:"Mysuru Nutrition Profile"})).toBeVisible();
});
test("preview and save aggregate import",async({page})=>{
 await page.goto("/surveys");
 await page.getByLabel("Aggregate estimate file").setInputFiles({
  name:"estimates.csv",mimeType:"text/csv",
  buffer:Buffer.from("geography,level,parent,indicator,value,population,year,source\nIndia,national,,stunting,22,Children under 5,2024,Test source\n")
 });
 await expect(page.getByText("1 records · 1 valid · 0 issues")).toBeVisible();
 await page.getByRole("button",{name:"Save validated aggregates"}).click();
 await expect(page.getByText(/Aggregate estimates saved/)).toBeVisible();
 await page.goto("/");
 await page.getByRole("button",{name:"Local workspace"}).click();
 await page.getByRole("button",{name:/Filters/}).click();
 await page.getByLabel("Data source").selectOption("Test source");
 await expect(page.locator(".metric-number")).toContainText("22.0");
});
test("community aggregates can be explored in district context",async({page})=>{
 await page.goto("/surveys");
 await page.getByLabel("Community aggregate file").setInputFiles({
  name:"community.csv",mimeType:"text/csv",
  buffer:Buffer.from("survey,state,district,village,households,individuals,indicator,value,population,year,source\nExample,Karnataka,Mysuru,Example Village,12,45,stunting,21,Children under 5,2024,Example survey\n")
 });
 await page.getByRole("button",{name:"Save community aggregates locally"}).click();
 await page.goto("/");
 await page.getByRole("button",{name:"Local workspace"}).click();
 await page.getByPlaceholder("Search location").fill("Example Village");
 await page.locator(".search-results").getByRole("button",{name:/Example Village/}).click();
 await expect(page.locator(".snapshot h3")).toHaveText("Example Village");
 await expect(page.locator(".metric-number")).toContainText("21.0");
 await page.getByRole("button",{name:"Open community profile"}).click();
 await expect(page.getByRole("heading",{name:"Example Village",exact:true})).toBeVisible();
 await expect(page.locator(".metric-number")).toContainText("21%");
});
test("documented assessments drive map, cards and BMI chart",async({page})=>{
 await page.goto("/surveys");
 const csv=[
  "kind,indicator,geography,level,parent,state,source,population,age_group,sex,year,reference,assessed,below,within,above,underweight,normal,overweight,obese,mean_bmi",
  "biochemical,iron,India,national,,,Test assessment,Adults 18+,Adults 18+,All,2024,Test reference,10,3,7,0,,,,,",
  "biochemical,iron,Karnataka,state,,,Test assessment,Adults 18+,Adults 18+,All,2024,Test reference,10,5,5,0,,,,,",
  "adult_bmi,adult_bmi,India,national,,,Test assessment,Adults 18+,Adults 18+,All,2024,WHO adult BMI,10,,,,1,5,3,1,24.2"
 ].join("\n");
 await page.getByLabel("Nutrition data file").setInputFiles({name:"test.csv",mimeType:"text/csv",buffer:Buffer.from(csv)});
 await expect(page.getByText(/3 assessments calculated/)).toBeVisible();
 await page.getByRole("button",{name:"Save calculated aggregates"}).click();
 await page.getByRole("link",{name:"Explore imported source"}).click();
 await page.getByLabel("Nutrition indicator").selectOption("iron_status");
 await expect(page.locator(".metric-number").first()).toContainText("30.0");
 await page.getByPlaceholder("Search location").fill("Karnataka");
 await page.locator(".search-results").getByRole("button",{name:/Karnataka/}).first().click();
 await expect(page.locator(".snapshot .metric-number")).toContainText("50.0");
 await expect(page.getByText(/20.0 percentage-point higher/)).toBeVisible();
 await page.getByRole("button",{name:"Adult BMI",exact:true}).click();
 await page.getByPlaceholder("Search location").fill("India");
 await page.locator(".search-results").getByRole("button",{name:/India/}).first().click();
 await expect(page.getByText(/10 adults assessed/)).toBeVisible();
 await expect(page.locator(".donut-legend")).toContainText("50.0%");
});
test("adult measurement import excludes ineligible records",async({page})=>{
 await page.goto("/surveys");
 await page.getByRole("button",{name:"Adult height & weight"}).click();
 await page.getByLabel("source",{exact:true}).fill("BMI test fixture");
 await page.getByLabel("year",{exact:true}).fill("2024");
 await page.getByLabel("Nutrition data file").setInputFiles({
  name:"adults.csv",mimeType:"text/csv",
  buffer:Buffer.from("age_years,height_cm,weight_kg,pregnant,postpartum,sex\n30,200,74,false,false,All\n30,200,100,false,false,All\n30,200,120,false,false,All\n16,160,50,false,false,All\n")
 });
 await expect(page.getByText(/1 records excluded/)).toBeVisible();
 await page.getByRole("button",{name:"Save calculated aggregates"}).click();
 await page.getByRole("link",{name:"Explore imported source"}).click();
 await page.getByRole("button",{name:"Adult BMI",exact:true}).click();
 await expect(page.getByText(/3 adults assessed/)).toBeVisible();
 await expect(page.locator(".donut-legend")).toContainText("33.3%");
});
test("unsupported child age group stays unavailable",async({page})=>{
 await page.goto("/");
 await page.getByRole("button",{name:"Local workspace"}).click();
 await page.getByRole("button",{name:"Ages 5–19"}).click();
 await expect(page.locator(".snapshot .metric-number")).toContainText("—");
 await page.getByRole("button",{name:"Under 5",exact:true}).click();
 await expect(page.locator(".snapshot .metric-number")).toContainText("31.4");
});

