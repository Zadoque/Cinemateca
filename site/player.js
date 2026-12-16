import {appendBrowserHelp} from './browser-help.js';
// Only reviewed sources can be embedded. A provider listing is never a player.
export function canPlay(m){
 const s=m.source;
 if(!s?.authorized||!s.rights_evidence||!s.license||!s.credit||!['AUTHORIZED_EMBED','AVAILABLE_METADATA_ONLY'].includes(s.status))return false;
 if(s.type==='commons')return commonsMedia(s.media_url);
 return s.type==='youtube'?/^[A-Za-z0-9_-]{11}$/.test(s.video_id||''):s.type==='drive'&&s.status==='AVAILABLE_METADATA_ONLY'&&/^[A-Za-z0-9_-]+$/.test(s.drive_id||'');
}
export function commonsMedia(value){
 try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&((u.hostname==='upload.wikimedia.org'&&u.pathname.startsWith('/wikipedia/commons/')&&/\.(webm|ogv|ogg|mp4)$/i.test(u.pathname))||(u.hostname==='commons.wikimedia.org'&&u.pathname.startsWith('/wiki/Special:Redirect/file/')&&/\.(webm|ogv|ogg|mp4)$/i.test(u.pathname)));}catch{return false;}
}
const normalize=s=>String(s||'').normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase().trim();
export function attachSources(movies,sources){
 const all=movies.map(m=>({...m}));
 for(const entry of sources){
  if(!canPlay(entry))continue;
  const index=all.findIndex(m=>m.id===entry.id||(m.year===entry.year&&[m.title,m.original_title].some(t=>normalize(t)===normalize(entry.original_title||entry.title))));
  if(index>=0)all[index]={...all[index],source:entry.source};
  else all.push({...entry,metadata_status:'source_documented',playback_status:'unverified'});
 }
 return all;
}
export function createPlayerFrame(type,id,title){
 const valid=type==='youtube'?/^[A-Za-z0-9_-]{11}$/.test(id):type==='drive'&&/^[A-Za-z0-9_-]+$/.test(id);
 if(!valid)throw new Error('Identificador de vídeo inválido');
 const frame=document.createElement('iframe');frame.className='player-frame';frame.title='Reprodução de '+title;frame.allow='fullscreen; encrypted-media; picture-in-picture';frame.allowFullscreen=true;frame.referrerPolicy='strict-origin-when-cross-origin';
 frame.src=type==='youtube'?'https://www.youtube-nocookie.com/embed/'+id:'https://drive.google.com/file/d/'+id+'/preview';
 return frame;
}
export function renderPlayer(box,m){
 if(!canPlay(m))return;
 const s=m.source,area=document.createElement('section');area.className='player-area';
 let frame;
 if(s.type==='commons'){
  frame=document.createElement('video');frame.className='player-frame';frame.controls=true;frame.preload='metadata';frame.playsInline=true;frame.src=s.media_url;frame.setAttribute('aria-label','Reprodução de '+m.title);
 }else frame=createPlayerFrame(s.type,s.type==='youtube'?s.video_id:s.drive_id,m.title);
 const credit=document.createElement('p');credit.textContent=s.credit+' — '+s.license+'. Reprodução fornecida pela fonte externa; os créditos originais são preservados.';
 const evidence=document.createElement('a');try{const u=new URL(s.rights_evidence);if(u.protocol==='https:'){evidence.href=u.href;evidence.target='_blank';evidence.rel='noopener noreferrer';evidence.textContent='Fonte oficial e direitos';}}catch{}
 area.append(frame,credit,evidence);
 if(s.type==='youtube'){
  if(s.region_status!=='API_AVAILABLE_BR'){const warning=document.createElement('p');warning.textContent='Disponibilidade no Brasil ainda não confirmada. O YouTube pode restringir este vídeo por região.';area.append(warning);}
  const original=document.createElement('a');original.href='https://www.youtube.com/watch?v='+s.video_id;original.target='_blank';original.rel='noopener noreferrer';original.textContent='Abrir na fonte oficial (se o player estiver indisponível)';
  const note=document.createElement('p');note.append(original);area.append(note);
 }
 box.append(area);
 if(s.type==='youtube')void appendBrowserHelp(area);
}
