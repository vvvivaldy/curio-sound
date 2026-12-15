// JSON request on stdin. The response is a one-line JSON header followed by WAV bytes.
"use strict";
const fs = require("node:fs");
const synth = require("../web/synth.js");

function run(req) {
  if(req.list) return {sounds:synth.sounds,themes:Object.fromEntries(
    Object.entries(synth.themes).map(([id,t])=>[id,t[0]])),sets:synth.sets};
  const {prompt="",set,recipe,variants=1,options={}}=req;
  if (!Number.isInteger(variants) || variants<1 || variants>8) throw Error("variants must be 1..8");
  if (set && !Object.hasOwn(synth.sets,set)) throw Error("Unknown set");
  const jobs=[];
  for(const selection of set?synth.sets[set]:[options.preset]) {
    const opt={...options};
    if(selection) opt.preset=selection;
    let base,matches=[];
    if(recipe!==undefined) {
      if(Object.keys(opt).some(k=>!["theme","seed","peak_dbfs"].includes(k)))
        throw Error("Only theme, seed and peak_dbfs can override a recipe. Edit its JSON to change the layers.");
      base=synth.validate(recipe);
      base=synth.validate({...base,...opt});
    } else {
      const guessed=synth.parse(prompt,opt);
      base=guessed.recipe;
      matches=guessed.other_matches;
    }
    for (let i=0;i<variants;i++){
      const spec=synth.validate({...base,seed:base.seed+i});
      jobs.push({recipe:spec,other_matches:matches});
    }
  }
  if(jobs.reduce((s,j)=>s+j.recipe.duration_ms,0)>(req.max_ms||60000))
    throw Error("Total render length exceeds "+(req.max_ms||60000)+" ms");
  const audio=[];
  if(!req.plan) for(const job of jobs){
    const {report,wav}=synth.render(job.recipe);
    job.report=report;
    job.bytes=wav.length;
    audio.push(wav);
  }
  process.stdout.write(JSON.stringify({jobs})+"\n");
  for (const data of audio) process.stdout.write(data);
}
try {
  const result=run(JSON.parse(fs.readFileSync(0,"utf8")));
  if(result) process.stdout.write(JSON.stringify(result)+"\n");
} catch (error) {
  process.stderr.write(error.message+"\n");
  process.exitCode=1;
}
