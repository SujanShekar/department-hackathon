import test from "node:test";
import assert from "node:assert/strict";
import {parseCSV,validateRows} from "../lib/aggregate.mjs";
const row={geography:"Mysuru",level:"district",parent:"Karnataka",indicator:"stunting",value:"26.8",population:"Children under 5",year:"2024",source:"Test fixture"};
test("CSV handles quoted values and line endings",()=>{
 const rows=parseCSV('geography,source\r\nMysuru,"Survey, ""A"""\r\n');
 assert.deepEqual(rows,[{geography:"Mysuru",source:'Survey, "A"'}]);
});
test("invalid and duplicate estimates are reported",()=>{
 const {accepted,errors}=validateRows([row,row,{...row,value:"101"},{...row,value:""}]);
 assert.equal(accepted.length,1);
 assert.equal(errors.length,3);
});
test("missing values remain missing",()=>{
 const {accepted,errors}=validateRows([{...row,value:""}]);
 assert.equal(accepted[0].value,null);
 assert.equal(errors.length,0);
});
test("district parent is required",()=>{
 assert.equal(validateRows([{...row,parent:""}]).errors.length,1);
});
test("unterminated CSV quotes fail",()=>assert.throws(()=>parseCSV('a\n"b')));

