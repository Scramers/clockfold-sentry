'use strict';
// Independent oracle. No datetime.fold or timezone data from Python.
const {readFileSync}=require('node:fs')
const cases=JSON.parse(readFileSync(0,'utf8'))
const count={local:0,utc:0,checked:0}
for(const c of cases) {
 const fmt=new Intl.DateTimeFormat('en-GB',{timeZone:c.zone,hourCycle:'h23',month:'2-digit',
   day:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})
 const wall=t=>{
  const fields=Object.fromEntries(fmt.formatToParts(t).map(p=>[p.type,p.value]))
  return fields.year+'-'+fields.month+'-'+fields.day+'T'+fields.hour+':'+fields.minute
 }
 let result=[]
 if(c.stamp.endsWith('Z')) {
   count.utc++
   const t=Date.parse(c.stamp), w=wall(t)
   const delta=(Date.parse(w+'Z')-t)/60000
   result=[w+(delta<0?'-':'+')+String(Math.floor(Math.abs(delta)/60)).padStart(2,'0')+':'+String(Math.abs(delta)%60).padStart(2,'0')]
 } else {
   count.local++
   const mid=Date.parse(c.stamp+'Z')
   for(let i=-900;i<=900;i++){
     let t=mid+i*60000;count.checked++
     if(wall(t)===c.stamp)result.push(new Date(t).toISOString().slice(0,16)+'Z')
   }
 }
 if(JSON.stringify(result)!==JSON.stringify(c.values)||c.expected!==['gap','ok','ambiguous'][result.length])throw Error('fixture '+c.key)
}
console.log(JSON.stringify({fixtures:cases.length,...count,icu:process.versions.icu,tz:process.versions.tz}))
