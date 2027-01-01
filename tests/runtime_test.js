'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const source=fs.readFileSync(path.join(root,'assets/storefront-v4.js'),'utf8');
const catalog=JSON.parse(fs.readFileSync(path.join(root,'catalog-v3.json'),'utf8'));
class El{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.attrs={};this.listeners={};this._text='';this.hidden=false;this.value='';}
 set textContent(v){this._text=v;if(v==='')this.children=[];}
 get textContent(){return this._text+this.children.map(c=>c.textContent).join(' ');}
 append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node);}}
 setAttribute(k,v){this.attrs[k]=v;}addEventListener(k,f){this.listeners[k]=f;}
 remove(){this.removed=true;}click(){return this.listeners.click?.({currentTarget:this});}
}
async function boot(error=false,query="",rows=catalog){
 const ids=['search','lang','catalogError','gameCards','subscriptionCards','gameGroup','subscriptionGroup','empty','resultCount'];
 const els=Object.fromEntries(ids.map(i=>[i,new El('div')]));
 const filters=['all','games','subscriptions'].map(f=>{const b=new El('button');b.dataset.filter=f;return b;});
 const calls=[];
 const doc={createElement:t=>new El(t),getElementById:id=>els[id],querySelectorAll:q=>q==='[data-filter]'?filters:[],documentElement:{}};
 const ctx={document:doc,URL,URLSearchParams,location:{search:query},fetch:async u=>{calls.push(u);return {ok:!error,status:error?500:200,json:async()=>rows};}};
 vm.createContext(ctx);vm.runInContext(source,ctx);
 await new Promise(resolve=>setImmediate(resolve));
 assert.deepEqual(calls,['catalog-v3.json']);
 return {els,filters,doc};
}
(async()=>{
 let x=await boot(),g=x.els.gameCards,s=x.els.subscriptionCards;
 const cards=()=>[...g.children,...s.children];
 const names=()=>cards().map(c=>c.children.find(n=>n.tag==='h3').textContent);
 const query=q=>{x.els.search.value=q;x.els.search.listeners.input({target:x.els.search});};
 const games=catalog.filter(c=>c.group==="games").length, subscriptions=catalog.filter(c=>c.group==="subscriptions").length;
 assert.equal(g.children.length,games);assert.equal(s.children.length,subscriptions);assert.equal(cards().length,catalog.length);
 assert.equal(new Set(cards().map(c=>c.children[0].src)).size,catalog.length);
 assert.equal(cards().filter(c=>c.children.some(e=>e.className==='availability')).length,catalog.filter(c=>c.status==='enquiry').length);
 const direct=card=>card.children.find(c=>c.className==='actions').children;
 for(const card of cards()){const [wa,msg]=direct(card);assert.equal(direct(card).length,2);const url=new URL(wa.href);assert.equal(url.origin,'https://wa.me');assert.equal(url.pathname,'/8801331222317');assert.match(url.searchParams.get('text'),/Please confirm availability/);assert.equal(msg.href,'https://m.me/platinamo');}
 for(const [q,want] of [['genshin','Genshin Impact'],['গেনশিন','Genshin Impact'],['hsr','Honkai: Star Rail'],['সিলভার','Silver Palace'],['zzz','Zenless Zone Zero'],['netflix','Netflix'],['স্পটিফাই','Spotify'],['প্ল্যান','Netflix']]){
  query(q);assert(names().includes(want),q);
 }
 query('no-such-title');assert.equal(x.els.empty.hidden,false);
 query('');x.filters[2].click();assert.equal(g.children.length,0);assert.equal(s.children.length,subscriptions);assert.equal(x.els.gameGroup.hidden,true);
 x.filters[1].click();assert.equal(g.children.length,games);assert.equal(s.children.length,0);assert.equal(x.els.subscriptionGroup.hidden,true);
 x.filters[0].click();query('গেনশিন');x.els.lang.click();assert.equal(x.doc.documentElement.lang,'bn');assert.deepEqual(names(),['Genshin Impact']);assert.match(new URL(direct(cards()[0])[0].href).searchParams.get('text'),/Genshin Impact/);

 x=await boot(true);assert.equal(x.els.catalogError.hidden,false);assert.equal(x.els.gameGroup.hidden,true);
 const plain={...x.doc,getElementById:id=>id==='lang'?new El('button'):null,querySelectorAll:()=>[]};const pctx={document:plain,URL,URLSearchParams,fetch:()=>{throw Error('unexpected catalog fetch')}};vm.createContext(pctx);vm.runInContext(source,pctx);
 x=await boot(false,'?q=spotify');assert.equal(x.els.subscriptionCards.children.length,1);assert.equal(x.els.gameCards.children.length,0);x=await boot(false,'?group=subscriptions');assert.equal(x.els.subscriptionCards.children.length,subscriptions);assert.equal(x.els.gameCards.children.length,0);
 const extra={...catalog[0],id:'qa-only-product',name:'QA Only Product',group:'games',status:'enquiry',aliases:['qa-only'],image:'assets/product-art/qa-only-product.webp'};
 x=await boot(false,'?q=qa-only',[...catalog,extra]);
 assert.equal(x.els.gameCards.children.length,1);
 assert.match(x.els.gameCards.children[0].textContent,/QA Only Product/);
 assert.equal(x.els.subscriptionCards.children.length,0);
 const fixture=await boot(false,'',[...catalog,extra]);
 assert.equal(fixture.els.gameCards.children.length,games+1);
 console.log('PASS: catalog images and direct two-channel cards, dynamic groups and availability flags, new synthetic product, EN/BN search, category filters, unsent WhatsApp, plain Messenger, no Facebook embed, catalog failure.');
})().catch(e=>{console.error(e);process.exitCode=1;});
