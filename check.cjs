const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME_BIN})
try{
 const p=await b.newPage({viewport:{width:1440,height:960}})
 const errors=[];p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(process.argv[2]);await p.waitForSelector('#clips button',{timeout:5000})
 await p.waitForFunction(()=>document.querySelector('#v').readyState>=2,null,{timeout:7000})
 await p.waitForTimeout(650)
 await p.screenshot({path:'runs/ui-test.png',fullPage:true})
 if(await p.isDisabled("#drag")){assert((await p.innerText("#panel")).includes("48, 49, 108, 109"));assert((await p.innerText("#panel")).includes("Color shift"));console.log("Both comparisons present")}
 if((await p.textContent("#passInfo")).includes("Fresh case")){const task=await p.evaluate(()=>{let d=new DataTransfer;document.querySelector("#drag").dispatchEvent(new DragEvent("dragstart",{dataTransfer:d}));return d.getData("text/plain")});assert(task.includes("No candidates exist")&&task.includes("speech V01"));console.log("Fresh handoff OK");return}
 await p.click('#compare')
 await p.waitForFunction(()=>document.querySelector('#b').readyState>=2,null,{timeout:5000})
 await p.click('.item button');await p.waitForTimeout(400)
 await p.click('#compare')
 await p.evaluate(()=>jump(90));await p.waitForTimeout(400)
 if(await p.getByText("Compare color",{exact:false}).count()){await p.getByText("Compare color",{exact:false}).click();await p.waitForTimeout(500);assert(await p.evaluate(()=>Math.floor(v.currentTime*24)==89 && other=="V02" && split));await p.click("#compare")}
 assert(await p.isVisible('#risk'))
 for(const t of ['Tools','Evidence','Activity','Review'])await p.click('[data-tab="'+t+'"]')
 await p.selectOption('#asset','V01')
 const task=await p.evaluate(()=>{let d=new DataTransfer;document.querySelector('#drag').dispatchEvent(new DragEvent('dragstart',{dataTransfer:d}));return d.getData('text/plain')})
 assert(task.includes('go ps-'))
 await p.setViewportSize({width:390,height:844})
 assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[]);console.log('Viewer, split, overlay, controls, plain-text task, mobile width OK')
}finally{await b.close()}
})()
