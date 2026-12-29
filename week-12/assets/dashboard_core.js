/* Pure dashboard calculations used both by the UI and Node tests. */
(function (global) {
  "use strict";
  const ALL = "__all__";
  const PRI = ["High", "Medium", "Low"];
  const number = value => Number(value).toLocaleString("en-US", {maximumFractionDigits:0});
  const pct = (value, digits=2) => (100*value).toFixed(digits) + "%";
  const share = (part, total) => total ? part/total : 0;
  function selectView(scoring, dimension, segment, priority) {
    const config = scoring.dimensions[dimension];
    if (!config || !scoring.priorities.includes(priority)) throw Error("Unknown filter");
    const group = segment === ALL ? null : config.groups.find(r => r.name === segment);
    if (segment !== ALL && !group) throw Error("Unknown segment");
    const view = (group ? group.views : scoring.overall)[priority];
    if (!view || view.leads !== Object.values(view.priority_counts).reduce((a,b)=>a+b,0) ||
        view.leads !== view.score_bins.reduce((a,b)=>a+b,0)) throw Error("Inconsistent aggregate view");
    return {view, label: group ? group.name : "All segments", dimensionLabel:config.label,
      batchShare:share(view.leads,scoring.overall.All.leads), highShare:share(view.priority_counts.High,view.leads)};
  }
  function compareSegments(scoring, dimension) {
    const config = scoring.dimensions[dimension];
    if (!config) throw Error("Unknown dimension");
    return config.groups.map(g => ({name:g.name, leads:g.views.All.leads, mean:g.views.All.mean_score,
      high:g.views.All.priority_counts.High, highShare:share(g.views.All.priority_counts.High,g.views.All.leads)}))
      .sort((a,b)=>b.highShare-a.highShare || a.name.localeCompare(b.name));
  }
  function csvCell(value) {
    let text = value === null || value === undefined ? "" : String(value);
    if (typeof value === "string" && /^[=+@-]/.test(text)) text="'"+text;
    return '"'+text.replaceAll('"','""')+'"';
  }
  function csvForView(scoring, dimension, segment, priority) {
    const selected=selectView(scoring, dimension, segment, priority), v=selected.view;
    const rows=[["Metric","Value"],["Segment by",selected.dimensionLabel],["Segment",selected.label],
      ["Priority filter",priority],["Selected scored leads",v.leads],["Mean predicted score",v.mean_score],
      ["High count",v.priority_counts.High],["Medium count",v.priority_counts.Medium],["Low count",v.priority_counts.Low],
      ["Share of full batch",selected.batchShare],["High share in selection",selected.highShare],
      ["Synthetic data; predictions only","No observed conversion labels"]];
    v.score_bins.forEach((count,i)=>rows.push(["Score "+i*10+"–"+(i+1)*10,count]));
    return rows.map(row=>row.map(csvCell).join(",")).join("\r\n")+"\r\n";
  }
  const api={ALL,PRI,number,pct,share,selectView,compareSegments,csvForView};
  if (typeof module!=="undefined" && module.exports) module.exports=api;
  else global.LeadLoomCore=api;
})(typeof window!=="undefined" ? window : globalThis);
