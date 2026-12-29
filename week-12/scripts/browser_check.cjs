/* Real browser checks in a temporary, isolated local Chrome/Edge profile. */
"use strict";
const fs=require("node:fs"), path=require("node:path"), os=require("node:os");
const {spawn}=require("node:child_process"), {pathToFileURL}=require("node:url");
const assert=require("node:assert/strict");

const file=path.resolve(process.argv[2]||"week-12/dashboard/index.html");
const reports=path.resolve(process.argv[3]||"week-12/reports");
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function browserPath(){
  const env=process.env;
  const locations=[env["ProgramFiles(x86)"],env.ProgramFiles,env.LOCALAPPDATA].filter(Boolean);
  const candidates=locations.flatMap(base=>[
    path.join(base,"Microsoft","Edge","Application","msedge.exe"),
    path.join(base,"Google","Chrome","Application","chrome.exe"),
  ]);
  if(process.platform!=="win32")candidates.push("/usr/bin/google-chrome","/usr/lib/chromium/chromium");
  return candidates.find(p=>fs.existsSync(p));
}
async function until(fn,ms=20000){
  const end=Date.now()+ms;
  while(Date.now()<end){try{const result=await fn();if(result)return result}catch{}await wait(150)}
  throw Error("Timed out waiting for local browser state");
}
class Client{
  constructor(socket){this.ws=socket;this.seq=0;this.pending=new Map;this.errors=[];
    socket.addEventListener("message",event=>{
      const msg=JSON.parse(event.data);
      if(msg.id&&this.pending.has(msg.id)){const p=this.pending.get(msg.id);this.pending.delete(msg.id);clearTimeout(p.timer);msg.error?p.reject(Error(msg.error.message)):p.resolve(msg.result)}
      if(msg.method==="Runtime.exceptionThrown")this.errors.push(msg.params.exceptionDetails.text);
      if(msg.method==="Log.entryAdded"&&msg.params.entry.level==="error")this.errors.push(msg.params.entry.text);
    });
  }
  call(method,params={}){
    return new Promise((resolve,reject)=>{
      const id=++this.seq, timer=setTimeout(()=>{this.pending.delete(id);reject(Error("CDP timeout: "+method))},15000);
      this.pending.set(id,{resolve,reject,timer});this.ws.send(JSON.stringify({id,method,params}));
    });
  }
  async evaluate(expression){
    const out=await this.call("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(out.exceptionDetails)throw Error(out.exceptionDetails.exception?.description||out.exceptionDetails.text);
    return out.result.value;
  }
}
async function openSocket(url){
  const ws=new WebSocket(url);
  await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error("WebSocket connection timeout")),10000);
    ws.addEventListener("open",()=>{clearTimeout(timer);resolve()},{once:true});
    ws.addEventListener("error",()=>{clearTimeout(timer);reject(Error("Local CDP connection failed"))},{once:true});
  });return new Client(ws);
}
async function viewport(c,width,height,mobile){
  await c.call("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile});
  await wait(300);
  return c.evaluate("({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})");
}
async function capture(c,name){
  const result=await c.call("Page.captureScreenshot",{format:"png",captureBeyondViewport:false});
  fs.writeFileSync(path.join(reports,name),Buffer.from(result.data,"base64"));
}
async function main(){
  fs.mkdirSync(reports,{recursive:true});
  const executable=browserPath();
  if(!executable)throw Error("No installed Edge or Chrome binary found for headless browser QA");
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),"leadloom-browser-")),profile=path.join(temp,"profile"),downloads=path.join(temp,"downloads");
  fs.mkdirSync(downloads);
  let child,client;
  try{
    child=spawn(executable,["--headless=new","--disable-gpu","--disable-extensions","--no-first-run",
      "--no-default-browser-check","--disable-background-networking","--remote-debugging-port=0",
      "--remote-debugging-address=127.0.0.1","--user-data-dir="+profile,"about:blank"],{stdio:"ignore",windowsHide:true});
    let spawnError=null;child.on("error",error=>{spawnError=error});
    const active=await until(()=>{
      if(spawnError)throw spawnError;
      const portFile=path.join(profile,"DevToolsActivePort");
      return fs.existsSync(portFile)?fs.readFileSync(portFile,"utf8").split(/\r?\n/)[0]:null;
    });
    const port=Number(active), url="http://127.0.0.1:"+port;
    const target=await until(async()=>{const targets=await (await fetch(url+"/json/list")).json();return targets.find(t=>t.type==="page")});
    client=await openSocket(target.webSocketDebuggerUrl);
    await client.call("Page.enable");await client.call("Runtime.enable");await client.call("Log.enable");
    await viewport(client,1440,900,false);
    await client.call("Page.navigate",{url:pathToFileURL(file).href});
    await until(()=>client.evaluate("document.readyState==='complete' && document.getElementById('ll-ready')?.dataset.ready==='true'"));
    const payload=await client.evaluate("JSON.parse(document.getElementById('dashboard-data').textContent)");
    const before=await client.evaluate("document.getElementById('historical-fpr').dataset.value");
    assert.equal(Number(before),payload.historical.test.fpr);
    let filterCases=0;
    for(const [dimension,config] of Object.entries(payload.scoring.dimensions)){
      for(const group of [null,...config.groups]){
        for(const priority of payload.scoring.priorities){
          const expected=(group?group.views:payload.scoring.overall)[priority],name=group?group.name:"__all__";
          const actual=await client.evaluate(`(()=>{const d=document.getElementById('dimension-select'),s=document.getElementById('segment-select'),p=document.getElementById('priority-select');
            d.value=${JSON.stringify(dimension)};d.dispatchEvent(new Event('change',{bubbles:true}));
            s.value=${JSON.stringify(name)};s.dispatchEvent(new Event('change',{bubbles:true}));
            p.value=${JSON.stringify(priority)};p.dispatchEvent(new Event('change',{bubbles:true}));
            const v=id=>document.getElementById(id).dataset.value;
            return {leads:Number(v('selected-leads')),high:Number(v('selected-high')),mean:v('selected-mean')===''?null:Number(v('selected-mean')),
            nurture:Number(v('selected-nurture')),bins:[...document.querySelectorAll('#histogram .hist-bin')].map(x=>Number(x.dataset.count)),
            priorities:Object.fromEntries([...document.querySelectorAll('#priority-legend li')].map(x=>[x.dataset.priority,Number(x.dataset.count)])),
            visibleLeads:document.getElementById('selected-leads').textContent, fpr:v('historical-fpr')};})()`);
          assert.equal(actual.leads,expected.leads);assert.equal(actual.high,expected.priority_counts.High);
          assert.equal(actual.mean,expected.mean_score);assert.equal(actual.nurture,expected.priority_counts.Medium+expected.priority_counts.Low);
          assert.deepEqual(actual.bins,expected.score_bins);assert.deepEqual(actual.priorities,expected.priority_counts);
          assert.equal(actual.visibleLeads,expected.leads.toLocaleString("en-US"));assert.equal(actual.fpr,before);filterCases++;
        }
      }
    }
    await client.evaluate("document.getElementById('reset-filters').click()");
    const selectedName=await client.evaluate("(()=>{const row=document.querySelector('#segment-table tr');row.querySelector('button').click();return row.dataset.segment})()");
    assert.equal(await client.evaluate("document.getElementById('segment-select').value"),selectedName);
    const group=payload.scoring.dimensions.industry.groups.find(r=>r.name===selectedName);
    assert.equal(Number(await client.evaluate("document.getElementById('selected-leads').dataset.value")),group.views.All.leads);
    await client.evaluate("document.getElementById('reset-filters').click()");
    assert.equal(Number(await client.evaluate("document.getElementById('selected-leads').dataset.value")),payload.scoring.overall.All.leads);
    try{await client.call("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:downloads})}
    catch{await client.call("Page.setDownloadBehavior",{behavior:"allow",downloadPath:downloads})}
    await client.evaluate("document.getElementById('export-view').click()");
    const csv=await until(()=>{const p=path.join(downloads,"LeadLoom_Aggregate_View.csv");return fs.existsSync(p)?fs.readFileSync(p,"utf8"):null});
    assert.ok(csv.includes('"Selected scored leads","'+payload.scoring.overall.All.leads+'"'));
    assert.ok(csv.includes('"Synthetic data; predictions only"'));
    assert.ok(!csv.includes("lead_id"));
    assert.equal(await client.evaluate("document.getElementById('roc-canvas').dataset.drawn"),"true");
    const desktop=await viewport(client,1440,900,false);
    assert.ok(desktop.scrollWidth<=desktop.width+1,"Desktop horizontal overflow");
    await client.evaluate("window.scrollTo(0,0)");await capture(client,"dashboard_desktop.png");
    const mobile=await viewport(client,390,844,true);
    assert.ok(mobile.scrollWidth<=mobile.width+1,"Mobile horizontal overflow");
    await client.evaluate("window.scrollTo(0,0)");await capture(client,"dashboard_mobile.png");
    assert.deepEqual(client.errors,[],"Browser console errors");
    const status={status:"PASS",browser:path.basename(executable),filter_combinations_checked:filterCases,
      fixed_historical_metrics:true,drilldown_and_reset:true,aggregate_csv_download:true,roc_canvas_drawn:true,
      desktop_no_horizontal_overflow:true,mobile_no_horizontal_overflow:true,console_errors:0,
      screenshots:["dashboard_desktop.png","dashboard_mobile.png"]};
    fs.writeFileSync(path.join(reports,"week12_browser_checks.json"),JSON.stringify(status,null,2)+"\n");
    console.log(JSON.stringify(status,null,2));
  }finally{
    if(client){try{await client.call("Browser.close")}catch{}try{client.ws.close()}catch{}}
    if(child&&!child.killed)child.kill();
    await wait(500);
    try{fs.rmSync(temp,{recursive:true,force:true,maxRetries:5,retryDelay:300})}catch{}
  }
}
main().catch(err=>{const failed={status:"FAIL",reason:String(err.message||err)};
  fs.writeFileSync(path.join(reports,"week12_browser_checks.json"),JSON.stringify(failed,null,2)+"\n");
  console.error("Browser QA:",failed.reason);process.exitCode=1});
