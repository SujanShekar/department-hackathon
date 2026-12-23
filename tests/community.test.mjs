import test from "node:test";
import assert from "node:assert/strict";
import {validateCommunity} from "../lib/community.mjs";
const row={survey:"Example",state:"Karnataka",district:"Mysuru",village:"Example village",households:12,individuals:45,indicator:"stunting",value:22,population:"Children under 5",year:2024,source:"Example source"};
test("small groups and duplicates are withheld",()=>{
 const r=validateCommunity([row,{...row,households:4},{...row}]);
 assert.equal(r.accepted.length,1);assert.equal(r.errors.length,2);
});
test("inconsistent counts across indicators are rejected",()=>{
 const r=validateCommunity([row,{...row,indicator:"wasting",households:15}]);
 assert.equal(r.errors.length,1);
});

