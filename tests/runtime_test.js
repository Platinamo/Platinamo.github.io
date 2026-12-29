// Minimal DOM stub to execute storefront.js logic: search (EN/BN/alias), copy success/failure honesty.
const fs=require('fs'); const root=process.env.HOME+'/workspace/platinamo-storefront/fix/';
class El{constructor(t){this.tag=t;this.children=[];this.dataset={};this.style={};this.attrs={};this._text='';this.hidden=false;this.value='';this.listeners={};}
 set textContent(v){this._text=v; if(v==='')this.children=[];} get textContent(){return this._text+this.children.map(c=>c.textContent).join(' ');}
 set className(v){this.cls=v;} append(...c){this.children.push(...c);} setAttribute(k,v){this.attrs[k]=v;}
 addEventListener(k,f){this.listeners[k]=f;} select(){} remove(){this.removed=true;} click(){this.listeners.click&&this.listeners.click({currentTarget:this});}}
const byId={}; ['search','lang','catalogError','cards','empty','promo','promoChat','promoClose','promoCopy','promoCode','promoCopied','loadfb','fbfeed'].forEach(id=>byId[id]=new El('div'));
byId.promoCode.value='NEWCOMER10'; byId.promo.hidden=true;
global.document={createElement:t=>new El(t),getElementById:id=>byId[id],querySelectorAll:()=>[],addEventListener:()=>{},documentElement:{},body:new El('body'),execCommand:()=>false};
let clipboardOk=true;
global.window=globalThis; global.isSecureContext=true; global.localStorage={getItem:()=>'1',setItem:()=>{}};
Object.defineProperty(globalThis,'navigator',{value:{clipboard:{writeText:async()=>{if(!clipboardOk)throw new Error('denied');}}},configurable:true});
global.fetch=async()=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(root+'catalog.json','utf8'))});
eval(fs.readFileSync(root+'assets/storefront.js','utf8')+';global.render=render;global.copyText=copyText;');
(async()=>{ await new Promise(r=>setTimeout(r,50));
 const cards=()=>byId.cards.children.length;
 console.log('all cards',cards());
 for(const q of ['genshin','গেনশিন','টপ-আপ','hsr','সিলভার','লগইন','gold pass','গোল্ড পাস','zzz','nonexistentxyz']){
   byId.search.value=q; render(q); console.log('search',JSON.stringify(q),cards(), byId.cards.children.map(c=>c.children.find(x=>x.tag==='h3')?.textContent).join('|'));
 }
 // copy success + failure via promo
 clipboardOk=true; await byId.promoCopy.listeners.click(); console.log('promo copy ok:',byId.promoCopied.textContent);
 clipboardOk=false; await byId.promoCopy.listeners.click(); console.log('promo copy fail honest:',byId.promoCopied.textContent);
 // card messenger copy button
 render('silver'); const card=byId.cards.children[0];
 const actions=card.children.find(c=>c.cls==='actions'); const status=card.children.find(c=>c.cls==='copy-status');
 const cp=actions.children[2]; clipboardOk=false; cp.click(); await new Promise(r=>setTimeout(r,20));
 console.log('messenger copy fail honest:',status.textContent);
 clipboardOk=true; cp.click(); await new Promise(r=>setTimeout(r,20));
 console.log('messenger copy ok:',status.textContent);
})();
