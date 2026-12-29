/* Offline UI: no external requests, third-party JS, or row-level data. */
(function(){
  "use strict";
  const C=window.LeadLoomCore;
  const data=JSON.parse(document.getElementById("dashboard-data").textContent);
  const $=id=>document.getElementById(id);
  const el=(tag, cls, text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
  const colors={High:"#087f83",Medium:"#ce8a39",Low:"#4f7590"};
  const labels={industry:"Industry",company_size:"Company size",enquiry_type:"Enquiry type",response_time_hours:"Response time",rfq_count:"RFQ count",website_visits:"Website visits"};
  const set=(id, value, formatted)=>{const e=$(id);e.textContent=formatted===undefined?String(value):formatted;e.dataset.value=value===null?"":String(value)};
  const dimension=$("dimension-select"), segment=$("segment-select"), priority=$("priority-select");
  function option(value,text){const o=el("option","",text);o.value=value;return o}
  Object.entries(data.scoring.dimensions).forEach(([key, config])=>dimension.append(option(key,config.label)));
  function refreshSegments(){
    segment.replaceChildren(option(C.ALL,"All segments"));
    data.scoring.dimensions[dimension.value].groups.forEach(group=>segment.append(option(group.name,group.name)));
  }
  function renderDonut(view){
    const total=view.leads;let start=0;const stops=[];
    for(const key of C.PRI){
      const end=start+C.share(view.priority_counts[key],total)*100;
      if(end>start)stops.push(colors[key]+" "+start+"% "+end+"%");
      start=end;
    }
    $("queue-donut").style.background=stops.length?"conic-gradient("+stops.join(",")+")":"#e4ebef";
    $("queue-donut").setAttribute("aria-label",C.PRI.map(k=>k+": "+view.priority_counts[k]).join(", "));
    set("donut-count",total,C.number(total));
    const legend=$("priority-legend");legend.replaceChildren();
    for(const key of C.PRI){
      const count=view.priority_counts[key], item=el("li");
      item.dataset.priority=key;item.dataset.count=String(count);
      const text=el("span","legend-name",key);text.append(el("small","",key==="High"?"Score ≥60":key==="Medium"?"40–<60":"Score <40"));
      item.append(el("span","swatch "+key.toLowerCase()),text,el("strong","",C.number(count)+" · "+C.pct(C.share(count,total),1)));
      legend.append(item);
    }
  }
  function renderHistogram(view){
    const chart=$("histogram");chart.replaceChildren();
    const max=Math.max(1,...view.score_bins);
    view.score_bins.forEach((count,i)=>{
      const group=el("div","hist-bin");group.dataset.count=String(count);
      group.title=(i*10)+"–"+((i+1)*10)+": "+C.number(count)+" scored leads";
      const track=el("div","hist-track"),bar=el("div","hist-bar "+(i>=6?"high":i>=4?"medium":"low"));
      bar.style.height=(100*count/max)+"%";track.append(bar);
      group.append(el("strong","",C.number(count)),track,el("small","",i*10+"–"+(i+1)*10));chart.append(group);
    });
  }
  function renderComparison(){
    const config=data.scoring.dimensions[dimension.value];
    $("segment-title").textContent=config.label+" comparison — high-priority share";
    $("segment-column").textContent=config.label;
    const table=$("segment-table");table.replaceChildren();
    for(const row of C.compareSegments(data.scoring,dimension.value)){
      const tr=el("tr",segment.value===row.name?"segment-selected":"");
      tr.dataset.segment=row.name;
      const first=el("td"),button=el("button","segment-link",row.name);
      button.type="button";button.addEventListener("click",()=>{segment.value=row.name;renderSelection()});first.append(button);
      const share=el("td","share-cell"),wrap=el("div"),track=el("span","mini-track"),fill=el("span","mini-fill");
      fill.style.width=100*row.highShare+"%";track.append(fill);wrap.append(track,el("strong","",C.pct(row.highShare,1)));share.append(wrap);
      tr.append(first,el("td","",C.number(row.leads)),el("td","",row.mean===null?"Suppressed":row.mean.toFixed(2)),el("td","",C.number(row.high)),share);
      table.append(tr);
    }
  }
  function renderSelection(){
    const result=C.selectView(data.scoring,dimension.value,segment.value,priority.value), v=result.view;
    $("selection-label").textContent=result.dimensionLabel+" · "+result.label+" · "+(priority.value==="All"?"All priorities":priority.value)+" · Predictions only";
    set("selected-leads",v.leads,C.number(v.leads));
    set("selected-high",v.priority_counts.High,C.number(v.priority_counts.High));
    set("selected-mean",v.mean_score,v.mean_score===null?"—":v.mean_score.toFixed(2));
    set("selected-share",result.batchShare,C.pct(result.batchShare)+" of full new batch");
    set("selected-high-share",result.highShare,C.pct(result.highShare)+" of selection");
    const nurture=v.priority_counts.Medium+v.priority_counts.Low;
    set("selected-nurture",nurture,C.number(nurture));
    renderDonut(v);renderHistogram(v);renderComparison();
  }
  function reset(){
    dimension.value="industry";refreshSegments();priority.value="All";renderSelection();
  }
  dimension.addEventListener("change",()=>{refreshSegments();renderSelection()});
  segment.addEventListener("change",renderSelection);priority.addEventListener("change",renderSelection);
  $("reset-filters").addEventListener("click",reset);
  $("export-view").addEventListener("click",()=>{
    const csv=C.csvForView(data.scoring,dimension.value,segment.value,priority.value);
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"})), a=el("a");
    a.href=url;a.download="LeadLoom_Aggregate_View.csv";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  });

  const historical=data.historical, t=historical.test, all=data.scoring.overall.All;
  function renderHistorical(){
    set("criteria-count",data.criteria.filter(r=>r.status==="MET").length,data.criteria.filter(r=>r.status==="MET").length+"/"+data.criteria.length);
    set("historical-leads",historical.baseline.leads,C.number(historical.baseline.leads));
    set("historical-conversion",historical.baseline.conversion_rate,C.pct(historical.baseline.conversion_rate)+" historical conversion");
    set("overall-leads",all.leads,C.number(all.leads));
    set("test-auc",t.roc_auc,t.roc_auc.toFixed(4));
    set("historical-fpr",t.fpr,C.pct(t.fpr));
    set("fpr-margin",t.fpr_margin_percentage_points,t.fpr_margin_percentage_points.toFixed(2)+" pp below 25% limit");
    $("fpr-test-label").textContent=C.pct(t.fpr,4)+" held-out FPR · "+C.number(t.records)+" labelled test leads";
    $("fpr-fill").style.width=(100*t.fpr)+"%";
    $("fpr-explanation").textContent=C.number(t.fp)+" false positives ÷ "+C.number(t.actual_negative)+" actual non-converters = "+C.pct(t.fpr,4)+". Strict requirement: less than 25%.";
    set("validation-fpr",historical.validation_fpr,C.pct(historical.validation_fpr));
    set("specificity",t.specificity,C.pct(t.specificity));
    for(const key of ["tn","fp","fn","tp"])set(key,t[key],C.number(t[key]));
    $("matrix-total").textContent=C.number(t.records)+" historical test leads · "+C.number(t.converted)+" actual conversions";
    const rows=$("tradeoff-bars");
    for(const [name,value,color] of [["Precision",t.precision,""],["Recall",t.recall,"blue"],["Specificity",t.specificity,""],["False-negative rate",t.fnr,"amber"]]){
      const row=el("div","rate-row"),track=el("div","rate-track"),fill=el("div","rate-fill "+color);
      fill.style.width=100*value+"%";track.append(fill);row.append(el("span","",name),track,el("strong","",C.pct(value)));rows.append(row);
    }
    $("tradeoff-note").textContent=C.number(t.tp)+" of "+C.number(t.converted)+" actual conversions were identified; "+C.number(t.fn)+" were missed ("+C.pct(t.fnr)+"). Use a lower-score nurture pathway.";
    $("roc-summary").textContent="AUC "+t.roc_auc.toFixed(6)+" · score 60 operating point: FPR "+C.pct(t.fpr)+", recall "+C.pct(t.recall)+".";
    const importance=$("importance-bars"), max=Math.max(...data.importance.map(row=>Math.abs(row.mean_auc_drop)),0.001);
    for(const row of data.importance){
      const group=el("div","importance-row"), title=el("div","importance-text",labels[row.feature]||row.feature);
      title.append(el("small","",row.feature));
      const track=el("div","importance-track"), bar=el("div","importance-bar"+(row.mean_auc_drop<0?" negative":""));
      const width=50*Math.abs(row.mean_auc_drop)/max;
      bar.style.width=width+"%";bar.style.left=(row.mean_auc_drop<0?50-width:50)+"%";track.append(bar);
      const num=el("div","importance-number",(row.mean_auc_drop>=0?"+":"")+row.mean_auc_drop.toFixed(5));
      num.append(el("small","","SD "+row.std_auc_drop.toFixed(5)));group.append(title,track,num);importance.append(group);
    }
    set("quality-rows",data.quality.records,C.number(data.quality.records));
    set("quality-duplicates",data.quality.duplicate_ids,C.number(data.quality.duplicate_ids));
    set("quality-missing",data.quality.missing_values,C.number(data.quality.missing_values));
    set("quality-unseen",data.quality.unseen_category_levels,C.number(data.quality.unseen_category_levels));
    set("regression-tests",data.quality.m3_regression_tests,C.number(data.quality.m3_regression_tests));
    set("notebook-cells",data.quality.real_kernel_code_cells,C.number(data.quality.real_kernel_code_cells));
    $("action-pilot").textContent="Start with the "+C.number(all.priority_counts.High)+" high-priority leads ("+C.pct(C.share(all.priority_counts.High,all.leads))+") in a capacity-aware pilot; scores are not confirmed sales.";
    $("action-nurture").textContent=C.number(t.fn)+" actual historical conversions were below cutoff. Retain a nurture and re-scoring path for the "+C.number(all.priority_counts.Medium+all.priority_counts.Low)+" lower-priority new leads.";
    for(const row of data.criteria){const tr=el("tr");tr.append(el("td","",row.criterion),el("td","met",row.status));$("criteria-table").append(tr)}
  }
  function drawRoc(){
    const canvas=$("roc-canvas"), rect=canvas.getBoundingClientRect();
    const w=Math.max(220,rect.width),h=Math.max(200,rect.height),dpr=window.devicePixelRatio||1;
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
    const ctx=canvas.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);
    const pad={left:46,right:17,top:18,bottom:42},pw=w-pad.left-pad.right,ph=h-pad.top-pad.bottom;
    const x=v=>pad.left+v*pw,y=v=>pad.top+(1-v)*ph;
    ctx.clearRect(0,0,w,h);ctx.font="11px system-ui";ctx.lineWidth=1;
    for(const v of [0,.25,.5,.75,1]){
      ctx.strokeStyle="#e0e9ee";ctx.beginPath();ctx.moveTo(x(v),y(0));ctx.lineTo(x(v),y(1));ctx.stroke();
      ctx.beginPath();ctx.moveTo(x(0),y(v));ctx.lineTo(x(1),y(v));ctx.stroke();
      ctx.fillStyle="#526b7d";ctx.textAlign="center";ctx.fillText(C.pct(v,0),x(v),y(0)+16);
      ctx.textAlign="right";ctx.fillText(C.pct(v,0),x(0)-5,y(v)+4);
    }
    ctx.strokeStyle="#8498a6";ctx.setLineDash([5,5]);ctx.beginPath();ctx.moveTo(x(0),y(0));ctx.lineTo(x(1),y(1));ctx.stroke();ctx.setLineDash([]);
    ctx.strokeStyle="#087f83";ctx.lineWidth=2.4;ctx.beginPath();
    historical.roc_points.forEach((point,i)=>{if(i===0)ctx.moveTo(x(point[0]),y(point[1]));else ctx.lineTo(x(point[0]),y(point[1]))});ctx.stroke();
    ctx.fillStyle="#a65420";ctx.beginPath();ctx.arc(x(t.fpr),y(t.recall),5,0,2*Math.PI);ctx.fill();
    ctx.font="bold 11px system-ui";ctx.textAlign="left";ctx.fillText("Score 60",x(t.fpr)+8,y(t.recall)-8);
    ctx.fillStyle="#526b7d";ctx.font="12px system-ui";ctx.textAlign="center";ctx.fillText("False-positive rate",pad.left+pw/2,h-5);
    canvas.dataset.drawn="true";
  }
  renderHistorical();reset();drawRoc();
  if(typeof ResizeObserver!=="undefined")new ResizeObserver(drawRoc).observe($("roc-canvas"));
  else window.addEventListener("resize",drawRoc);
  $("ll-ready").dataset.ready="true";
})();
