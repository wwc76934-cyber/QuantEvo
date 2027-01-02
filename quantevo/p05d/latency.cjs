// Injection changes clock inputs, never re-labels actual model decisions.
const fs=require('node:fs'),assert=require('node:assert/strict')
const {createJiti}=require('/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules/jiti/lib/jiti.cjs')
const j=createJiti(__filename,{alias:{'@earendil-works/pi-coding-agent':'/usr/local/lib/node_modules/@earendil-works/pi-coding-agent'}})
;(async()=>{
 const parent=(await j.import('/d/p.ts')).buildBudgetWarning
 const fixed=(await j.import('/d/f.ts')).buildBudgetWarning
 const wd='/tmp/w'
 fs.mkdirSync(wd+'/.qe_archive',{recursive:true})
 fs.writeFileSync(wd+'/.qe_archive/experiments.jsonl',JSON.stringify({statistics:{days:100}}))
 fs.writeFileSync(wd+'/factor.py','')
 const advise=require('/d/a.js')
 const runs={}
 for(const [name,waits,tool] of [
  ['normal',[17,17,17,17,17,17],2],
  ['high',[39,39,39,39,39,39],2],
  ['burst',[17,17,85,17,17,17],2],
  ['slow_tool',[17,17,17,17,17,17],16],
  ['heavy_compute',[17,17,17,17,17,17],44]]){
  let sec=0
  runs[name]=waits.map((w,t)=>{
    sec+=w+tool
    const a=parent(wd,sec,t+1,200,24), b=fixed(wd,sec,t+1,200,24)
    const hint=advise({turn:2,left:2,elapsed:sec,wall:200,waits:waits.slice(0,t+1),experiments:1,valid:1,latest_failed:false,distinct:1,missing:['final']})
    return {time:sec,within:sec<=200,original:!!a,fixed:!!b,early:b.includes('EARLY_SAVE'),advice:hint}
  })
 }
 const grid=[109,111,129,130].map(t=>fixed(wd,t,10,200,24).includes('EARLY_SAVE'))
 assert.deepEqual(grid,[false,true,true,false])
 assert(!fixed(wd,120,20,200,24).includes('EARLY_SAVE'))
 fs.writeFileSync(wd+'/claims.json','{}')
 fs.writeFileSync(wd+'/report.md','ok')
 assert(!fixed(wd,120,10,200,24).includes('EARLY_SAVE'))
 console.log(JSON.stringify({runs,grid}))
})().catch(e=>{console.error(e);process.exit(1)})
