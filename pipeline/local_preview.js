import {createPlayerFrame} from './player.js';
import {norm} from './search.js';
const $=id=>document.getElementById(id);
const text=(tag,value)=>{const node=document.createElement(tag);node.textContent=value;return node};
let data;
function show(row,link){
 const box=$('frame');box.replaceChildren(text('h2',row.title||'Sem título'),text('p','Registro '+row.number+' · '+link.status));
 if(link.shared_with.length)box.append(text('p','Identificador também presente nos registros '+link.shared_with.join(', ')+'. Confirme o filme visualmente.'));
 box.append(createPlayerFrame('drive',link.drive_id,row.title||'Vídeo'));
 box.append(text('p','Teste manual: confirme imagem, áudio, título e duração. Nenhuma confirmação automática é registrada.'));
 $('dialog').showModal();
}
function render(){
 const q=norm($('query').value),rows=data.records.filter(r=>norm([r.number,r.title,r.movie?.title].join(' ')).includes(q));
 $('summary').textContent=rows.length+' registros encontrados de '+data.stats.records;
 const root=$('rows');root.replaceChildren();
 for(const r of rows){
  const section=text('section','');section.style.marginBlock='1rem';section.append(text('h3',r.number+'. '+(r.title||'Sem título')));
  for(const l of r.links){
   section.append(text('p',l.status+(l.shared_with.length?' · ID compartilhado':'')+(l.name?' · '+l.name:'')));
   if(l.drive_id&&l.kind!=='folder'){const b=text('button','Testar player local');b.onclick=()=>show(r,l);section.append(b);}
  }
  root.append(section);
 }
}
$('close').onclick=()=>$('dialog').close();
$('dialog').addEventListener('close',()=>$('frame').replaceChildren());
$('query').oninput=()=>{if(data)render()};
try{const r=await fetch('data/catalogo_local.json');if(!r.ok)throw Error();data=await r.json();render()}catch{$('summary').textContent='Execute o importador local antes de abrir esta página.'}
