/* A portable sound workshop. The only persisted files are explicit user downloads. */
(() => {
  "use strict";
  const synth = globalThis.CurioSynth;
  const studio = document.createElement("dialog");
  studio.id="studio";
  studio.setAttribute("aria-labelledby","studioTitle");
  studio.innerHTML=`
    <button class="dismiss" aria-label="Закрыть генератор"></button>
    <h2 id="studioTitle">Создать звук</h2>
    <form id="studioForm">
      <label class="studioPrompt">Описание
        <input id="brief" aria-label="Описание звука" maxlength="500" autocomplete="off" value="Мягкий звук успеха">
      </label>
      <div class="suggestions">
        <button type="button">Пролёт слева направо</button>
        <button type="button">Стеклянный звон</button>
        <button type="button">Дождь по кругу</button>
      </div>
      <div class="controls">
        <label>Тип<select id="instrument" aria-label="Тип звука"><option value="">По описанию</option></select></label>
        <label>Тембр<select id="tone" aria-label="Тембр"><option value="">По описанию</option></select></label>
        <label>Длина, мс<input type="number" min="20" max="12000" step="1" id="clipLength" placeholder="Авто"></label>
      </div>
      <div class="createRow">
        <button id="generate" class="pill" type="submit">Создать 3 варианта</button>
        <button type="button" class="loadRecipe">Открыть рецепт</button>
        <input type="file" accept=".json,application/json" hidden id="recipeFile" aria-label="Файл рецепта JSON">
      </div>
    </form>
    <p role="alert" id="synthError" hidden></p>
    <section class="takes" hidden>
      <div id="takesHeading"><strong></strong><span></span></div>
      <div class="compare" role="group" aria-label="Выбор варианта"></div>
      <div class="audition">
        <button aria-label="Слушать вариант" id="listenTake"></button>
        <button class="envelope" aria-label="Слушать вариант с выбранного места"></button>
        <time id="length"></time>
      </div>
      <div class="measure"></div>
      <div class="downloads"><a id="saveWav">Скачать WAV</a><a id="saveRecipe">Сохранить рецепт JSON</a></div>
      <small id="selectionNote"></small>
    </section>
    <small class="privacy">Синтез на устройстве · WAV 48 кГц, 24 бита · Без отправки данных</small>`;
  document.body.append(studio);
  const el=sel=>studio.querySelector(sel);
  el(".dismiss").innerHTML=icon("close");
  const prompt=el("#brief"), preset=el("#instrument"), theme=el("#tone"), ms=el("#clipLength");
  for (const [k,v] of Object.entries(synth.sounds)) preset.add(new Option(v[0],k));
  for (const [k,v] of Object.entries(synth.themes)) theme.add(new Option(v[0],k));
  const preview=new Audio();
  const status=el("#synthError"), section=el(".takes"), play=el("#listenTake"), meter=el(".envelope");
  const saveWav=el("#saveWav"),saveRecipe=el("#saveRecipe");
  const objectURLs=[];
  let takes=[],chosen=0,seed=19,lastRequest="",pending=0;
  function showError(text) {
    status.hidden=!text;
    status.textContent=text;
  }
  function stop() {
    preview.pause();
    preview.currentTime=0;
  }
  function clear(){
    stop();
    pending++;
    el("#generate").disabled=false;
    el("#generate").textContent="Создать 3 варианта";
    for(const url of objectURLs)URL.revokeObjectURL(url);
    objectURLs.length=0;
    section.hidden=true;takes=[];showError("");
  }
  function blob(data,type){
    const url=URL.createObjectURL(new Blob([data],{type}));
    objectURLs.push(url);
    return url;
  }
  function markPlay() {
    play.innerHTML=icon(preview.paused?"play":"pause",25);
    play.setAttribute("aria-label",preview.paused?"Слушать вариант":"Пауза варианта");
  }
  function select(index){
    stop();
    chosen=index;
    const take=takes[index], {recipe,report}=take;
    const names=recipe.layers.map(l=>synth.sounds[l.preset][0]);
    const file="curio-"+recipe.layers[0].preset+"-"+recipe.seed;
    preview.src=take.url;
    preview.loop=recipe.loop;
    saveWav.href=take.url;
    saveWav.download=file+".wav";
    saveRecipe.href=take.json;
    saveRecipe.download=file+".recipe.json";
    el("#takesHeading strong").textContent=names.join(" + ")+" · "+synth.themes[recipe.theme][0];
    el("#takesHeading span").textContent="№ "+recipe.seed;
    el("#length").textContent=(recipe.duration_ms/1000).toFixed(3).replace(".",",")+" с";
    el(".measure").textContent=(recipe.loop?"Петля":"Акцент "+report.sync_ms+" мс")+"   ·   Пик "+report.peak_dbfs+" dBFS";
    const path=take.waveform.map((v,i)=>{
      const h=Math.max(.6,v*.27);
      return "M"+(2+i*4)+" "+(28-h)+"v"+h*2;
    }).join("");
    meter.innerHTML='<svg viewBox="0 0 448 56" preserveAspectRatio="none" aria-hidden="true"><path d="'+path+'" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>';
    for (const [i,b] of [...el(".compare").children].entries()) b.setAttribute("aria-pressed",i===index);
    markPlay();
  }
  function generate(recipe, matches=[], single=false) {
    clear();
    const id=pending;
    const button=el("#generate");
    button.disabled=true;
    button.textContent="Создаю…";
    requestAnimationFrame(()=>{
      if(id!==pending)return;
      try {
        const count=single?1:3;
        for(let i=0;i<count;i++){
          const item=synth.render({...recipe,seed:recipe.seed+i});
          item.url=blob(item.wav,"audio/wav");
          item.json=blob(JSON.stringify(item.recipe,null,2)+"\n","application/json");
          takes.push(item);
        }
        const tabs=el(".compare");
        tabs.hidden=single;
        tabs.replaceChildren();
        for(const [i,take] of takes.entries()){
          const b=document.createElement("button");
          b.textContent="Вариант "+(i+1);
          b.onclick=()=>{select(i);listen()};
          tabs.append(b);
        }
        el("#selectionNote").textContent=matches.length?"Выбран первый тип. Ещё в описании есть "+matches.map(k=>synth.sounds[k][0]).join(", ")+".":single?"Открыт сохранённый рецепт. Форма выше создаёт новый звук.":"";
        section.hidden=false;
        select(0);
      }catch(error){clear();showError(error.message)}
      finally {button.textContent="Создать 3 варианта";button.disabled=false}
    });
  }
  function create(){
    try{
      const opt={};
      if(preset.value)opt.preset=preset.value;
      if(theme.value)opt.theme=theme.value;
      if(ms.value)opt.duration_ms=ms.valueAsNumber;
      const key=JSON.stringify([prompt.value,opt]);
      seed=key===lastRequest?seed+3:19;
      lastRequest=key;
      const {recipe,other_matches}=synth.parse(prompt.value,{...opt,seed});
      generate(recipe,other_matches);
    }catch(error){clear();showError(error.message)}
  }
  async function listen(ratio){
    if(!takes.length)return;
    preview.volume=audio.volume;preview.muted=audio.muted;
    if (preview.muted || !preview.volume) showError("Громкость проигрывателя выключена");
    if(ratio!=null)preview.currentTime=ratio*takes[chosen].recipe.duration_ms/1000;
    if(!preview.paused&&ratio==null){preview.pause();return}
    try{await preview.play()}catch(e){if(e.name!=="AbortError")showError("Браузер не смог открыть WAV. Скачайте файл для проверки.")}
  }
  preview.onplay=preview.onpause=preview.onended=markPlay;
  play.onclick=()=>listen();
  meter.onclick=e=>listen(e.detail?Math.max(0,Math.min(1,(e.clientX-meter.getBoundingClientRect().left)/meter.clientWidth)):0);
  el("#studioForm").onsubmit=e=>{e.preventDefault();create()};
  for(const field of [prompt,preset,theme,ms])field.oninput=clear;
  for(const b of studio.querySelectorAll(".suggestions button")) b.onclick=()=>{
    preset.value="";theme.value="";ms.value="";
    prompt.value=b.textContent==="Дождь по кругу"?"Зацикленный дождь 3 с":b.textContent;
    create();
  };
  el(".loadRecipe").onclick=()=>el("#recipeFile").click();
  el("#recipeFile").onchange=async e=>{
    const f=e.target.files[0]; if(!f)return;
    e.target.value="";
    clear();
    const id=pending;
    try{
      if(f.size>32768) throw Error("Максимальный размер рецепта 32 КиБ");
      const recipe=synth.validate(JSON.parse(await f.text()));
      if(id===pending&&studio.open) generate(recipe,[],true);
    }catch(error){showError(error.message)}
  };
  el(".dismiss").onclick=()=>studio.close();
  studio.onclose=()=>{stop()};
  studio.onkeydown=e=>{
    e.stopPropagation();
    if(e.code==="Space"&&!e.target.matches("input,select,button,a")){e.preventDefault();listen()}
  };
  $("createSound").onclick=()=>{
    audio.pause();
    studio.showModal();
    if (!takes.length && !status.textContent && !el("#generate").disabled) create();
    prompt.focus();prompt.select();
  };
})();
