import {attachSources, canPlay, renderPlayer} from './player.js';
import {filterMovies} from './search.js';
import {eligiblePublicMovie} from './catalog-policy.js';
const $=id=>document.getElementById(id);
let movies=[], visible=48, onlyFavorites=false, results=[];
let favorites=new Set();
try {favorites=new Set(JSON.parse(localStorage.getItem('cinemateca-favorites')||'[]'));}catch{}
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
function toggle(id){favorites.has(id)?favorites.delete(id):favorites.add(id);try{localStorage.setItem('cinemateca-favorites',JSON.stringify([...favorites]));}catch{}render();}
function free(m){return !!(m.providers?.free?.length||m.providers?.ads?.length);}
const langName=code=>{try{return new Intl.DisplayNames(['pt-BR'],{type:'language'}).of(code)||code;}catch{return code;}};
function languageSummary(m){
 const l=m.languages||{},a=l.audio_languages||[],s=l.subtitle_languages||[];
 return [a.length?'Áudio: '+a.map(langName).join(', '):'',s.length?'Legendas declaradas: '+s.map(langName).join(', '):''].filter(Boolean).join(' · ')||'Idioma do vídeo não identificado';
}
function details(m){
 const box=$('detail-content');box.replaceChildren(el('h2',m.title),el('p',[m.year,m.runtime?m.runtime+' min':null,m.rating!=null?'TMDB '+m.rating.toFixed(1):null].filter(Boolean).join(' · ')));
 if(m.overview)box.append(el('h3','Sinopse'),el('p',m.overview));
 if(canPlay(m)){box.append(el("h3","Assistir na Cinemateca"));renderPlayer(box,m);}
 for(const [label,value] of [['Direção',m.directors?.join(', ')],['Roteiro',m.writers?.join(', ')],['Elenco',m.cast?.join(', ')],['Gêneros',m.genres?.join(', ')],['Temas',m.keywords?.join(', ')],['País',m.countries?.join(', ')]]){if(value){box.append(el('h3',label),el('p',value));}}
 box.append(el('h3','Idioma da reprodução'),el('p',languageSummary(m)),el('p','Informação do vídeo ou declaração do distribuidor; não equivale a teste das faixas.','meta'));

 const providers=m.providers||{};
 for(const [key,label] of Object.entries({free:'Gratuito',ads:'Com anúncios',flatrate:'Assinatura',rent:'Aluguel',buy:'Compra'})){if(providers[key]?.length)box.append(el('p',label+': '+providers[key].join(', ')));}
 if(m.where_to_watch){try{const u=new URL(m.where_to_watch);if(u.protocol==='https:'&&(u.hostname==='www.themoviedb.org'||u.hostname==='themoviedb.org')){const a=el('a','Consultar onde assistir');a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';box.append(a);}}catch{}}
 if(!canPlay(m)&&!Object.values(providers).some(v=>v?.length))box.append(el('p','Nenhuma opção de reprodução confirmada.'));
 box.append(el('p','O vídeo é transmitido pela fonte externa. A disponibilidade depende dela.','meta'));
 if(m.metadata_status!=='matched')box.append(el('p','Identificação ou metadados pendentes de revisão.','meta'));
 $('detail').showModal();
}
function render(){
 const filters=Object.fromEntries(['query','genre','decade','rating','runtime','availability','language','origin','sort'].map(k=>[k,$(k).value]));
 results=filterMovies(onlyFavorites?movies.filter(m=>favorites.has(m.id)):movies,filters);
 $('count').textContent=results.length.toLocaleString('pt-BR')+' títulos encontrados · '+movies.length.toLocaleString('pt-BR')+' no catálogo';
 const root=$('movies');root.replaceChildren();
 for(const m of results.slice(0,visible)){
  const card=el('article',null,'movie'),poster=el('button',null,'poster');poster.type='button';poster.setAttribute('aria-label','Detalhes de '+m.title);poster.onclick=()=>details(m);
  if(m.poster&&/^https:\/\/(image\.tmdb\.org|upload\.wikimedia\.org|thumb\.wikimedia\.org|i\.ytimg\.com|img\.youtube\.com)\//.test(m.poster)){const img=el('img');img.src=m.poster;img.alt='';img.loading='lazy';img.onerror=()=>{if(m.poster_fallback&&/^https:\/\/(i\.ytimg\.com|img\.youtube\.com|upload\.wikimedia\.org|thumb\.wikimedia\.org)\//.test(m.poster_fallback)&&img.src!==m.poster_fallback){img.src=m.poster_fallback;}else poster.replaceChildren(el('span',m.title+' · '+(m.year||''),'poster-fallback'));};poster.append(img);}else poster.append(el('span',m.title+' · '+(m.year||''),'poster-fallback'));
  const h=el('h2',m.title),meta=el('p',[m.year,m.runtime?m.runtime+' min':null,m.rating!=null?'★ '+m.rating.toFixed(1):null].filter(Boolean).join(' · ')||'Metadados pendentes','meta');
  const fav=el('button',favorites.has(m.id)?'Na minha lista':'Adicionar à lista','favorite');fav.setAttribute('aria-pressed',String(favorites.has(m.id)));fav.onclick=()=>toggle(m.id);
  card.append(poster,h,meta,el('p',languageSummary(m),'meta'));if(canPlay(m)){const watch=el('button','Assistir aqui','watch-button');watch.onclick=()=>details(m);card.append(watch);if(m.source?.type==='youtube'&&m.source.region_status!=='API_AVAILABLE_BR')card.append(el('p','Disponibilidade no Brasil não confirmada','meta'));}else if(free(m))card.append(el('p','Gratuito / anúncios externos','meta free'));card.append(fav);root.append(card);
 }
 $('more').hidden=visible>=results.length;
}
$('filters').addEventListener('input',()=>{visible=48;render();});
$('filters').addEventListener('submit',e=>e.preventDefault());
$('filters').addEventListener('reset',()=>setTimeout(()=>{visible=48;render();},0));
$('more').onclick=()=>{visible+=48;render();};
$('favorites').onclick=()=>{onlyFavorites=!onlyFavorites;$('favorites').setAttribute('aria-pressed',String(onlyFavorites));visible=48;render();};
$('watch-here').onclick=()=>{onlyFavorites=false;$('favorites').setAttribute('aria-pressed','false');$('filters').reset();setTimeout(()=>{$('availability').value='internal';visible=48;render();$('filters').scrollIntoView({block:'start'});},0);};
$('detail').addEventListener('close',()=>{$('detail-content').replaceChildren();});
$('random').onclick=()=>{if(results.length)details(results[Math.floor(Math.random()*results.length)]);};
$('close').onclick=()=>$('detail').close();
try{
 const r=await fetch('data/catalog.json');if(!r.ok)throw Error('catalog');
 movies=(await r.json()).filter(m=>canPlay(m)&&eligiblePublicMovie(m));
 try{const s=await fetch('data/playable.json');if(s.ok)movies=attachSources(movies,await s.json()).filter(m=>canPlay(m)&&eligiblePublicMovie(m));}catch{}
 $('playable-note').textContent=movies.filter(m=>canPlay(m)&&eligiblePublicMovie(m)).length+' filmes lançados a partir de 1965, de pelo menos 40 minutos, em português ou espanhol, com reprodução integrada e fonte identificada. A disponibilidade pode variar conforme o provedor.';
 for(const origin of [...new Set(movies.map(m=>m.source?.collection).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pt-BR')))$('origin').append(new Option(origin,origin));
 for(const genre of [...new Set(movies.flatMap(m=>m.genres||[]))].sort((a,b)=>a.localeCompare(b,'pt-BR')))$('genre').append(new Option(genre,genre));
 for(const decade of [...new Set(movies.filter(m=>m.year).map(m=>Math.floor(m.year/10)*10))].sort((a,b)=>b-a))$('decade').append(new Option(decade+'–'+(decade+9),decade));
 render();
}catch{$('count').textContent='Não foi possível carregar o catálogo. Recarregue a página.';}
