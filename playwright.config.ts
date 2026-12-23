import {defineConfig} from "@playwright/test";
export default defineConfig({
 testDir:"./browser-tests",
 use:{baseURL:"http://localhost:3000",headless:true},
 webServer:[
  {command:"python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000",cwd:"services/poshan-ai",url:"http://127.0.0.1:8000/",reuseExistingServer:true,timeout:120000},
  {command:"npm run dev -- --port 3000",url:"http://localhost:3000",reuseExistingServer:true,timeout:120000}
 ]
});

