const fs=require('node:fs'), assert=require('node:assert/strict')
const {createJiti}=require('/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules/jiti/lib/jiti.cjs')
const j=createJiti(__filename,{alias:{'@earendil-works/pi-coding-agent':'/usr/local/lib/node_modules/@earendil-works/pi-coding-agent'}})
;(async()=>{
 const r=await j.import('/d/ref.ts'),old=await j.import('/d/old.ts')
 const warn=r.buildBudgetWarning,wd='/tmp/test'
 fs.mkdirSync(wd+'/.qe_archive',{recursive:true})
 const exp=wd+'/.qe_archive/experiments.jsonl',bt=wd+'/.qe_archive/backtests.jsonl'
 assert.equal(warn(wd,29,0,100,20),'')
 assert.match(warn(wd,30,0,100,20),/NO REGISTERED/)
 assert.match(warn(wd,5,6,100,20),/NO REGISTERED/)
 const cases=JSON.parse(fs.readFileSync('/d/log.json','utf8'))
 let n=0,wrong=0,pass=0
 for(const [e,b,expected] of cases){
   fs.writeFileSync(exp,JSON.stringify(e)+'\n')
   fs.writeFileSync(bt,b?JSON.stringify(b)+'\n':'')
   const orig=old.buildEvidenceDigest(wd)
   if(expected.full_ctrl_t10!=null && orig.includes('inc_resid_t10=MISSING'))wrong++
   const code='synthetic fixture '+pass
   fs.writeFileSync(wd+'/factor.py',code)
   const code_sha256=require('node:crypto').createHash('sha256').update(code).digest('hex')
   fs.writeFileSync(exp,JSON.stringify({...e,code_sha256})+'\n')
   if(b)fs.writeFileSync(bt,JSON.stringify({...b,code_sha256})+'\n')
   const s=r.buildEvidenceDigest(wd)
   for(const [k,v] of Object.entries(expected)){
     const t=s.split(/\s/).find(x=>x.startsWith(k+'='))
     assert.ok(t && +t.split('=')[1]===v,k)
     n++
   }
   if(!b)assert.ok(s.includes('excess_2x')&&!s.includes('excess_2x='))
   if(Object.keys(expected).length===14)assert.match(s,/unavailable=none/)
   fs.unlinkSync(wd+'/factor.py')
   pass++
 }
 fs.writeFileSync(exp,JSON.stringify({statistics:{days:8}}))
 assert.equal(warn(wd,39,0,100,20),'')
 assert.match(warn(wd,40,0,100,20),/factor.py is MISSING/)
 for(const k of ['factor.py','report.md','notes.md','claims.json']) fs.writeFileSync(wd+'/'+k,'{}')
 assert.equal(warn(wd,95,19,100,20),'')
 assert.match(r.buildEvidenceDigest(wd),/no matching archive/)
 assert.match(r.renderEvidence({statistics:{mean_rank_ic:0,nw_t10:-2.84}},{backtest:{fee_1x:{Ann_Excess:0}}}),/nw_t10=-2.84/)
 console.log(JSON.stringify({pass,n,wrong,thresholds:[29,30,39,40,95],other_code_excluded:true}))
})().catch(e=>{console.error(e);process.exit(1)})
