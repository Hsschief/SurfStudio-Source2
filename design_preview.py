"""Self-contained local course review and route sketching."""

import json
from pathlib import Path


def render(plan):
    """Return an offline page. Keep user text out of markup and executable JS."""
    data = json.dumps(plan, allow_nan=False).replace("<", r"\u003c")
    editor = Path(__file__).with_name("design_editor.js").read_text(encoding="utf8")
    return _PAGE.replace("__EDITOR__", editor).replace("__PLAN__", data)


_PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Surf · Course study</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0b171f;color:#eaf5f8;font:16px/1.5 system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:4vw 3vw}
header,.bar{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}
small,th{font:600 12px/1.6 monospace;letter-spacing:.08em;text-transform:uppercase;color:#9bb9c5}
h1{font-size:clamp(26px,4vw,44px);margin:8px 0;letter-spacing:-.04em}
p{margin:6px 0 16px;color:#aec8d3;overflow-wrap:anywhere}
button,select{font:inherit;border:1px solid #395461;border-radius:7px;padding:6px 14px;color:inherit;background:#193441;cursor:pointer}
button:hover,select:hover{border-color:#62e2cb}
button:disabled{opacity:.5;cursor:default}
.primary{background:#76ecd1;color:#0c2026;font-weight:650}
section{margin:20px 0;background:#10252f;border:1px solid #25404c;border-radius:12px;overflow:hidden}
.bar{padding:14px 18px}
canvas{display:block;width:100%;height:clamp(250px,36vh,480px);background-color:#0a1921;
 background-image:radial-gradient(#233c48 1px,transparent 1px);background-size:20px 20px}
#pad{touch-action:none;cursor:crosshair}
#map,#height{touch-action:none;cursor:crosshair;height:clamp(180px,30vh,380px)}
#height{height:145px}
#edit{background:#193441;padding:12px 18px;display:flex;gap:10px;flex-wrap:wrap;align-items:end}
#edit label{display:grid;gap:4px;font-size:13px;color:#bfd3df;flex:1}
#edit input,#edit textarea{background:#0b171f;border:1px solid #476875;color:white;font:inherit;padding:8px;border-radius:6px;width:100%;min-width:95px}
#edit textarea{min-width:220px}
#edit .primary{min-height:38px}
#tip{font-size:13px;padding:6px 18px;margin:0}
.scroll{position:relative;overflow:auto;max-height:360px}
table{width:100%;border-collapse:collapse;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{padding:9px 16px;border-bottom:1px solid #233c48}
th{background:#193441;position:sticky;top:0}
td:first-child,th:first-child{text-align:left}
tr.active{background:#274756}
td button{padding:2px 10px}
details{padding:14px 0}
summary{cursor:pointer;font-size:20px;font-weight:600;color:#76ecd1;margin-bottom:10px}
</style>
<main>
<header><small>AI Surf &nbsp; / &nbsp; Course study</small><small id="seed"></small></header>
<h1 id="title"></h1>
<p id="prompt"></p>
<div id="spec"></div>
<p id="results" style="color:#76ecd1"></p>
<p id="warnings" style="color:#ffba78"></p>
<section>
<div class="bar"><strong>Edit course · <span id="selection"></span></strong>
<div><button id="undo" disabled>Undo</button> <button id="export" class="primary">Export edited plan</button></div></div>
<form id="edit">
<label>Rise (+) / fall (−) HU<input id="rise" type="number" step="any"></label>
<label>Width (HU)<input id="width" type="number" step="any" min="32"></label>
<label>Speed (HU/s)<input id="speed" type="number" step="any" min="1"></label>
<label>Est. airtime (s)<input id="air" type="number" min="0" step="any"></label>
<label style="flex:2">Section instructions<textarea id="notes" rows="2" placeholder="Describe the changes for these ramps"></textarea></label>
<button class="primary">Apply edits</button>
</form>
<p id="tip">Click a bank or drag a box in either view. Only changed fields apply to all selected banks. Airtime estimates horizontal gap ÷ speed. Test the landing after edits.</p>
<div class="bar"><label>Route &nbsp;<select id="stages"></select></label>
<small><span style="color:#76ecd1">━ High edge</span> &nbsp; ┄ Transfer &nbsp; <span style="color:#caa2ff">━ Shortcut</span> &nbsp; <span style="color:#ffba78">● Selected</span></small></div>
<canvas id="map" aria-label="Top view of ramps in run order"></canvas>
<div class="bar"><small>Elevation · bank centerlines</small><small id="range"></small></div>
<canvas id="height" aria-label="Elevation along the course"></canvas>
<div class="bar"><strong id="focus" aria-live="polite"></strong>
<div><button id="prev">Previous</button> <button id="next">Next</button></div></div>
<div class="bar" id="lanes" style="display:none;color:#d9baff"></div>
<div class="scroll">
<table>
<thead><tr><th>Ramp</th><th>Stage</th><th>Move</th><th>High edge</th><th>Bank</th><th>Width (u)</th><th>Gap (u)</th></tr></thead>
<tbody id="rows"></tbody>
</table>
</div>
</section>
<details>
<summary>Sketch another route</summary>
<p>Draw a single line from start to finish. Begin toward the right. An upward bend turns left.
Draw again to replace the line. Save the points and add <code>--sketch route.json</code> to your next generation command.</p>
<section><canvas id="pad" aria-label="Draw route here"></canvas>
<div class="bar"><span id="count">Ready to draw</span><button class="primary" id="save" disabled>Save route.json</button></div></section>
</details>
<small>Design targets only · Verify timing and transitions in playtests</small>
</main>
<script type="application/json" id="plan">__PLAN__</script>
<script>
'use strict';
const el=id=>document.getElementById(id);
const plan=JSON.parse(el('plan').textContent);
const {brief,seconds,ramps,prompt,seed,flow,warnings=[]}=plan;
let evaluation=plan.evaluation;
el('seed').textContent='Seed '+seed;
el('title').textContent='Tier '+brief.tier+' · '+(brief.stages===1?'Linear':brief.stages+' stages')+' · '+seconds+'s target';
el('prompt').textContent=prompt;
el('spec').textContent=[ramps.length+' ramps',brief.style,...brief.materials,'Movement study · '+flow.name].join('  /  ');
el('warnings').textContent=warnings.join(' ');
const stages=el('stages'), map=el('map'), pad=el('pad');
stages.add(new Option('Full course',''));
if(brief.stages>1) for(let n=1;n<=brief.stages;n++) stages.add(new Option('Stage '+n,n));
const number=r=>ramps.indexOf(r)+1;
let route=ramps, current=0;

function context(canvas){
  const dpr=window.devicePixelRatio||1;
  canvas.width=canvas.clientWidth*dpr;
  canvas.height=canvas.clientHeight*dpr;
  const ctx=canvas.getContext('2d');
  ctx.scale(dpr,dpr);
  ctx.lineJoin='round';
  return ctx;
}
function line(ctx,points,color,width){
  ctx.beginPath();
  for(const [x,y] of points) ctx.lineTo(x,y);
  ctx.strokeStyle=color;
  ctx.lineWidth=width;
  ctx.stroke();
}
function draw(){
  drawHeight();
  hits.set(map,[]);
  const ctx=context(map), w=map.clientWidth,h=map.clientHeight;
  const points=route.flatMap(r=>[...r.path,...(r.shortcut?.path||[]),...(r.obstacles||[]).map(b=>b.center)]);
  const bounds=i=>points.reduce(([lo,hi],p)=>[Math.min(lo,p[i]),Math.max(hi,p[i])],[Infinity,-Infinity]);
  const [xmin,xmax]=bounds(0),[ymin,ymax]=bounds(1);
  const margin=Math.max(...route.map(r=>r.width));
  const scale=Math.min((w-52)/(xmax-xmin+margin),(h-52)/(ymax-ymin+margin));
  const project=([x,y])=>[w/2+(x-(xmin+xmax)/2)*scale,h/2-(y-(ymin+ymax)/2)*scale];
  for(const [i,r] of route.entries()){
    if(i && route[i-1].stage===r.stage){
      ctx.setLineDash([4,4]);
      line(ctx,[project(route[i-1].path.at(-1)),project(r.path[0])],'#9bb9c5',1.5);
      ctx.setLineDash([]);
    }
    const path=r.path.map(project), width=Math.max(5,r.width*scale);
    hits.get(map).push({i,path,width});
    if(r.shortcut){
      const branch=r.shortcut.path.map(project);
      ctx.setLineDash([4,4]);
      line(ctx,[project(route[i-1].path.at(-1)),branch[0]],'#caa2ff',1.5);
      line(ctx,[branch.at(-1),project(route[i+1].path[0])],'#caa2ff',1.5);
      ctx.setLineDash([]);
      line(ctx,branch,'#caa2ff',Math.max(3,r.shortcut.width*scale));
    }
    line(ctx,path,chosen.has(i)?'#ffba78':r.stage%2?'#326a80':'#585f94',width);
    for(const b of r.obstacles||[]){
      ctx.save();
      ctx.translate(...project(b.center));
      ctx.rotate(-b.yaw*Math.PI/180);
      ctx.fillStyle=b.size[2]===80?'#ff758580':'#ff7585';
      const dx=Math.max(3,b.size[0]*scale),dy=Math.max(3,b.size[1]*scale);
      ctx.fillRect(-dx/2,-dy/2,dx,dy);
      ctx.restore();
    }
    const edge=path.map(([x,y],j)=>{
      const a=path[Math.max(j-1,0)], b=path[Math.min(j+1,path.length-1)];
      const dx=b[0]-a[0],dy=b[1]-a[1], k=r.side*width/(2*Math.hypot(dx,dy)||1);
      return [x+k*dy,y-k*dx];
    });
    line(ctx,edge,'#76ecd1',2);
    if(r.ridge){
      line(ctx,edge.map(([x,y],j)=>[2*x-path[j][0],2*y-path[j][1]]),'#45657a',width);
      line(ctx,edge,'#76ecd1',2);
    }
  }
  const r=route[current], [x,y]=project(r.path[0]);
  ctx.fillStyle='#ffba78';
  ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fill();
  ctx.font='bold 13px monospace';ctx.textAlign='center';ctx.lineWidth=4;ctx.strokeStyle='#0a1921';
  ctx.strokeText('#'+number(r),x,y-12);ctx.fillText('#'+number(r),x,y-12);
}
function selectRamp(i,indices=[i]){
  if(dirty.size&&!confirm('Discard unapplied edits and select another section?')){draw();return}
  chosen=new Set(indices);
  showFields();
  current=i;
  const r=route[i];
  const lanes=el('lanes');
  lanes.style.display=r.shortcut?'flex':'none';
  if(r.shortcut){
    lanes.textContent='Direct line · '+r.shortcut.width+'u wide · '+r.shortcut.inset+'u extra gap at each end';
    for(const [key,run] of Object.entries(r.laneChecks||{})){
      const span=document.createElement('span');
      span.textContent=key+' · '+run.finishes+'/'+run.trials+' finishes · '+(run.median?run.median.toFixed(2)+'s median':run.reference?run.reference.toFixed(2)+'s reference only':'unresolved');
      lanes.append(span);
    }
  }
  el('focus').textContent='Ramp '+number(r)+' · '+r.move+' · Entry Z '+Math.round(r.path[0][2])+' → '+Math.round(r.path.at(-1)[2])+' · '+r.material.split('/').pop();
  el('prev').disabled=i===0;
  el('next').disabled=i===route.length-1;
  const rows=el('rows');
  for(const [j,tr] of Array.from(rows.children).entries()) tr.classList.toggle('active',chosen.has(j));
  const box=rows.parentElement.parentElement, row=rows.children[i];
  if(row.offsetTop<box.scrollTop+40||row.offsetTop+row.offsetHeight>box.scrollTop+box.clientHeight)
    box.scrollTop=row.offsetTop-40;
  draw();
}
stages.onchange=()=>{
  if(dirty.size&&!confirm('Discard unapplied edits and switch stages?')){
    stages.value=route.length===ramps.length?'':route[0].stage;
    return;
  }
  dirty.clear();
  if(evaluation){
    const selected=stages.value?evaluation.stages[Number(stages.value)-1]:null;
    const time=selected?selected.median:evaluation.medianSum;
    const metric=!selected&&brief.stages>1?'Sum of independent stage medians':'Median finish';
    const runs=selected?[selected]:evaluation.stages;
    el('results').textContent='Offline · '+evaluation.skill+' · '+metric+' '+(time?time.toFixed(2)+'s':'unavailable')+
      ' · '+runs.reduce((n,r)=>n+r.finishes,0)+'/'+runs.reduce((n,r)=>n+r.trials,0)+' successful trials';
  }
  route=ramps.filter(r=>!stages.value||r.stage===Number(stages.value));
  el('rows').replaceChildren();
  route.forEach((r,i)=>{
    const row=el('rows').insertRow(), btn=document.createElement('button');
    btn.textContent='#'+number(r);
    btn.onclick=()=>selectRamp(i);
    row.insertCell().append(btn);
    for(const v of [r.stage,r.role+' · '+r.move+(r.ridge?' ridge':''),r.side>0?'Left':'Right',r.bank+'°',Math.round(r.width),Math.round(r.gap)])
      row.insertCell().textContent=v;
  });
  selectRamp(0);
};
el('prev').onclick=()=>selectRamp(current-1);
el('next').onclick=()=>selectRamp(current+1);
__EDITOR__
stages.onchange();
new ResizeObserver(draw).observe(map);

let stroke=[], pointer=null, size;
function sketch(){
  const ctx=context(pad);
  if(stroke.length){
    ctx.scale(pad.clientWidth/size[0],pad.clientHeight/size[1]);
    line(ctx,stroke,'#76ecd1',4);
    ctx.fillStyle='#ffba78';ctx.beginPath();ctx.arc(...stroke[0],6,0,Math.PI*2);ctx.fill();
  }
  el('save').disabled=pointer!==null||stroke.length<2;
  el('count').textContent=stroke.length?stroke.length+' points':'Ready to draw';
}
new ResizeObserver(sketch).observe(pad);
pad.onpointerdown=e=>{
  if(pointer!==null||e.button!==0) return;
  pointer=e.pointerId;
  pad.setPointerCapture(pointer);
  size=[pad.clientWidth,pad.clientHeight];
  stroke=[[Math.round(e.offsetX),Math.round(e.offsetY)]];
  sketch();
};
pad.onpointermove=e=>{
  if(e.pointerId!==pointer) return;
  const x=Math.max(0,Math.min(size[0],Math.round(e.offsetX)));
  const y=Math.max(0,Math.min(size[1],Math.round(e.offsetY)));
  const [a,b]=stroke.at(-1);
  if(Math.hypot(x-a,y-b)>=6){stroke.push([x,y]);sketch()}
};
pad.onlostpointercapture=e=>{if(e.pointerId===pointer){pointer=null;sketch()}};
el('save').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(stroke)],{type:'application/json'}));
  link.download='route.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
</script>
</html>
"""
