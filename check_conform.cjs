const {chromium}=require("playwright-core"),assert=require("node:assert/strict")
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_BIN})
 try{
 const p=await b.newPage({viewport:{width:1366,height:910}})
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 await p.goto(process.argv[2]);await p.waitForSelector('#cnFiles a',{timeout:6000})
 await p.locator('#conformDesk').scrollIntoViewIfNeeded()
 await p.locator('#conformDesk').screenshot({path:'runs/conform.png'})
 for (const mode of ['prepare','select']){
 await p.selectOption('#cnGoal',mode)
 const task=await p.evaluate(()=>{let d=new DataTransfer;document.querySelector('#cnDrag').dispatchEvent(new DragEvent('dragstart',{dataTransfer:d}));return d.getData('text/plain')})
 assert(task.includes('go ps-')&&task.includes(mode=='prepare'?'720p':'T01'))
 }
 for(const a of await p.locator('#cnFiles a').all()){
 const r=await p.request.get(new URL(await a.getAttribute('href'),process.argv[2]).href,{headers:{Range:'bytes=0-3'}})
 assert.equal(r.status(),206);assert.equal((await r.body()).toString().slice(0,2),'PK')
 }
 await p.setViewportSize({width:390,height:844});assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[]);console.log('Conform handoff, zip endpoints and mobile OK')
 }finally{await b.close()}
})()
