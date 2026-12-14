'use strict';
(()=>{
const $=id=>document.getElementById(id);
const menu=$('menu'),drawer=$('drawer');
const onFile=location.protocol==='file:';
if(onFile)for(const a of document.querySelectorAll('a[href]')){
  const href=a.getAttribute('href');
  if(!href.startsWith('.'))continue;
  const [p,f]=href.split('#');
  if(p.endsWith('/'))a.href=p+'index.html'+(f?'#'+f:'');
}
document.addEventListener('click',ev=>{
 const t=ev.target;
 if(!menu.contains(t))menu.open=false;
 const b=t.closest('[data-panel]');
 if(b){
   const cats=b.dataset.panel==='categories';
   $('drawtitle').textContent=cats?'Categories':'Menu';
   $('catmenu').hidden=!cats;
   $('pagelinks').hidden=cats;
   drawer.showModal();drawer.scrollTop=0;
 }else if(drawer.open&&(t===drawer||t.closest('a,[data-dismiss]')))drawer.close();
});
document.addEventListener('keydown',e=>{if(e.key==='Escape')menu.open=false});
const tool=$('tool');if(!tool)return;
const scope='parcel-edition-2/'+tool.dataset.key;
const message=t=>$('status').textContent=t;
const restore=()=>{try{return JSON.parse(localStorage.getItem(scope))}catch{return null}};
const save=v=>{try{localStorage.setItem(scope,JSON.stringify(v));message('Saved on this device.')}catch{message('Use Download to keep your changes.')}};
const download=(a,text,ext)=>{
 const csv=ext==='csv';const url=URL.createObjectURL(new Blob([csv?'\uFEFF':'',text],{type:csv?'text/csv;charset=utf-8':'text/plain;charset=utf-8'}));
 a.href=url;a.download=tool.dataset.key+'.'+ext;
 setTimeout(()=>URL.revokeObjectURL(url),60000);
};
const previous=restore();
let reset=()=>{};
const tbl=$('table');
if(tbl){
 const body=tbl.tBodies[0], labels=[...tbl.querySelectorAll('th')].map(el=>el.textContent);
 const sample=[...body.rows].map(row=>[...row.cells].slice(0,4).map(td=>td.textContent));
 const formula={order:(a,b,c)=>a*b+c,sum:(a,b,c)=>a+b+c,unit:(a,b,c)=>c>0?(a+b)/c:NaN,left:(a,b,c)=>a-b-c,gap:(a,b,c)=>a+b-c,volume:(a,b,c)=>a*b*c/1000,delta:(a,b,c)=>(a-b)*c,percent:(a,b,c)=>(a+b)*(1+c/100)}[tbl.dataset.op];
 const read=row=>[...row.querySelectorAll('input')].map(x=>x.value);
 const data=()=>[...body.rows].map(read);
 const calc=row=>{
    const nums=read(row).slice(1);
    const value=nums.every(v=>v.trim()!==''&&Number.isFinite(+v))?formula(...nums.map(Number)):NaN;
    const output=row.querySelector('output');
    output.value=Number.isFinite(value)?String(Number(value.toFixed(3))):'—';
    output.classList.toggle('negative',Number(output.value)<0);
    if(row.rowIndex===1&&$('liveValue'))$('liveValue').textContent=output.value;
 };
 const relabel=()=>[...body.rows].forEach((row,i)=>{
   row.querySelectorAll('input').forEach((x,j)=>x.setAttribute('aria-label',labels[j]+', row '+(i+1)));
   row.querySelector('button').setAttribute('aria-label','Remove row '+(i+1));
   row.querySelector('button').disabled=body.rows.length<=1;
   calc(row);
 });
 const add=row=>{
   const r=body.insertRow();
   row.forEach((val,i)=>{
     const cell=r.insertCell(),x=document.createElement('input');
     cell.dataset.label=labels[i];x.type=i?'number':'text';
     if(i){x.step='any';x.inputMode='decimal'}else{x.maxLength=80}
     x.value=val;cell.append(x);
   });
   const c=r.insertCell(),amount=document.createElement('output'),del=document.createElement('button');
   c.dataset.label=labels[4];del.textContent='×';del.className='remove';
   del.onclick=()=>{r.remove();relabel();save(data())};
   c.append(amount,del);return r;
 };
 const paint=rows=>{body.replaceChildren();rows.forEach(add);relabel()};
 if(Array.isArray(previous)&&previous.length>0&&previous.every(v=>Array.isArray(v)&&v.length===4&&v.every(a=>typeof a==='string'))){paint(previous);message('Saved rows restored.')}else paint(sample);
 body.addEventListener('input',e=>{calc(e.target.closest('tr'));save(data())});
 $('add').onclick=()=>{const r=add(['','','','']);relabel();r.querySelector('input').focus();save(data())};
 const quote=val=>{
   if(/^[\s\x00-\x1f]*[=+@-]/.test(val)&&!/^[-+]?\d+(\.\d+)?$/.test(val.trim()))val="'"+val;
   return '"'+val.replaceAll('"','""')+'"';
 };
 $('export').onclick=e=>{
   const rows=[...body.rows].map(r=>[...read(r),r.querySelector('output').value]);
   download(e.currentTarget,[labels,...rows].map(row=>row.map(quote).join(',')).join('\r\n'),'csv');
 };
 reset=()=>paint(sample);
}else{
 const checks=[...tool.querySelectorAll('input[type=checkbox]')],req=$('request'),sample=req.value;
 const data=()=>({done:checks.map(x=>x.checked),request:req.value,note:$('note').value});
 const update=()=>{
    const n=checks.filter(x=>x.checked).length;
    $('progress').value=n;
    $('progressLabel').textContent=n+' of '+checks.length+' reviewed';
    if($('liveValue'))$('liveValue').textContent=n+' / '+checks.length;
    for(const x of checks)x.closest('label').classList.toggle('done',x.checked);
 };
 const paint=v=>{
    checks.forEach((el,i)=>el.checked=v?.done?.[i]===true);
    req.value=typeof v?.request==='string'?v.request:sample;
    $('note').value=typeof v?.note==='string'?v.note:'';
    update();
 };
 paint(previous);if(previous)message('Previous review restored.');
 tool.addEventListener('input',()=>{update();save(data())});
 $('copy').onclick=async()=>{
   try{await navigator.clipboard.writeText(req.value);message('Request copied.')}
   catch{req.select();message('Selected. Use Copy on your device.')}
 };
 $('export').onclick=e=>{
   const report=[document.querySelector('h1').innerText.replace(/\n/g,' '),$('progressLabel').textContent,'',...checks.map(x=>(x.checked?'[x] ':'[ ] ')+x.closest('label').innerText.trim()),'','Photo request',req.value,'','Review notes',$('note').value];
   download(e.currentTarget,report.join('\r\n'),'txt');
 };
 reset=()=>paint(null);
}
$('reset').onclick=()=>{$('restart').returnValue='';$('restart').showModal()};
$('restart').onclose=()=>{
 if($('restart').returnValue!=='yes')return;
 reset();try{localStorage.removeItem(scope)}catch{}
 message('Original values restored.');
};
})();
