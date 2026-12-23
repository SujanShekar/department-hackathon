import {test,expect} from "@playwright/test";

test("published survey map and district models",async({page})=>{
 const errors:string[]=[];
 page.on("pageerror",e=>errors.push(e.message));
 await page.goto("/");
 await expect(page.locator(".snapshot .metric-number")).toContainText("30.1");
 await page.getByLabel("Nutrition indicator").selectOption("iron_deficiency_5_9_pct");
 await expect(page.locator(".snapshot .metric-number")).toContainText("17.0");
 await page.getByPlaceholder("Search location").fill("Karnataka");
 await page.locator(".search-results button").first().click();
 await expect(page.locator(".snapshot h3")).toHaveText("Karnataka");
 await expect(page.getByRole("heading",{name:"Karnataka nutrient deficiencies"})).toBeVisible();
 await page.getByLabel("Nutrition indicator").selectOption("child_stunting_pct");
 await page.getByPlaceholder("Search location").fill("Mysore");
 await page.locator(".search-results button").first().click();
 await expect(page.locator(".snapshot h3")).toHaveText("Mysore");
 await expect(page.getByText("State-level context only.",{exact:false})).toBeVisible();
 await expect(page.getByText(/Model imputation used/)).toBeVisible();
 await expect(page.getByText(/Macro precision/)).toBeVisible();
 await page.getByRole("button",{name:"Evaluate cluster assignment"}).click();
 await expect(page.getByText(/Model assignment:/)).toBeVisible();
 await page.getByRole("button",{name:"Open district profile"}).click();
 await expect(page).toHaveURL(/geoKey=karnataka__mysore/);
 await expect(page.getByRole("heading",{name:"Mysore Nutrition Profile"})).toBeVisible();
 expect(errors).toEqual([]);
});

test("service errors do not display synthetic estimates",async({page})=>{
 await page.route("**/api/poshan/**",route=>route.fulfill({status:503,json:{detail:"Unavailable"}}));
 await page.goto("/");
 await expect(page.getByRole("alert").filter({hasText:"Published survey data"})).toContainText("could not be loaded");
 await expect(page.locator(".snapshot .metric-number")).toContainText("—");
 await expect(page.getByText("Synthetic demo values. Not survey estimates.")).toHaveCount(0);
});

test("map controls, global district search and model centre",async({page})=>{
 await page.goto("/");
 await page.getByRole("button",{name:"Zoom in"}).click();
 await page.getByRole("button",{name:"Zoom out"}).click();
 await page.getByRole("button",{name:"Filters"}).click();
 await page.getByLabel("State",{exact:true}).selectOption("Karnataka");
 await page.getByLabel("District",{exact:true}).selectOption("karnataka__mysore");
 await expect(page.locator(".snapshot h3")).toHaveText("Mysore");
 await page.getByRole("button",{name:"Reset to India"}).click();
 await page.getByPlaceholder("Search location").fill("Mysore");
 await page.locator(".search-results button").first().click();
 await expect(page.locator(".snapshot h3")).toHaveText("Mysore");
 await page.goto("/ai");
 await page.getByRole("button",{name:"Run model"}).click();
 await expect(page.getByText(/ML estimate · ExtraTrees/)).toBeVisible();
 await expect(page.getByText(/Macro precision/)).toBeVisible();
});

