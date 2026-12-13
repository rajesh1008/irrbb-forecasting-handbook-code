// Local JS with substitute elements. This does not test browser layout.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('evidence/workbook9.html','utf8').split('<script>')[1].split('</script>')[0];
const ui={policy:{value:''},answer:{},levels:{},bad:{},detail:{
 replaceChildren(){this.rows=[]},
 insertRow(){let cells=[];this.rows.push(cells);return {insertCell(){let cell={};cells.push(cell);return cell}}}
}};
const ctx=vm.createContext({document:{getElementById:id=>ui[id]}});
vm.runInContext(source,ctx);
const checks=[];
for(const [id,val] of [['R',-150000],['F',600000],['S',600000],['D',312500],['G',368750],['G25',375000],['P',300000],['R,F',null],['',null],['XX',null]]){
 ui.policy.value=id;ui.policy.onchange();
 const label=ui.answer.textContent;
 if(val===null){assert(label.startsWith('Hold'));assert.equal(ui.detail.rows.length,0)}
 else{
 assert.equal(label,id+' · Change '+new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',maximumFractionDigits:0}).format(val));
 assert.equal(ui.detail.rows.length,4);
 const delta=ui.detail.rows.reduce((s,row)=>{const n=i=>Number(row[i].textContent.replace(/[£,]/g,''));return s+n(5)-n(4)},0);
 assert.equal(delta,val)}
 checks.push([id,label]);
}
assert.equal(ui.bad.textContent,'Invalid sum £450,000');
for(const q of ["facts.concat(facts)","facts.filter(r=>r.state==='rise')","facts.map(r=>({...r,edition:'old'}))"])assert.equal(vm.runInContext("pick(['D'],"+q+")",ctx),null);
fs.writeFileSync('evidence/selection9.json',JSON.stringify({runtime:process.version,scope:'Node substitute elements only',checks,broken:ui.bad.textContent,duplicate_missing_stale:'held'},null,2));
