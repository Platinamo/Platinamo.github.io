'use strict';
// Portable local smoke test: execute only the reviewed storefront with an in-memory DOM,
// intercepted network and deterministic timer. No external requests or real chat sends.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root,'assets/storefront.js'),'utf8');
const catalog = JSON.parse(fs.readFileSync(path.join(root,'catalog.json'),'utf8'));
class El {
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.style={};this.attrs={};this.listeners={};this._text='';this.hidden=false;this.value='';}
  set textContent(v){this._text=v;if(v==='')this.children=[];}
  get textContent(){return this._text+this.children.map(c=>c.textContent).join(' ');}
  append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node);}}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,f){this.listeners[k]=f;}
  select(){}
  remove(){if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this);this.removed=true;}
  click(){return this.listeners.click?.({currentTarget:this});}
}
async function boot({dismissed=false,visibility='visible',storageBlocked=false}={}){
  const els={};
  for(const id of ['search','lang','catalogError','cards','empty','promo','promoChat','promoClose','promoCopy','promoCode','promoCopied','loadfb','fbfeed'])els[id]=new El('div');
  els.promo.hidden=true;els.promoCode.value='NEWCOMER10';
  const events={}, timers=[], reads=[], stored=new Map();
  if(dismissed)stored.set('platinamo_newcomer10_dismissed','1');
  const document={createElement:t=>new El(t),getElementById:id=>els[id],querySelectorAll:()=>[],addEventListener:(k,f)=>{(events[k]??=[]).push(f);},
    documentElement:{},body:new El('body'),visibilityState:visibility,execCommand:()=>false};
  document.activeElement=document.body;
  let clipboardOk=true, copied='';
  const context={document,URL,navigator:{clipboard:{writeText:async t=>{if(!clipboardOk)throw new Error('denied');copied=t;}}},
    localStorage:{getItem:k=>{if(storageBlocked)throw new Error('denied');return stored.get(k)??null;},setItem:(k,v)=>{if(storageBlocked)throw new Error('denied');stored.set(k,v);}},
    isSecureContext:true,fetch:async u=>{reads.push(u);return {ok:true,json:async()=>catalog};},setTimeout:(f,ms)=>{timers.push({f,ms});}};
  context.window=context;
  vm.createContext(context);
  vm.runInContext(source,context);
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(reads,['catalog.json']);
  const dispatch=(k,e={})=>(events[k]??[]).forEach(f=>f(e));
  const tick=()=>{for(const t of timers.splice(0)){assert.equal(t.ms,6000);t.f();}};
  return {els,document,timers,stored,tick,dispatch,reads,setClipboardOk:x=>{clipboardOk=x;},copied:()=>copied};
}
(async()=>{
  let x=await boot();
  assert.equal(x.els.cards.children.length,8);
  assert.equal(x.els.promo.hidden,true);
  x.tick();assert.equal(x.els.promo.hidden,false);
  x.dispatch('keydown',{key:'Escape'});assert.equal(x.els.promo.hidden,true);
  assert.equal(x.stored.get('platinamo_newcomer10_dismissed'),'1');
  x=await boot({dismissed:true});assert.equal(x.timers.length,0);assert.equal(x.els.promo.hidden,true);
  for(const event of ['pointerdown','keydown','input','focusin','scroll']){
    x=await boot();x.dispatch(event,{});x.tick();assert.equal(x.els.promo.hidden,true,event);
  }
  x=await boot();x.document.activeElement=x.els.search;x.tick();assert.equal(x.els.promo.hidden,true);
  x=await boot({visibility:'hidden'});x.tick();assert.equal(x.els.promo.hidden,true);
  x=await boot({storageBlocked:true});x.tick();assert.equal(x.els.promo.hidden,false);x.els.promoClose.click();assert.equal(x.els.promo.hidden,true);
  x=await boot();
  const names=()=>x.els.cards.children.map(c=>c.children.find(e=>e.tag==='h3').textContent);
  for(const [q,want] of [['genshin','Genshin Impact'],['গেনশিন','Genshin Impact'],['hsr','Honkai: Star Rail'],['সিলভার','Silver Palace'],['zzz','Zenless Zone Zero'],['গোল্ড পাস','Clash of Clans — Gold Pass']]){
    x.els.search.value=q;x.els.search.listeners.input({target:x.els.search});assert.deepEqual(names(),[want]);
  }
  x.els.search.value='no-such-game';x.els.search.listeners.input({target:x.els.search});assert.equal(x.els.empty.hidden,false);
  x.els.search.value='গেনশিন';x.els.search.listeners.input({target:x.els.search});x.els.lang.click();
  assert.equal(x.document.documentElement.lang,'bn');assert.deepEqual(names(),['Genshin Impact']);
  const card=x.els.cards.children[0], actions=card.children.find(e=>e.className==='actions'),status=card.children.find(e=>e.className==='copy-status');
  const url=new URL(actions.children[0].href);
  assert.equal(url.origin,'https://wa.me');assert.equal(url.pathname,'/8801331222317');assert.match(url.searchParams.get('text'),/Genshin Impact/);
  assert.equal(actions.children[1].href,'https://m.me/platinamo');
  x.setClipboardOk(false);actions.children[2].click();await new Promise(resolve=>setImmediate(resolve));assert.match(status.textContent,/কপি হয়নি/);
  x.setClipboardOk(true);actions.children[2].click();await new Promise(resolve=>setImmediate(resolve));assert.match(status.textContent,/কপি হয়েছে/);assert.match(x.copied(),/Genshin Impact/);
  await x.els.promoCopy.click();assert.equal(x.copied(),'NEWCOMER10');
  assert.equal(x.els.fbfeed.children.length,0);
  x.els.loadfb.click();assert.equal(x.els.fbfeed.children.length,1);assert.match(x.els.fbfeed.children[0].src,/^https:\/\/www\.facebook\.com\/plugins\/page\.php/);
  console.log('PASS: idle / five interaction events / focused search / background / dismiss / blocked storage; 8 cards, 6 EN/BN searches, empty results, language switch, unsent WA, Messenger copy success/failure, promo copy, FB click-only (DOM simulation).');
})().catch(e=>{console.error(e);process.exitCode=1;});
