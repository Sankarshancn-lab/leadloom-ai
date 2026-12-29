"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),C=require("../assets/dashboard_core.js");
function fixture(){
 const high={leads:2,mean_score:80,priority_counts:{High:2,Medium:0,Low:0},score_bins:[0,0,0,0,0,0,0,0,2,0]};
 const med={leads:1,mean_score:50,priority_counts:{High:0,Medium:1,Low:0},score_bins:[0,0,0,0,0,1,0,0,0,0]};
 const low={leads:1,mean_score:20,priority_counts:{High:0,Medium:0,Low:1},score_bins:[0,0,1,0,0,0,0,0,0,0]};
 const all={leads:4,mean_score:57.5,priority_counts:{High:2,Medium:1,Low:1},score_bins:[0,0,1,0,0,1,0,0,2,0]};
 const views={All:all,High:high,Medium:med,Low:low};
 return {overall:views,dimensions:{industry:{label:"Industry",groups:[{name:"Toy",views}]}},priorities:["All","High","Medium","Low"]};
}
test("all segment and priority filters reconcile",()=>{
 const s=fixture();assert.equal(C.selectView(s,"industry",C.ALL,"All").view.leads,4);
 const one=C.selectView(s,"industry","Toy","High");assert.equal(one.view.leads,2);assert.equal(one.highShare,1);assert.equal(one.batchShare,.5);
});
test("unknown filter rejected",()=>{const s=fixture();assert.throws(()=>C.selectView(s,"industry","Missing","All"));assert.throws(()=>C.selectView(s,"industry",C.ALL,"Missing"))});
test("malformed totals rejected",()=>{const s=fixture();s.overall.All.leads=8;assert.throws(()=>C.selectView(s,"industry",C.ALL,"All"))});
test("comparison and export are aggregate-only",()=>{const s=fixture();assert.equal(C.compareSegments(s,"industry")[0].highShare,.5);const csv=C.csvForView(s,"industry",C.ALL,"High");assert.ok(csv.includes('"Selected scored leads","2"'));assert.ok(!csv.includes("lead_id"))});
