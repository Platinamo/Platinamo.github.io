'use strict';
const WA='8801331222317';
const MESSENGER='https://m.me/platinamo';
function waUrl(msg){const u=new URL('https://wa.me/'+WA);u.searchParams.set('text',msg);return u.toString();}
function el(tag,text,cls){const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e;}
let catalog=[],bn=false,filter='all';
const STR={err:{en:'Catalog could not be loaded. Please contact us on WhatsApp or Messenger.',bn:'ক্যাটালগ লোড করা যায়নি। WhatsApp বা Messenger-এ যোগাযোগ করুন।'},enquiry:{en:'Confirm availability',bn:'প্রাপ্যতা নিশ্চিত করুন'},new:{en:'New arrival',bn:'নতুন'},results:{en:' categories found',bn:'টি ক্যাটাগরি পাওয়া গেছে'}};
function tr(value){return bn?value.bn:value.en;}
function safeImage(p){return typeof p==='string'&&(/^assets\/catalog\/[a-z0-9-]+\.svg$/.test(p)||p==='assets/games/Platinamo_Genshin_Adventure.jpg')?p:'';}
function validCatalog(data){
  if(!Array.isArray(data)||data.length<1||data.length>50)throw new Error('catalog');
  const seen=new Set();
  return data.map(c=>{
    if(!c||typeof c!=='object')throw new Error('catalog');
    for(const k of ['id','name','method','tagline','method_bn','tagline_bn','status','group'])
      if(typeof c[k]!=='string'||!c[k]||c[k].length>160)throw new Error('catalog');
    if(!/^[a-z0-9-]+$/.test(c.id)||seen.has(c.id))throw new Error('catalog');
    seen.add(c.id);
    if(!['available','new','enquiry'].includes(c.status)||!['games','subscriptions'].includes(c.group))throw new Error('catalog');
    const image=safeImage(c.image);
    if(!image)throw new Error('catalog image');
    const aliases=Array.isArray(c.aliases)?c.aliases.filter(a=>typeof a==='string'&&a&&a.length<=60).slice(0,12):[];
    return {id:c.id,name:c.name,group:c.group,status:c.status,method:c.method,tagline:c.tagline,method_bn:c.method_bn,tagline_bn:c.tagline_bn,aliases,image};
  });
}
function action(text,cls,url,label){
  const a=el('a',text,'btn '+cls);a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.setAttribute('aria-label',label);return a;
}
function makeCard(c){
  const card=el('article',null,'card');
  const img=document.createElement('img');img.src=c.image;img.alt='';img.width=560;img.height=340;img.loading='lazy';img.decoding='async';
  card.append(img);
  if(c.status==='new')card.append(el('span',tr(STR.new),'badge'));
  card.append(el('h3',c.name),el('p',bn?c.method_bn:c.method,'method'));
  if(c.status==='enquiry')card.append(el('p',tr(STR.enquiry),'availability'));
  const actions=el('div',null,'actions');
  actions.append(action('WhatsApp','btn-wa',waUrl('Hi Platinamo, I am interested in '+c.name+'. Please confirm availability and details.'),'WhatsApp — '+c.name),
                 action('Messenger','btn-msg',MESSENGER,'Messenger — '+c.name));
  card.append(actions);return card;
}
function render(q){
  const games=document.getElementById('gameCards'),subs=document.getElementById('subscriptionCards');
  games.textContent='';subs.textContent='';
  const needle=q.trim().toLowerCase();
  const rows=catalog.filter(c=>(filter==='all'||c.group===filter)&&[c.id,c.name,c.method,c.tagline,c.method_bn,c.tagline_bn,...c.aliases].join(' ').toLowerCase().includes(needle));
  let gameCount=0,subCount=0;
  for(const c of rows){
    if(c.group==='games'){games.append(makeCard(c));gameCount++;}
    else{subs.append(makeCard(c));subCount++;}
  }
  document.getElementById('gameGroup').hidden=gameCount===0;
  document.getElementById('subscriptionGroup').hidden=subCount===0;
  document.getElementById('empty').hidden=rows.length>0||catalog.length===0;
  document.getElementById('resultCount').textContent=String(rows.length)+tr(STR.results);
}
async function load(){
  const err=document.getElementById('catalogError');
  try{
    const r=await fetch('catalog-v2.json',{credentials:'same-origin'});
    if(!r.ok)throw new Error('http '+r.status);
    catalog=validCatalog(await r.json());
    err.hidden=true;
  }catch(e){catalog=[];err.textContent=tr(STR.err);err.hidden=false;}
  render(document.getElementById('search').value||'');
}
document.getElementById('search').addEventListener('input',e=>render(e.target.value));
const filters=[...document.querySelectorAll('[data-filter]')];
for(const button of filters)button.addEventListener('click',()=>{
  filter=button.dataset.filter;
  for(const b of filters)b.setAttribute('aria-pressed',String(b===button));
  render(document.getElementById('search').value||'');
});
document.getElementById('lang').addEventListener('click',e=>{
  bn=!bn;document.documentElement.lang=bn?'bn':'en';
  e.currentTarget.textContent=bn?'English':'বাংলা';
  e.currentTarget.setAttribute('aria-pressed',String(bn));
  e.currentTarget.setAttribute('aria-label',bn?'Switch language to English':'Switch language to Bangla / ভাষা বাংলায় বদলান');
  document.querySelectorAll('[data-en]').forEach(n=>{n.textContent=bn?n.dataset.bn:n.dataset.en;});
  document.getElementById('search').placeholder=bn?'গেম বা সাবস্ক্রিপশন খুঁজুন…':'Search games or subscriptions…';
  const err=document.getElementById('catalogError');
  if(!err.hidden)err.textContent=tr(STR.err);
  render(document.getElementById('search').value||'');
});
document.getElementById('loadfb').addEventListener('click',e=>{
  const f=document.createElement('iframe');
  f.title='Platinamo Facebook feed';f.width='500';f.height='600';f.loading='lazy';f.className='fb-frame';
  f.setAttribute('sandbox','allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
  f.src='https://www.facebook.com/plugins/page.php?href='+encodeURIComponent('https://www.facebook.com/platinamo')+'&tabs=timeline&width=500&height=600';
  document.getElementById('fbfeed').append(f);e.currentTarget.remove();
});
load();
