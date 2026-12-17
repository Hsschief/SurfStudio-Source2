const elevation=el('height'), hits=new Map(), historyStack=[];
let chosen=new Set(), dirty=new Set();
const estimated=r=>r.estimatedSpeed??1500;
const fields={rise:r=>r.path.at(-1)[2]-r.path[0][2],width:r=>r.width,
  speed:estimated,air:r=>r.gap/estimated(r),notes:r=>r.notes??''};
for(const id in fields)el(id).oninput=()=>dirty.add(id);
function showFields(){
  dirty.clear();
  const group=Array.from(chosen,i=>route[i]);
  el('selection').textContent=group.length===1?'Ramp '+number(group[0]):group.length+' ramps';
  for(const [key,get] of Object.entries(fields)){
    const values=new Set(group.map(r=>key==='notes'?get(r):+get(r).toFixed(4)));
    el(key).value=values.size===1?[...values][0]:'';
    el(key).placeholder=values.size>1?'Mixed':key==='notes'?'Instructions for the selected ramps':'';
  }
}
function drawHeight(){
  const ctx=context(elevation),w=elevation.clientWidth,h=elevation.clientHeight;
  const z=route.flatMap(r=>r.path.map(p=>p[2])),lo=Math.min(...z),hi=Math.max(...z);
  let x=0;
  const tracks=route.map(r=>{
    const track=r.path.map(([a,b,c],i)=>{
      if(i)x+=Math.hypot(a-r.path[i-1][0],b-r.path[i-1][1]);
      return [x,c];
    });
    x+=r.gap;
    return track;
  });
  el('range').textContent=Math.round(lo)+' to '+Math.round(hi)+' HU';
  const paths=tracks.map(track=>track.map(([a,b])=>[20+a/x*(w-40),h-24-(b-lo)/(hi-lo||1)*(h-48)]));
  hits.set(elevation,paths.map((path,i)=>({i,path,width:7})));
  paths.forEach((path,i)=>{
    if(i&&route[i-1].stage===route[i].stage){
      ctx.setLineDash([4,4]);line(ctx,[paths[i-1].at(-1),path[0]],'#9bb9c5',1.5);ctx.setLineDash([]);
    }
    line(ctx,path,chosen.has(i)?'#ffba78':'#76ecd1',6);
    if(paths.length*24<w||chosen.has(i)){
      ctx.fillStyle='#fff';ctx.fillText(number(route[i]),path[0][0],path[0][1]-9);
    }
  });
}
// Clip every segment to the drag rectangle, including long two-point straights.
function intersects(a,b,x,y,u,v){
  let low=0,high=1;
  for(const [j,min,max] of [[0,x,u],[1,y,v]]){
    const d=b[j]-a[j];
    if(!d){if(a[j]<min||a[j]>max)return false;continue}
    const p=(min-a[j])/d,q=(max-a[j])/d;
    low=Math.max(low,Math.min(p,q));high=Math.min(high,Math.max(p,q));
  }
  return low<=high;
}
for(const canvas of [map,elevation]){
  let drag;
  canvas.onpointerdown=e=>{
    if(e.button!==0)return;
    canvas.setPointerCapture(e.pointerId);drag=[e.offsetX,e.offsetY];
  };
  canvas.onpointermove=e=>{
    if(!drag)return;
    draw();
    const ctx=canvas.getContext('2d'),[x,y]=drag;
    ctx.fillStyle='#ffba7833';ctx.strokeStyle='#ffba78';ctx.lineWidth=1;
    ctx.fillRect(x,y,e.offsetX-x,e.offsetY-y);ctx.strokeRect(x,y,e.offsetX-x,e.offsetY-y);
  };
  canvas.onpointercancel=()=>{drag=null;draw()};
  canvas.onpointerup=e=>{
    if(!drag)return;
    const [a,b]=drag,x=e.offsetX,y=e.offsetY,click=Math.hypot(a-x,b-y)<5;
    drag=null;
    const match=[];
    for(const {i,path,width} of hits.get(canvas)){
      const m=click?Math.max(width/2,8):0;
      if(path.some((p,j)=>j&&intersects(path[j-1],p,Math.min(a,x)-m,Math.min(b,y)-m,Math.max(a,x)+m,Math.max(b,y)+m)))match.push(i);
    }
    if(match.length)selectRamp(match[0],click?[match[0]]:match);
    else draw();
  };
}
function reflow(all,targets,changes){
  let shift,stage;
  for(const r of all){
    if(!shift||stage!==r.stage){shift=[0,0,0];stage=r.stage}
    const c=targets.has(r)?changes:{};
    const dz='rise' in c?c.rise-fields.rise(r):0;
    function translate(p,t){for(let j=0;j<3;j++)p[j]+=shift[j];p[2]+=dz*t}
    for(const face of [r,r.shortcut].filter(Boolean))
      face.path.forEach((p,i)=>translate(p,i/(face.path.length-1)));
    for(const b of r.obstacles||[])translate(b.center,.5);
    shift[2]+=dz;
    if('notes' in c)r.notes=c.notes;
    if('width' in c)r.width=c.width;
    if('speed' in c||'air' in c){
      const speed=c.speed??estimated(r),air=c.air??r.gap/speed;
      const diff=air*speed-r.gap;
      const h=(r.shortcut??r).headings.at(-1)*Math.PI/180;
      shift[0]+=diff*Math.cos(h);shift[1]+=diff*Math.sin(h);
      r.gap=air*speed;r.airtime=air;r.estimatedSpeed=speed;
    }
  }
}
function refresh(){
  dirty.clear();
  const indices=[...chosen];
  stages.onchange();
  selectRamp(indices[0],indices);
  el('undo').disabled=!historyStack.length;
}
function apply(){
  if(!el('edit').reportValidity())return false;
  const changes={};
  for(const key of dirty)if(key==='notes'||el(key).value!=='')
    changes[key]=key==='notes'?el(key).value:Number(el(key).value);
  if(!Object.keys(changes).length)return true;
  historyStack.push(JSON.stringify(plan));
  if(historyStack.length>30)historyStack.shift();
  reflow(ramps,new Set(Array.from(chosen,i=>route[i])),changes);
  if(Object.keys(changes).some(k=>k!=='notes')){
    evaluation=null;delete plan.evaluation;
    for(const r of ramps)delete r.laneChecks;
    el('results').textContent='Geometry changed · recheck bounds, clearance and speed before building.';
  }
  refresh();return true;
}
el('edit').onsubmit=e=>{e.preventDefault();apply()};
el('undo').onclick=()=>{
  const previous=JSON.parse(historyStack.pop());
  ramps.splice(0,ramps.length,...previous.ramps);
  evaluation=previous.evaluation;
  if(evaluation)plan.evaluation=evaluation;else delete plan.evaluation;
  el('results').textContent='';
  refresh();
};
el('export').onclick=()=>{
  if(!apply())return;
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(plan,null,2)],{type:'application/json'}));
  link.download='edited-plan.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
