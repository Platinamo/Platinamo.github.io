'use strict';
const WA='8801331222317';
function waUrl(msg){const u=new URL('https://wa.me/'+WA);u.searchParams.set('text',msg);return u.toString();}
function el(tag,text,cls){const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e;}
let catalog=[];let bn=false;
const STR={orderWa:{en:'Order on WhatsApp',bn:'WhatsApp-এ অর্ডার করুন'},msg:{en:'Messenger',bn:'Messenger'},
 err:{en:'Games could not be loaded. Please message us on WhatsApp or Messenger to order.',bn:'গেম লোড করা যায়নি। অর্ডারের জন্য WhatsApp বা Messenger-এ মেসেজ করুন।'},
 copied:{en:'Code copied.',bn:'কোড কপি হয়েছে।'},copyFail:{en:'Copy failed — select and copy manually: ',bn:'কপি হয়নি — নিজে সিলেক্ট করে কপি করুন: '},msgCopied:{en:'Messenger message copied — paste it in Messenger.',bn:'Messenger মেসেজ কপি হয়েছে — Messenger-এ পেস্ট করুন।'},copyMsg:{en:'Copy Messenger message',bn:'Messenger মেসেজ কপি করুন'}};
function safeImage(p){return typeof p==='string'&&/^assets\/games\/[A-Za-z0-9_-]+\.(jpg|png|webp)$/.test(p)?p:'';}
function validCatalog(data){
  if(!Array.isArray(data)||data.length<1||data.length>50)throw new Error('catalog');
  const seen=new Set();
  return data.map(c=>{
    if(!c||typeof c!=='object')throw new Error('catalog');
    for(const k of ['id','name','method','tagline','method_bn','tagline_bn','status'])
      if(typeof c[k]!=='string'||!c[k]||c[k].length>160)throw new Error('catalog');
    if(!/^[a-z0-9-]+$/.test(c.id)||seen.has(c.id))throw new Error('catalog');
    seen.add(c.id);
    if(!['available','new'].includes(c.status))throw new Error('catalog');
    const aliases=Array.isArray(c.aliases)?c.aliases.filter(a=>typeof a==='string'&&a&&a.length<=60).slice(0,12):[];
    return {id:c.id,name:c.name,method:c.method,tagline:c.tagline,method_bn:c.method_bn,tagline_bn:c.tagline_bn,aliases,
      badge:typeof c.badge==='string'&&c.badge.length<=30?c.badge:'',image:safeImage(c.image)};
  });
}
async function load(){
  const err=document.getElementById('catalogError');
  try{
    const r=await fetch('catalog.json',{credentials:'same-origin'});
    if(!r.ok)throw new Error('http '+r.status);
    catalog=validCatalog(await r.json());
    err.hidden=true;
  }catch(e){catalog=[];err.textContent=bn?STR.err.bn:STR.err.en;err.hidden=false;}
  render(document.getElementById('search').value||'');
}
async function copyText(text,statusEl,okText){
  let ok=false;
  try{if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(text);ok=true;}}catch(e){ok=false;}
  if(!ok){const t=document.createElement('textarea');t.value=text;t.setAttribute('readonly','');t.style.position='fixed';t.style.opacity='0';document.body.append(t);t.select();try{ok=document.execCommand&&document.execCommand('copy');}catch(e){ok=false;}t.remove();}
  statusEl.textContent=ok?okText:(bn?STR.copyFail.bn:STR.copyFail.en)+text;
  return ok;
}
function render(q){
  const box=document.getElementById('cards');box.textContent='';
  const needle=q.trim().toLowerCase();
  const rows=catalog.filter(c=>[c.id,c.name,c.method,c.tagline,c.method_bn,c.tagline_bn,c.badge,...c.aliases].join(' ').toLowerCase().includes(needle));
  document.getElementById('empty').hidden=rows.length>0||catalog.length===0;
  for(const c of rows){
    const card=el('article',null,'card');
    if(c.image){const img=document.createElement('img');img.src=c.image;img.alt='';img.width=440;img.height=300;img.loading='lazy';card.append(img);}
    else{const ph=el('div','✦','ph');ph.setAttribute('aria-hidden','true');card.append(ph);}
    if(c.badge)card.append(el('span',c.badge,'badge'));
    card.append(el('h3',c.name),el('p',bn?c.method_bn:c.method,'method'),el('p',bn?c.tagline_bn:c.tagline,'tagline'));
    const actions=el('div',null,'actions');
    const a=el('a',bn?STR.orderWa.bn:STR.orderWa.en,'btn btn-wa');a.target='_blank';a.rel='noopener noreferrer';
    a.href=waUrl('Hi Platinamo, I want to order '+c.name+'. Please confirm the details.');
    const m=el('a',STR.msg.en,'btn btn-msg');m.target='_blank';m.rel='noopener noreferrer';m.href='https://m.me/platinamo';
    const orderMsg='Hi Platinamo, I want to order '+c.name+'. Please confirm the details.';
    const status=el('p',null,'copy-status');status.setAttribute('aria-live','polite');
    const cp=el('button',bn?STR.copyMsg.bn:STR.copyMsg.en,'btn btn-ghost');cp.type='button';
    cp.addEventListener('click',()=>copyText(orderMsg,status,bn?STR.msgCopied.bn:STR.msgCopied.en));
    m.addEventListener('click',()=>{copyText(orderMsg,status,bn?STR.msgCopied.bn:STR.msgCopied.en);});
    actions.append(a,m,cp);card.append(actions,status);box.append(card);
  }
}
document.getElementById('search').addEventListener('input',e=>render(e.target.value));
document.getElementById('lang').addEventListener('click',e=>{
  bn=!bn;document.documentElement.lang=bn?'bn':'en';
  e.currentTarget.textContent=bn?'English':'বাংলা';
  e.currentTarget.setAttribute('aria-pressed',String(bn));
  e.currentTarget.setAttribute('aria-label',bn?'Switch language to English':'Switch language to Bangla / ভাষা বাংলায় বদলান');
  document.querySelectorAll('[data-en]').forEach(n=>{n.textContent=bn?n.dataset.bn:n.dataset.en;});
  const err=document.getElementById('catalogError');
  if(!err.hidden)err.textContent=bn?STR.err.bn:STR.err.en;
  render(document.getElementById('search').value||'');
});
const promo=document.getElementById('promo');
document.getElementById('promoChat').href=waUrl('Hi Platinamo, I am a new customer. I want to order and use NEWCOMER10 for BDT 10 discount.');
function storageGet(k){try{return window.localStorage.getItem(k);}catch(e){return null;}}
function storageSet(k,v){try{window.localStorage.setItem(k,v);}catch(e){/* private mode: dismiss for this view only */}}
// Show the offer automatically only before a visitor starts interacting.
let userEngaged=false;
const markEngaged=()=>{userEngaged=true;};
for(const event of ['pointerdown','keydown','input','focusin','scroll'])
  document.addEventListener(event,markEngaged,{capture:true,passive:true,once:true});
if(!storageGet('platinamo_newcomer10_dismissed')){
  setTimeout(()=>{
    const active=document.activeElement;
    if(!userEngaged&&document.visibilityState==='visible'&&
       (!active||active===document.body||active===document.documentElement)){
      promo.hidden=false;
    }
  },6000);
}
document.getElementById('promoClose').addEventListener('click',()=>{
  promo.hidden=true;storageSet('platinamo_newcomer10_dismissed','1');
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!promo.hidden)document.getElementById('promoClose').click();});
document.getElementById('promoCopy').addEventListener('click',async()=>{
  const input=document.getElementById('promoCode');input.select();
  await copyText(input.value,document.getElementById('promoCopied'),bn?STR.copied.bn:STR.copied.en);
});
document.getElementById('loadfb').addEventListener('click',e=>{
  const f=document.createElement('iframe');
  f.title='Platinamo Facebook feed';f.width='500';f.height='600';f.loading='lazy';f.className='fb-frame';
  f.setAttribute('sandbox','allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
  f.src='https://www.facebook.com/plugins/page.php?href='+encodeURIComponent('https://www.facebook.com/platinamo')+'&tabs=timeline&width=500&height=600';
  document.getElementById('fbfeed').append(f);e.currentTarget.remove();
});
load();
