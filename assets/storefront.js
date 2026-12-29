'use strict';
const WA='8801331222317';
const WA_SVG='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5.1-1.3A10 10 0 1 0 12 2Zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.4-.7-2.9-1.2-4.7-4.1-4.9-4.3-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.5c-.1.1-.3.3-.1.6.2.3.8 1.4 1.8 2.2 1.2 1.1 2.3 1.5 2.6 1.6.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2.1 1c.3.2.5.3.6.4 0 .1 0 .7-.2 1.2Z"/></svg>';
function waUrl(msg){const u=new URL('https://wa.me/'+WA);u.searchParams.set('text',msg);return u.toString();}
function el(tag,text,cls){const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e;}
let catalog=[];
async function load(){
  try{catalog=await (await fetch('catalog.json')).json();}catch(e){catalog=[];}
  render('');
}
function render(q){
  const box=document.getElementById('cards');box.textContent='';
  const rows=catalog.filter(c=>(c.name+' '+c.method+' '+(c.tagline||'')).toLowerCase().includes(q.toLowerCase()));
  document.getElementById('empty').hidden=rows.length>0;
  for(const c of rows){
    const card=el('article',null,'card');
    if(c.image){const img=document.createElement('img');img.src=c.image;img.alt=c.name;img.width=440;img.height=300;img.loading='lazy';card.append(img);}
    else{const ph=el('div','✦','ph');ph.setAttribute('aria-hidden','true');card.append(ph);}
    if(c.badge)card.append(el('span',c.badge,'badge'));
    card.append(el('h3',c.name),el('p',c.method,'method'),el('p',c.tagline||'','tagline'));
    const actions=el('div',null,'actions');
    const a=el('a',null,'btn btn-wa');a.target='_blank';a.rel='noopener noreferrer';
    a.href=waUrl('Hi Platinamo, I want to order '+c.name+'. Please confirm the details.');
    const icon=document.createElement('span');icon.setAttribute('aria-hidden','true');
    const svgDoc=new DOMParser().parseFromString(WA_SVG,'image/svg+xml');
    icon.append(document.importNode(svgDoc.documentElement,true));
    icon.firstChild.setAttribute('width','18');icon.firstChild.setAttribute('height','18');
    icon.firstChild.style.fill='currentColor';icon.style.display='inline-flex';
    a.append(icon,document.createTextNode('Order on WhatsApp'));
    const m=el('a','Messenger','btn btn-msg');m.target='_blank';m.rel='noopener noreferrer';m.href='https://m.me/platinamo';
    actions.append(a,m);card.append(actions);box.append(card);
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
if(!localStorage.getItem('platinamo_newcomer10_dismissed')){
  setTimeout(()=>{promo.hidden=false;},1600);
}
document.getElementById('promoClose').addEventListener('click',()=>{
  promo.hidden=true;localStorage.setItem('platinamo_newcomer10_dismissed','1');
  document.getElementById('search').focus();
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!promo.hidden)document.getElementById('promoClose').click();});
document.getElementById('loadfb').addEventListener('click',e=>{
  const f=document.createElement('iframe');
  f.title='Platinamo Facebook feed';f.width='500';f.height='600';f.loading='lazy';
  f.style.maxWidth='100%';f.style.border='none';
  f.src='https://www.facebook.com/plugins/page.php?href='+encodeURIComponent('https://www.facebook.com/platinamo')+'&tabs=timeline&width=500&height=600';
  document.getElementById('fbfeed').append(f);e.target.remove();
});
// Messenger Customer Chat plugin (activates on whitelisted platinamo.com).
// Fallback Messenger icon stays if the SDK/plugin is blocked.
window.fbAsyncInit=function(){
  FB.init({xfbml:true,version:'v21.0'});
  FB.Event.subscribe('customerchat.load',function(){
    const fb=document.getElementById('floatMsg');
    if(fb)fb.style.display='none';
  });
};
(function(d,s,id){
  if(d.getElementById(id))return;
  const js=d.createElement(s);js.id=id;js.async=true;js.defer=true;
  js.src='https://connect.facebook.net/en_US/sdk/xfbml.customerchat.js';
  d.getElementsByTagName('head')[0].appendChild(js);
})(document,'script','facebook-jssdk');
load();
