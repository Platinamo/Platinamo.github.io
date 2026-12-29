'use strict';
const WA='8801331222317';
function waUrl(msg){const u=new URL('https://wa.me/'+WA);u.searchParams.set('text',msg);return u.toString();}
function el(tag,text){const e=document.createElement(tag);if(text)e.textContent=text;return e;}
let catalog=[];
async function load(){
  try{catalog=await (await fetch('catalog.json')).json();}catch(e){catalog=[];}
  render('');
}
function render(q){
  const box=document.getElementById('cards');box.textContent='';
  const rows=catalog.filter(c=>(c.name+' '+c.method).toLowerCase().includes(q.toLowerCase()));
  document.getElementById('empty').hidden=rows.length>0;
  for(const c of rows){
    const card=el('article');card.className='card';
    if(c.image){const img=document.createElement('img');img.src=c.image;img.alt=c.name;img.width=440;img.height=280;img.loading='lazy';card.append(img);}
    else{const ph=el('div','✨');ph.className='ph';ph.setAttribute('aria-hidden','true');card.append(ph);}
    card.append(el('h3',c.name),el('p',c.method+' · Enquiry only'));
    const a=el('a','Order on WhatsApp');a.className='btn wa';a.target='_blank';a.rel='noopener noreferrer';
    a.href=waUrl('Hi Platinamo, I want to enquire about '+c.name+' ('+c.method+'). Please confirm availability and amount.');
    const m=el('a','Messenger');m.className='btn';m.target='_blank';m.rel='noopener noreferrer';m.href='https://m.me/platinamo';
    card.append(a,m);box.append(card);
  }
}
document.getElementById('search').addEventListener('input',e=>render(e.target.value));
let bn=false;
document.getElementById('lang').addEventListener('click',e=>{
  bn=!bn;document.documentElement.lang=bn?'bn':'en';e.target.textContent=bn?'English':'বাংলা';
  document.querySelectorAll('[data-en]').forEach(n=>{n.textContent=bn?n.dataset.bn:n.dataset.en;});
});
const promo=document.getElementById('promo');
document.getElementById('promoChat').href=waUrl('Hi Platinamo, I am a new customer. I want to use NEWCOMER10 for BDT 10 discount.');
if(!localStorage.getItem('platinamo_newcomer10_dismissed')){promo.hidden=false;}
document.getElementById('promoClose').addEventListener('click',()=>{
  promo.hidden=true;localStorage.setItem('platinamo_newcomer10_dismissed','1');
  document.getElementById('search').focus();
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!promo.hidden)document.getElementById('promoClose').click();});
document.getElementById('loadfb').addEventListener('click',e=>{
  const f=document.createElement('iframe');
  f.title='Platinamo Facebook feed';f.width='500';f.height='600';f.loading='lazy';
  f.src='https://www.facebook.com/plugins/page.php?href='+encodeURIComponent('https://www.facebook.com/platinamo')+'&tabs=timeline&width=500&height=600';
  document.getElementById('fbfeed').append(f);e.target.remove();
});
load();
