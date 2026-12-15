"use strict";
const $=id=>document.getElementById(id);
const {rows,words,meta}=window.CURIO;
const paths={
 heart:'<path d="M20 5c-2.6-2.7-6.1-1.6-8 1.1C10.1 3.4 6.6 2.3 4 5c-2.5 2.6-2.4 6 .2 8.6L12 21l7.8-7.4C22.4 11 22.5 7.6 20 5Z"/>',
 book:'<path d="M12 6c-2-2-6-2.7-10-1v15c4-1.8 8-1 10 1 2-2 6-2.8 10-1V5c-4-1.7-8-1-10 1Zm0 0v15"/>',
 search:'<circle cx="10.5" cy="10.5" r="8.2"/><path d="m16.5 16.5 5 5"/>',
 sort:'<path d="M3 6h18M3 12h12M3 18h6"/>',
 down:'<path d="m6 9 6 6 6-6"/>',
 play:'<path fill="currentColor" d="M7 4.5v15L20 12z"/>',
 pause:'<path stroke-width="4" d="M8 5v14M16 5v14"/>',
 copy:'<rect x="8" y="8" width="13" height="14" rx="3"/><path d="M5 17h-.5A2.5 2.5 0 0 1 2 14.5v-10A2.5 2.5 0 0 1 4.5 2h10A2.5 2.5 0 0 1 17 4.5V5"/>',
 download:'<path d="M12 2v13m-6-6 6 6 6-6M3 16v5h18v-5"/>',
 prev:'<path fill="currentColor" d="M19 5v14L8 12Z"/><path stroke-width="3" d="M5 5v14"/>',
 next:'<path fill="currentColor" d="M5 5v14l11-7Z"/><path stroke-width="3" d="M19 5v14"/>',
 volume:'<path d="M11 3 5.5 8H2v8h3.5l5.5 5zM15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
 muted:'<path d="M11 3 5.5 8H2v8h3.5l5.5 5zM16 9l6 6m-6 0 6-6"/>',
 close:'<path d="m5 5 14 14m-14 0L19 5"/>'
};
function icon(k,size=26){
 return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[k]}</svg>`;
}
const esc=s=>String(s??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
document.querySelectorAll("[data-icon]").forEach(el=>el.innerHTML=icon(el.dataset.icon));
document.querySelectorAll(".filters label").forEach(el=>el.insertAdjacentHTML("beforeend",icon("down",23)));
const phone=matchMedia("(max-width: 720px)");
const longPlaceholder=$("query").placeholder;
function promptSize(){$("query").placeholder=phone.matches?"Find sounds or music":longPlaceholder}
phone.addEventListener("change",promptSize);
promptSize();
const norm=s=>s.toLowerCase().match(/[\p{L}\d]+/gu)||[];
function terms(q){
 return norm(q).filter(k=>!["a","an","for","of","the","on","in","with","sound","sfx"].includes(k)).map(k=>{
  const variants=new Set([k]);
  for(const group of words)if(group.includes(k))group.forEach(w=>variants.add(w));
  return [k,[...variants]];
 });
}
function score(r,ts,raw){
 if(r.id===raw)return 1000;
 let n=0;
 for(const [k,alt] of ts){
  if(r.nameSet.has(k))n+=12;
  else if(alt.some(w=>r.nameSet.has(w)))n+=9;
  else if(r.otherSet.has(k))n+=6;
  else if(alt.some(w=>r.otherSet.has(w)))n+=4;
  else return -1;
 }
 return n+Number(r.idx<15&&!!ts.length);
}
const all=rows.filter(v=>window.offlineReady||v[17]).map(([id,title,cat,src,sources,tags,ms,fmt,wave,path,policy,license,sync,method,peak,hz,ch,bundled,artist,bpm,credit,desc],idx)=>({
 id,title,cat,src,sources,tags,ms,fmt,wave,path,policy,license,sync,method,peak,hz,ch,bundled,artist,bpm,credit,desc,idx,
 nameSet:new Set(norm(title)),otherSet:new Set(norm([...tags,cat,meta.categories[cat],artist,id].join(" ")))
}));
const byID=new Map(all.map(r=>[r.id,r]));
let saved=new Set(),onlyFav=false,current=all[0],found=[],pageSize=40,timer,delay;
try{saved=new Set(JSON.parse(localStorage.getItem("curio-favorites-1")||"[]").filter(k=>byID.has(k)))}catch{}
const audio=$("audio"),fmt=v=>{
 const t=Math.max(0,Math.round(v/10)||0),d=n=>String(n).padStart(2,"0");
 return d(Math.floor(t/6000))+":"+d(Math.floor(t/100)%60)+"."+d(t%100);
};
const sourceLine=r=>[meta.sources[r.src],r.artist,r.bpm?"≈"+r.bpm+" BPM":"",r.policy==="credit"?"CC BY":""].filter(Boolean).join(" · ");
for(const [v,t] of Object.entries(meta.categories))if(v!=="music"&&all.some(r=>r.cat===v))$("category").add(new Option(t,v));
for(const [v,t] of Object.entries(meta.sources))if(all.some(r=>r.sources.includes(v)))$("source").add(new Option(t,v));
function flash(text){
 clearTimeout(timer);
 $("notice").textContent=text;$("notice").hidden=false;
 timer=setTimeout(()=>$("notice").hidden=true,2600);
}
function wave(r){
 const chars="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
 let path="";
 for(let i=0;i<r.wave.length;i++){
  const h=Math.max(.15,chars.indexOf(r.wave[i])*.42);
  path+=`M${2.5+5*i} ${(28-h).toFixed(1)}v${(h*2).toFixed(1)}`;
 }
 return `<svg viewBox="0 0 400 56" preserveAspectRatio="none" aria-hidden="true"><path d="${path}" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>`;
}
function row(r){
 const fav=saved.has(r.id),active=r===current,playing=active&&!audio.paused,name=esc(r.title);
 return `<div class="grid row${active?" active":""}" data-key="${r.id}">
  <button class="start" data-action="play" aria-label="${playing?"Pause":"Play"} ${name}">${icon(playing?"pause":"play",22)}</button>
  <button class="name" data-action="info" title="${name} · Details"><strong>${name}</strong><small>${esc(sourceLine(r))}</small></button>
  <button class="wave" data-action="wave" aria-label="Play from here — ${name}">${wave(r)}</button>
  <span class="cat">${meta.categories[r.cat]}</span><time>${fmt(r.ms)}</time><span class="fmt">${r.fmt.toUpperCase()}</span>
  <div class="actions">
   <button class="${fav?"saved":""}" data-action="fav" aria-pressed="${fav}" title="Favorites" aria-label="Favorites — ${name}">${icon("heart")}</button>
   <button data-action="copy" aria-label="Copy ID — ${name}" title="Copy ID">${icon("copy",24)}</button>
   ${r.policy==="free"?`<a href="${r.path}" download="${r.id}.${r.fmt}" title="Download" aria-label="Download ${name}">${icon("download")}</a>`:`<button data-action="credit" title="Download with credits" aria-label="Download with credits">${icon("download")}</button>`}
  </div></div>`;
}
const periods=[[0,500],[500,2000],[2000,10000],[10000,60000],[60000,Infinity],[180000,Infinity]];
function apply(){
 const raw=$("query").value.trim().toLowerCase(),ts=terms(raw),cat=$("category").value,source=$("source").value;
 const rights=$("rights").value,order=$("sort").value,period=periods[$("duration").value];
 found=[];
 for(const r of all){
  if((onlyFav&&!saved.has(r.id))||(cat&&r.cat!==cat)||(source&&!r.sources.includes(source))||(rights&&r.policy!==rights))continue;
  if(period&&(r.ms<period[0]||r.ms>=period[1]))continue;
  r.rank=score(r,ts,raw);
  if(r.rank>=0)found.push(r);
 }
 found.sort((a,b)=>order==="abc"?a.title.localeCompare(b.title):order==="short"?a.ms-b.ms:order==="long"?b.ms-a.ms:order==="tempo"?(b.bpm||0)-(a.bpm||0):b.rank-a.rank);
 const n=found.length;
 $("count").textContent=n.toLocaleString("en-US")+(n===1?" sound":" sounds");
 $("favCount").textContent=saved.size;
 $("favorites").setAttribute("aria-pressed",onlyFav);
 $("rows").innerHTML=found.slice(0,pageSize).map(row).join("");
 $("nextPage").hidden=n<=pageSize;
 $("empty").hidden=!!n;
 $("empty").firstElementChild.textContent=onlyFav&&!saved.size?"Click the heart next to a sound to save it here.":"No matches. Try another word or change the filters.";
 if(found.length&&!found.includes(current)&&audio.paused)choose(found[0]);
}
function filtersChanged(){pageSize=40;apply()}
for(const id of ["category","source","duration","rights","sort"])$(id).onchange=filtersChanged;
$("source").onchange=()=>{
 if($("source").value==="esc"&&$("rights").value==="free")flash("Select “Credit required” to browse ESC-10.");
 filtersChanged();
};
$("query").oninput=()=>{clearTimeout(delay);delay=setTimeout(filtersChanged,95)};
$("favorites").onclick=()=>{onlyFav=!onlyFav;filtersChanged();window.scrollTo(0,0)};
$("reset").onclick=()=>{onlyFav=false;$("query").value="";document.querySelectorAll("select").forEach(s=>s.selectedIndex=0);filtersChanged()};
$("nextPage").onclick=()=>{
 $("rows").insertAdjacentHTML("beforeend",found.slice(pageSize,pageSize+40).map(row).join(""));
 pageSize+=40;$("nextPage").hidden=pageSize>=found.length;
};
async function copy(text,button){
 try{await navigator.clipboard.writeText(text)}catch{
  const area=document.createElement("textarea");area.value=text;
  ($("dialog").open?$("details"):document.body).append(area);area.select();
  const ok=document.execCommand("copy");area.remove();
  if(!ok){window.prompt("Copy this text",text);return}
 }
 if(button){button.textContent="Copied";setTimeout(()=>button.textContent="Copy",1600)}
 else flash("Copied · "+text);
}
function modal(title,html){
 $("details").innerHTML=`<h2 id="modalName">${esc(title)}</h2>`+html;
 $("dialog").showModal();
}
function details(r){
 const text=`${r.id}\n${r.path}`;
 const stat=`${fmt(r.ms)} · ${r.fmt.toUpperCase()} · ${r.hz/1000} kHz · ${r.ch===1?"mono":r.ch===2?"stereo":r.ch+" channels"} · ${r.peak} dBFS`;
 const cue=r.method.startsWith("author")?"Author sync point":r.method==="start"?"File start":"Estimated sync point";
 modal(r.title,`<p>${esc(sourceLine(r))} · ${r.license}</p><p>${stat}</p>
 <p>${cue} · ${r.sync} ms from the start.${r.bpm?" BPM is an estimate.":""}</p>
 ${r.desc?`<p>${esc(r.desc)}</p>`:""}<pre>${esc(text)}</pre>
 ${r.credit?`<p>${esc(r.credit)}</p>`:""}
 <button id="modalCopy" class="pill">${r.credit?"Copy credits":"Copy path"}</button>
 <a class="pill" href="${r.path}" download="${r.id}.${r.fmt}">Download ${r.fmt.toUpperCase()}</a>`);
 $("modalCopy").onclick=e=>copy(r.credit||r.path,e.currentTarget);
}
$("help").onclick=()=>{
 const picks=saved.size?[...saved].map(k=>byID.get(k)):[current];
 const text="Use the local Curio Sound library. Read AGENTS.md and check each ID with python3 curio.py info ID. Align each sound using sync_ms, preserve the credits and list the files you used.\n"+picks.map(r=>r.id+" · "+r.title+" · "+r.license).join("\n");
 modal("Curio Sound for AI agents",`<p>Open the curio-sound folder in Codex or another agent with file access. Copy this prompt to use ${saved.size?"your favorites":"the selected sound"}.</p><pre>${esc(text)}</pre>
 <button class="pill" id="modalCopy">Copy prompt</button><p>Search from the library folder</p><pre>python3 curio.py search "soft click" --max 0.3 -n 3\npython3 curio.py search --category music --min 60 -n 5</pre>
 <p>Choose “Create sound” or give your agent a brief and docs/GENERATION.md. Open a Curio JSON recipe in the browser to render it again.</p><pre>python3 curio.py make "soft click" --variants 3 --out exports/clicks</pre>`);
 $("modalCopy").onclick=e=>copy(text,e.currentTarget);
};
$("current").onclick=()=>details(current);
$("dialog").addEventListener("click",e=>{if(e.target===$("dialog")){
 const b=e.target.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)e.target.close()
}});
function mark(){
 $("play").innerHTML=icon(audio.paused?"play":"pause",28);
 $("play").setAttribute("aria-label",audio.paused?"Play":"Pause");
 for(const el of document.querySelectorAll(".row.active,.row[data-key='"+current.id+"']")){
  const on=el.dataset.key===current.id, playing=on&&!audio.paused;
  el.classList.toggle("active",on);
  const start=el.querySelector(".start");
  start.innerHTML=icon(playing?"pause":"play",22);
  start.setAttribute("aria-label",(playing?"Pause ":"Play ")+byID.get(el.dataset.key).title);
 }
}
function paint(input){input.style.setProperty("--pct",100*input.value/input.max+"%")}
function progress(){
 const t=audio.ended?0:audio.currentTime;
 $("elapsed").textContent=fmt(t*1000);
 $("seek").value=t/(audio.duration||current.ms/1000)*1000||0;paint($("seek"));
}
function choose(r){
 audio.pause();current=r;audio.src=r.path;
 $("current").firstElementChild.textContent=r.title;
 $("current").lastElementChild.textContent=sourceLine(r);
 $("total").textContent=fmt(r.ms);mark();progress();
}
async function toggle(r,ratio){
 const same=r===current;
 if(!same)choose(r);
 if(ratio!=null)audio.currentTime=Math.max(0,ratio)*r.ms/1000;
 if(same&&!audio.paused&&ratio==null){audio.pause();return}
 try{await audio.play()}catch(err){if(err.name!=="AbortError")flash("Playback failed. Check the file or download the original.")}
}
function advance(dir){
 if(!found.length)return;
 const i=found.indexOf(current);
 const r=found[i<0?0:(i+dir+found.length)%found.length];
 if(r===current){audio.currentTime=0;if(!audio.paused)return}
 toggle(r);
}
$("rows").onclick=e=>{
 const b=e.target.closest("[data-action]");if(!b)return;
 const r=byID.get(b.closest(".row").dataset.key);
 switch(b.dataset.action){
  case "play":toggle(r);break;
  case "wave":toggle(r,e.detail?(e.clientX-b.getBoundingClientRect().left)/b.clientWidth:0);break;
  case "copy":copy(r.id);break;
  case "info":case "credit":details(r);break;
  case "fav":
   if(saved.has(r.id))saved.delete(r.id);else saved.add(r.id);
   try{localStorage.setItem("curio-favorites-1",JSON.stringify([...saved]))}catch{flash("Favorites will only be available in this tab")}
   if(onlyFav)apply();
   else{b.classList.toggle("saved",saved.has(r.id));b.setAttribute("aria-pressed",saved.has(r.id));$("favCount").textContent=saved.size}
 }
};
$("seek").oninput=e=>{audio.currentTime=e.target.value/1000*(audio.duration||current.ms/1000);progress()};
$("prev").onclick=()=>advance(-1);$("next").onclick=()=>advance(1);$("play").onclick=()=>toggle(current);
function volume(){
 const silent=audio.muted||!audio.volume;$("mute").innerHTML=icon(silent?"muted":"volume");
 $("mute").setAttribute("aria-label",silent?"Unmute":"Mute");
 $("volume").value=silent?0:audio.volume*100;paint($("volume"));
}
$("mute").onclick=()=>{if(!audio.volume){audio.volume=.65;audio.muted=false}else audio.muted=!audio.muted;volume()};
$("volume").oninput=e=>{audio.muted=false;audio.volume=e.target.value/100;volume()};
audio.volume=.65;volume();
for(const name of ["play","pause","ended"])audio.addEventListener(name,mark);
audio.ontimeupdate=progress;audio.onended=progress;
audio.onerror=()=>flash("File unavailable. Check the library folder and file format.");
window.addEventListener("keydown",e=>{
 if($("dialog").open||e.altKey||e.ctrlKey||e.metaKey||e.target.matches("input,select,textarea"))return;
 if(e.key==="/"){e.preventDefault();$("query").focus()}
 if(e.code==="Space"&&!e.target.matches("button,a")){e.preventDefault();toggle(current)}
 if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();advance(e.key==="ArrowLeft"?-1:1)}
});
choose(current);apply();
