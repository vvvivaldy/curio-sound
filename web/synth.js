/* Curio Sound • shared CPU renderer for a browser and the CLI. No sample files or network. */
(function (root) {
  "use strict";
  const SR = 48000, TAU = Math.PI * 2;
  const {sin, cos, exp, log, max, min, abs, sqrt, round, floor} = Math;
  const clamp = (x, a, b) => min(b, max(a, x));
  const db = x => 10 ** (x / 20);
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  // Labels, default lengths (ms), matching terms. A trailing * means a stem.
  const sounds = {
    success: ["Успех", 590, "успех* успеш* подтвержд* готово оплат* success confirm* complete* payment"],
    error: ["Ошибка", 435, "ошиб* отказ* запрет* error reject* fail* invalid denied"],
    toggle: ["Переключатель", 124, "переключ* тумблер* свитч* toggle switch"],
    typing: ["Печать", 690, "клавиат* печат* набор typing keyboard keypress"],
    click: ["Щелчок", 73, "щелч* клик* щелк* тап тапов нажати* кнопк* click* tick tap button"],
    pop: ["Пузырёк", 158, "пузыр* бульк* поп хлопок pop bubble"],
    notify: ["Уведомление", 470, "уведом* сообщен* оповещен* сигнал* пинг notify notification* ping message alert"],
    coin: ["Монета", 375, "монет* наград* бонус* coin* reward bonus pickup"],
    jump: ["Прыжок", 260, "прыж* прыг* jump* bounce"],
    magic: ["Искры", 1160, "искр* сверкан* волшеб* маги* блеск* перелив* sparkle* magic* shimmer glitter"],
    bell: ["Колокольчик", 1440, "колокол* звон* бубен* bell* ding chime*"],
    logo: ["Заставка", 1580, "логотип* лого заставк* джингл* интро logo* jingle sting* intro ident"],
    riser: ["Нарастание", 1450, "нарастан* подъем* райзер* нагнетан* rise riser* build* swell"],
    whoosh: ["Пролёт", 465, "вжух* вуш* свуш* пролет* взмах* переход* свайп* свип* whoosh* swoosh* swish* swipe* sweep* transition*"],
    bass: ["Басовый сброс", 1090, "бас* саб саббас* дроп* bass sub subdrop boom"],
    impact: ["Удар", 680, "удар* приземл* акцент* импакт* хлоп* impact* hit slam thud landing thump"],
    glitch: ["Глитч", 352, "глитч* помех* сбой* glitch* static corrupt*"],
    shutter: ["Затвор", 234, "затвор* фотокамер* фотоаппарат* shutter camera"],
    knock: ["Стук", 285, "стук* постуч* knock* woodblock"],
    drop: ["Капля", 295, "капл* брызг* drip* drop droplet* splash"],
    kick: ["Бочка", 392, "бочк* кик kick"],
    snare: ["Малый барабан", 240, "снейр* барабан* snare drum"],
    hat: ["Хай-хэт", 122, "хэт* хет hihat hi-hat hat"],
    rain: ["Дождь", 3800, "дожд* лив* rain* shower drizzle"],
    wind: ["Ветер", 4200, "ветер ветра ветр* порыв* wind* breeze"],
    surf: ["Прибой", 5200, "прибой* прибо* волн* море моря океан* surf wave* ocean sea"],
    drone: ["Гул", 3600, "гул* дрон* эмбиент* эмбиэнт* космос фон drone* hum ambience ambient"],
  };
  const sets = {
    ui:["click","toggle","pop","notify","success","error"],
    game:["jump","coin","impact","magic","success","error"],
    motion:["whoosh","riser","impact","bass","glitch","logo"],
    beats:["kick","snare","hat","knock"],
  };
  const textures = new Set(["rain","wind","surf","drone"]);
  // pitch offset, brightness, tail factor, relative early-reflection level
  const themes = {
    clean:["Чистый",0,0,1,.045], warm:["Тёплый",-2,-.28,1.08,.12],
    glass:["Стекло",3,.46,1.38,.19], wood:["Дерево",-4,-.17,.73,.081],
    arcade:["Ретро",2,.26,.88,.036], cinema:["Кино",-6,-.12,1.33,.25],
  };
  const matches = (word,pattern) => pattern.split(" ").some(k=>k.endsWith("*")?word.startsWith(k.slice(0,-1)):k===word);
  function number(v,lo,hi,label,whole=false) {
    if (!Number.isFinite(v) || (whole && !Number.isInteger(v)) || v<lo || v>hi)
      throw Error(label+" ∈ ["+lo+", "+hi+"]"+(whole?" · целое число":""));
    return v;
  }
  function keys(value,allowed) {
    if (!value || Array.isArray(value) || typeof value!=="object") throw Error("Нужен объект JSON");
    for (const [k,v] of Object.entries(value)) {
      if (!allowed.includes(k)) throw Error("Неизвестный параметр " + k);
      if (v===null) throw Error(k+" · пропущено значение");
    }
  }
  function named(table,name) {
    if (typeof name!=="string" || !own(table,name)) throw Error("Доступны " + Object.keys(table).join(", "));
    return name;
  }
  function flag(x,name) {
    if (typeof x!=="boolean") throw Error(name+" · true / false");
    return x;
  }
  function parse(prompt, opt={}) {
    if (typeof prompt!=="string" || prompt.length>500) throw Error("Описание до 500 символов");
    keys(opt,["preset","seed","theme","duration_ms","pitch","peak_dbfs","loop"]);
    const raw=prompt.toLowerCase().replaceAll("ё","е").replace(/(\d),(\d)/g,"$1.$2");
    const positive = raw.replace(/(?:^|\s)(?:без|не|without|no|not)\s+[^,.;]+/gu," ");
    const words=positive.match(/[\p{L}0-9-]+/gu)||[];
    const has = pattern=>words.some(w=>matches(w,pattern));
    const hits=[];
    for (const word of words) {
      for (const [k,v] of Object.entries(sounds)) if (matches(word,v[2]) && !hits.includes(k)) hits.push(k);
    }
    const choice=opt.preset ?? hits[0];
    if (!choice) throw Error("Не распознал звук. Назовите действие, выберите тип или найдите запись в библиотеке.");
    const preset=named(sounds,choice);
    const theme=opt.theme ?? (has("стек* кристал* glass* crystal*")?"glass":
      has("деревян* wood*")?"wood":has("ретро* аркад* пиксел* retro arcade 8-bit 8bit chip*")?"arcade":
      has("кино* эпич* трейлер* cinematic film epic trailer")?"cinema":
      has("тепл* мягк* нежн* warm soft gentle")?"warm":"clean");
    const time=raw.match(/(?:^|\s)(\d+(?:\.\d+)?)\s*(мс|ms|миллисекунд[аы]?|секунд[аыу]?|сек|с|s|sec|seconds?)(?=$|[\s.,!?])/u);
    const len=opt.duration_ms??(time ? round(Number(time[1])*(/^(м|m)/u.test(time[2])?1:1000)) :
      round(sounds[preset][1]*(has("быстр* коротк* fast short quick")?.66:has("длин* долг* протяжн* long slow")?1.65:1)));
    const soft=has("тих* мягк* легк* нежн* soft quiet gentle subtle");
    const bright=has("ярк* светл* звонк* bright crisp sharp")?.48:has("глух* темн* приглуш* dark muffled")?-.65:soft?-.25:0;
    const pitch=opt.pitch??(has("низк* глубок* тяжел* deep low heavy")?-5:has("высок* тонк* high tiny")?5:0);
    const pan=/слева направо|left to right/u.test(positive)?[-.9,.9]:/справа налево|right to left/u.test(positive)?[.9,-.9]:0;
    const recipe=validate({version:1,theme,seed:opt.seed??1,duration_ms:len,peak_dbfs:opt.peak_dbfs??(soft?-10:-6),
      loop:opt.loop??has("петл* цикл* зацикл* луп* loop*"),
      layers:[{preset,brightness:bright,pitch,pan,reverse:has("назад обратн* реверс* reverse* backwards")} ]});
    return {recipe,other_matches:hits.filter(k=>k!==preset)};
  }

  function validate(r) {
    keys(r,["version","duration_ms","seed","theme","peak_dbfs","sync_ms","loop","layers"]);
    if (r.version!==1) throw Error("Нужен рецепт Curio версии 1");
    const ms=number(r.duration_ms,20,12000,"duration_ms",true);
    if (!Array.isArray(r.layers)||!r.layers.length||r.layers.length>12) throw Error("В рецепте от 1 до 12 слоёв");
    let work=0;
    const layers=r.layers.map(l=>{
      keys(l,["preset","at_ms","duration_ms","gain_db","pitch","brightness","pan","reverse","count","gap_ms"]);
      const at=number(l.at_ms??0,0,ms-20,"at_ms",true);
      const n=number(l.count??1,1,32,"count",true);
      const gap=number(l.gap_ms??0,n>1?10:0,n>1?ms:0,"gap_ms",true);
      const left=ms-at-gap*(n-1);
      const dur=number(l.duration_ms??left,20,ms,"layer duration_ms",true);
      if (dur>left) throw Error("Слой выходит за пределы файла. Уменьшите duration_ms, gap_ms или count.");
      work+=dur*n;
      const pan=l.pan??0;
      const pair=Array.isArray(pan)?pan:[pan,pan];
      if(pair.length!==2) throw Error("pan · число или пара");
      pair.forEach(v=>number(v,-1,1,"pan"));
      return {preset:named(sounds,l.preset),at_ms:at,duration_ms:dur,count:n,gap_ms:gap,
        pitch:number(l.pitch??0,-24,12,"pitch"),brightness:number(l.brightness??0,-1,1,"brightness"),
        reverse:flag(l.reverse??false,"reverse"),gain_db:number(l.gain_db??0,-48,12,"gain_db"),pan};
    });
    if(work>48000) throw Error("Суммарная длина всех слоёв и повторов ограничена 48 с");
    const loop=flag(r.loop??false,"loop");
    if (loop && (ms<400 || layers.some(l=>!textures.has(l.preset)||l.duration_ms!==ms||Array.isArray(l.pan))))
      throw Error("Для петли подходят дождь, прибой, ветер и гул от 400 мс. Слои должны занимать весь файл с постоянной панорамой.");
    const recipe={version:1,duration_ms:ms,theme:named(themes,r.theme??"clean"),seed:number(r.seed??1,0,2147483647,"seed",true),
      peak_dbfs:number(r.peak_dbfs??-6,-48,-1,"peak_dbfs"),loop,layers};
    if (own(r,"sync_ms")) recipe.sync_ms=number(r.sync_ms,0,ms-1,"sync_ms",true);
    return recipe;
  }

  function random(seed) {
    let v=seed|0;
    return function () {
      v=(v+0x6D2B79F5)|0;
      let a=Math.imul(v^(v>>>15),1|v);
      a^=a+Math.imul(a^(a>>>7),61|a);
      return ((a^(a>>>14))>>>0)/4294967296;
    };
  }
  function maxAmplitude(x) {
    let value=0;
    for(let i=0;i<x.length;i++) value=max(value,abs(x[i]));
    if (!Number.isFinite(value)||value<1e-8) throw Error("Нет полезного аудиосигнала");
    return value;
  }
  const ramp=(i,length)=>.5-.5*cos(Math.PI*clamp(i/length,0,1));

  // Mono source before spatialization. Positions are fractions of a layer so accents
  // follow the requested duration, without transposing the complete recording.
  function source(layer,theme,seed,n) {
    const y=new Float32Array(n), rnd=random(seed), type=layer.preset;
    const [,shift,shade,ring]=themes[theme];
    const colour=clamp(layer.brightness+shade,-1,1);
    const scale=2**((layer.pitch+shift)/12);
    const variation=1+(rnd()-.5)*.11;
    const tint=2**(colour*1.35);
    const time=n/SR;
    const soft=theme==="warm";
    function tone(at,end,hz,level,decay=6,attack=.002,to=hz,glide=0) {
      const first=round(at*n), len=min(n-first,round((end-at)*n));
      if(len<2) return;
      const startHz=clamp(hz*scale,18,18000);
      const stopHz=clamp(to*scale,18,18000);
      const step=TAU*stopHz/SR, offset=TAU*(startHz-stopHz)/SR;
      const rise=max(2,min(len*.3,attack*SR));
      const tail=max(2,min(len*.22,SR*.022));
      const release=exp(-decay/(len*ring));
      const sweep=glide>0?exp(-glide/len):1;
      let phase=0, amp=level, diff=offset;
      for(let j=0;j<len;j++){
        const f=glide>0?step+diff:step+offset*(1-j/len);
        const env=ramp(j,rise)*ramp(len-1-j,tail);
        y[first+j]+=amp*env*sin(phase);
        amp*=release;
        phase+=f;
        diff*=sweep;
      }
    }
    // Noise through two low-pass filters with different cutoffs.
    function air(at,end,lo,hi,level,shape) {
      const start=round(n*at), len=min(n-start,round(n*(end-at)));
      const a=1-exp(-TAU*clamp(lo*scale,20,15500)/SR);
      const b=1-exp(-TAU*clamp(hi*scale*tint,lo*scale*1.1,20500)/SR);
      let low=0,high=0,smoothed=0;
      const weight=level/sqrt(max(.002,b-a));
      for(let i=0;i<len;i++){
        const z=2*rnd()-1;
        low+=a*(z-low); high+=b*(z-high);
        smoothed+=b*(high-low-smoothed);
        y[start+i]+=weight*smoothed*shape(i/len)*ramp(i,min(len*.08,24))*ramp(len-i-1,min(len*.1,160));
      }
    }
    function note(at,midi,level,life=1) {
      const base=440*2**((midi-69)/12);
      const end=min(1,at+life);
      const attack=soft?.010:theme==="arcade"?.001:.004;
      const velvet=theme==="wood"?3.86:theme==="glass"?2.706:2.002;
      const detune=(1+(rnd()-.5)*.006);
      tone(at,end,base,level,5,attack);
      tone(at,end,base*detune,level*.27,3,attack*1.2);
      tone(at,end,base*velvet,.23*tint*level,8,attack*.64);
      tone(at,end,base*(theme==="glass"?5.31:3.015),.095*tint*level,11,attack*.55);
      if(theme==="arcade") {
        for(const h of [3,5,7,9,11]) if(h*base*scale<18500) tone(at,end,base*h,level/h,6,attack);
      }
      if(theme==="wood") air(at,min(end,at+.08),700,4200,.15*level,x=>exp(-10*x));
    }
    function tap(at,span,hz,level) {
      const f=hz*variation*(.92+.16*rnd()), end=min(1,at+span);
      const attack=soft?.0016:.00048;
      tone(at,end,f,level,8,attack,f*.89,9);
      tone(at,end,f*1.827,level*.57*tint,13,attack);
      tone(at,end,f*3.395,level*.24*tint,19,attack*.8);
      air(at,end,650,7600,.81*level,u=>exp(-29*u));
    }
    const notes={
      success:[[0,72,.72,.68],[.18,76,.73,.68],[.39,79,1]],
      error:[[0,57,.95,.56],[.34,52,.95],[.34,53,.17]],
      notify:[[0,76,1],[.22,83,.68]],
      coin:[[0,83,.93,.49],[.19,88,1],[.19,100,.31]],
      bell:[[0,76,.88],[.001,88,.23]],
      logo:[[0,48,.46],[.038,60,.76],[.13,67,.7],[.225,74,.68],[.303,76,.95]],
      magic:[[0,72,.86],[.07,79,.73],[.14,84,.85],[.21,86,.74],[.28,91,.83],[.39,96,.68]],
    };
    if(own(notes,type)) {
      for (const [at,midi,level,duration] of notes[type]) note(at,midi,level*(.89+.19*rnd()),duration);
      if (type==="bell") {
        tone(0,.96,1471*variation,.44,5,.002);
        tone(0,.55,3745*variation,.25*tint,6,.001);
      }
      if (type==="logo") air(0,.72,120,2400,.18,x=>sin(Math.PI*x)**3);
      if (type==="magic") for (let i=0;i<14;i++) {
        const at=.18+.61*rnd();
        tone(at,min(1,at+.21),1810+rnd()*4120,.085*tint,6,.003);
      }
    } else switch (type) {
      case "click":
        tap(0,1,878,1); tap(.19,.62,1610,.27); break;
      case "toggle":
        tap(0,.53,623,.75); tap(.32+.05*rnd(),.65,1115,1); break;
      case "knock":
        tap(0,1,315,1); tone(.006,1,152*variation,.65,6,.001);
        air(0,.54,110,1100,.34,x=>exp(-7*x)); break;
      case "typing":
        for(let i=0;i<6;i++) {
          const at=.146*i+.033*rnd();
          tap(at,.15,375+200*rnd(),.76+.23*rnd());
          tap(at+.045,.10,870,.31);
        }
        break;
      case "shutter":
        tap(0,.42,670,.9);tap(.14,.6,424,.83);tap(.5,.4,1000,.47);
        air(.06,.68,1300,6600,.5,x=>sin(x*Math.PI)**2);break;
      case "drop":
      case "pop":{
        const f=(type==="pop"?365:702)*variation;
        tone(0,1,f,1,7,.001,f*2.7,11);
        tone(.022,.7,f*1.9,.14*tint,8,.001,f*4.83,6);
        if(type==="drop") tone(.22,1,f*.84,.24,7,.002,f*1.57,19);
        break;
      }
      case "jump":
        tone(0,1,206*variation,1,1.8,.002,723,2.1);
        tone(0,.92,618*variation,.23*tint,2,.002,2114,2.1);break;
      case "riser":
      case "whoosh":{
        const rise=type==="riser", mid=.4+rnd()*.12;
        const arc=x=>rise?x**2.5*ramp(1-x,.028):exp(-((x-mid)**2)/.036)*sin(Math.PI*x);
        air(0,1,58,660,.92,arc);
        air(0,1,410,3640,.57,x=>arc(x)*(rise?x:.26+x));
        air(0,1,2100,9400,.23,x=>arc(x)**2);
        // Drifting resonances carve a pitched trail into the air.
        let phase=0;
        for(let i=0;i<n;i++){
          const x=i/n;
          const f=(rise?79*2**(x*3.71):210-142*x)*scale*variation;
          phase+=TAU*f/SR;
          y[i]+=arc(x)*(.49*sin(phase)+.15*sin(phase*2.015)+.09*sin(phase*3.003));
        }
        break;
      }
      case "impact":
      case "kick":
      case "bass":{
        const kick=type==="kick", big=type==="bass";
        const base=big?39:kick?51:65;
        tone(0,1,(big?125:kick?228:192)*variation,1,big?3:6,big?.012:.001,base,big?5:kick?21:13);
        tone(.002,.98,base*3.5,.4,7,.003,base*2,15);
        air(0,big?.88:.51,40,big?290:840,.65,x=>exp(-6*x));
        if(!big)tap(0,kick?.11:.24,kick?730:360,kick?.35:.85);
        if(type==="impact")air(.008,.96,170,4700,.33,x=>exp(-5*x));break;
      }
      case "snare":
        tone(0,.9,213*variation,1,8,.001,149,10);
        tone(0,.7,371*variation,.31,6,.001);
        air(0,1,1150,12300,1.43,x=>exp(-6*x));break;
      case "hat":
        air(0,1,5900,17400,1.25,x=>exp(-7*x));
        for(let i=0;i<8;i++)tone(0,1,3750+rnd()*6100,.095,9,.001);break;
      case "glitch":
        for(let i=0;i<9;i++){
          const at=i/9, end=at+.048+.052*rnd(), f=115*2**floor(rnd()*5);
          tone(at,end,f,.72,1,.0004,f*(.93+.15*rnd()));
          tone(at,end,3*f,.21,1,.0004);
          air(at,end,2550,11200,.42*rnd(),x=>1-x);
        }
        break;
      case "rain":
        air(0,1,290,7400,.26,x=>.82+.13*sin(9*x));
        air(0,1,70,1000,.44,()=>1);
        for(let i=0;i<time*109;i++){
          const at=rnd(), end=min(1,at+(.01+rnd()*.067)/time);
          const f=920+rnd()*4100;
          tone(at,end,f,.14+rnd()*.31,8,.0006,f*.72,12);
          air(at,end,1100,8500,.33+rnd()*.57,x=>exp(-10*x));
        }
        break;
      case "wind":
      case "surf":{
        const sea=type==="surf", phase=rnd()*2;
        const gust=x=>.51+.31*sin(x*TAU*(sea?1.18:1.55)+phase)+.095*cos(14*x+phase)+.056*sin(37*x);
        air(0,1,28,sea?450:196,.89,x=>.32+gust(x));
        air(0,1,135,sea?3500:880,.87,x=>max(0,gust(x)));
        air(0,1,720,sea?9400:2570,.41,x=>max(0,gust(x))**2);
        break;
      }
      case "drone":
        for(const multiple of [1,1.003,1.498,2.003,2.996,4.006]){
          const start=rnd()*TAU;
          let ph=start;
          for(let i=0;i<n;i++){
            ph+=TAU*82.41*scale*multiple/SR*(1+.003*sin(start+8*i/n));
            y[i]+=sin(ph)*(.55+.28*cos(start+6*i/n))/multiple;
          }
        }
        air(0,1,68,740,.104,()=>1);break;
    }
    // DC blocking and brightness tilt. Keep low frequencies out of the subsonic range.
    let low=0,dc=0;
    const alpha=1-exp(-TAU*clamp(6200*tint,480,18400)/SR);
    for(let i=0;i<n;i++){
      low+=alpha*(y[i]-low);
      dc+=.0023*(low-dc);
      y[i]=low-dc;
    }
    return y;
  }

  function encode(left,right) {
    const n=left.length, data=new Uint8Array(44+n*6);
    const view=new DataView(data.buffer);
    const str=(i,s)=>{for(const c of s)data[i++]=c.charCodeAt(0)};
    const u16=(i,v)=>view.setUint16(i,v,true),u32=(i,v)=>view.setUint32(i,v,true);
    str(0,"RIFF");u32(4,data.length-8);str(8,"WAVEfmt ");u32(16,16);
    u16(20,1);u16(22,2);u32(24,SR);u32(28,SR*6);u16(32,6);u16(34,24);
    str(36,"data");u32(40,n*6);
    for(let i=0,k=44;i<n;i++){
      const a=round(left[i]*8388607),b=round(right[i]*8388607);
      data[k++]=a;data[k++]=a>>8;data[k++]=a>>16;
      data[k++]=b;data[k++]=b>>8;data[k++]=b>>16;
    }
    return data;
  }

  function render(input) {
    const recipe=validate(input);
    const n=recipe.duration_ms*48;
    const blend=recipe.loop?min(12000,floor(n/4)):0;
    const left=new Float32Array(n+blend), right=new Float32Array(n+blend);
    const space=themes[recipe.theme][4];
    recipe.layers.forEach((l,k)=>{
      const pan=Array.isArray(l.pan)?l.pan:[l.pan,l.pan];
      const size=l.duration_ms*48+blend;
      const fade=min(size/6,textures.has(l.preset)?4800:460);
      for(let j=0;j<l.count;j++){
        const at=(l.at_ms+l.gap_ms*j)*48;
        const seed=(recipe.seed+101*j+Math.imul(k,2654435761))|0;
        const x=source(l,recipe.theme,seed,size);
        if(l.reverse) x.reverse();
        const norm=db(l.gain_db)/maxAmplitude(x);
        const ambience=textures.has(l.preset);
        for(let i=0;i<size;i++){
          const side=(pan[0]+(pan[1]-pan[0])*i/(size-1)+1)*Math.PI/4;
          const fadeIn=ambience||l.reverse?fade:10;
          const level=norm*ramp(i,fadeIn)*ramp(size-1-i,l.reverse?10:fade);
          const echo=ambience?.49:space;
          left[at+i]+=level*cos(side)*(x[i]+echo*((x[i-643]||0)+.62*(x[i-1399]||0)));
          right[at+i]+=level*sin(side)*(x[i]+echo*((x[i-859]||0)+.59*(x[i-1643]||0)));
        }
      }
    });
    // The sample immediately before the loop boundary is adjacent to x[n] in
    // the extended signal. Crossfade back into the head instead of fading to zero.
    for(let i=0;i<blend;i++) {
      const t=i/(blend-1)*Math.PI/2;
      for(const x of [left,right]) x[i]=x[i+n]*cos(t)+x[i]*sin(t);
    }
    const a=left.subarray(0,n),b=right.subarray(0,n);
    let hi=0,energy=0,peak=0;
    const profile=new Float32Array(112);
    for(let i=0;i<n;i++){
      const v=max(abs(a[i]),abs(b[i]));
      if (v>hi) { hi=v;peak=i; }
      const col=floor(i*profile.length/n);
      profile[col]=max(profile[col],v);
      energy+=a[i]**2+b[i]**2;
    }
    if (!Number.isFinite(energy)||hi<1e-8) throw Error("Нет полезного аудиосигнала");
    const scale=db(recipe.peak_dbfs)/hi;
    let onset=-1;
    for(let i=0;i<n;i++) {
      if(onset<0 && max(abs(a[i]),abs(b[i]))>=hi*.09)onset=i;
      a[i]*=scale;b[i]*=scale;
    }
    const first=recipe.layers[0], kind=first.preset;
    const peakCue=first.reverse || ["riser","whoosh"].includes(kind);
    const anchor=textures.has(kind)?0:peakCue?peak:onset;
    const report={
      duration_ms:recipe.duration_ms,hz:SR,channels:2,bits:24,
      peak_dbfs:recipe.peak_dbfs,rms_dbfs:round(100*10*Math.log10(energy/(2*n)*scale*scale))/100,
      peak_ms:round(peak/48),onset_ms:round(onset/48),
      sync_ms:recipe.sync_ms??min(recipe.duration_ms-1,round(anchor/48)),
      sync_method:own(recipe,"sync_ms")?"user":textures.has(kind)?"start":peakCue?"estimated-peak":"estimated-onset",
      loop:recipe.loop,
    };
    return {recipe,report,wav:encode(a,b),waveform:Array.from(profile,v=>round(100*sqrt(v/hi)))};
  }
  const api={parse,validate,render,sounds,themes,sets};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.CurioSynth=api;
})(globalThis);
