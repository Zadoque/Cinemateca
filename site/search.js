import {canPlay} from './player.js';
export const norm=s=>String(s??'').normalize('NFD').replace(/\p{Diacritic}/gu,'').toLocaleLowerCase('pt-BR');
export function filterMovies(movies,f={}){
 const tokens=norm(f.query).trim().split(/\s+/).filter(Boolean);
 return movies.filter(m=>{
 const searchable=norm([m.title,m.original_title,m.overview,m.year,...(m.cast||[]),...(m.directors||[]),...(m.writers||[]),...(m.genres||[]),...(m.keywords||[])].join(' '));
 const providers=m.providers||{};
 const audio=m.languages?.audio_languages||[], subs=m.languages?.subtitle_languages||[];
 const languageMatch=!f.language||(f.language==='pt-es'?[...audio,...subs].some(l=>l==='pt'||l==='es'):f.language==='unknown'?audio.length===0&&subs.length===0:f.language.startsWith('audio-')?audio.includes(f.language.slice(6)):f.language.startsWith('sub-')?subs.includes(f.language.slice(4)):[...audio,...subs].includes(f.language));
 return languageMatch&&(!f.origin||(f.origin==="pdf"?!!m.source_records?.length:f.origin==="other"?!m.source_records?.length:m.source?.collection===f.origin))&&tokens.every(t=>searchable.includes(t))&&(!f.genre||m.genres?.includes(f.genre))&&(!f.decade||(m.year&&Math.floor(m.year/10)*10===Number(f.decade)))&&(!f.rating||(m.rating!=null&&m.rating>=Number(f.rating)))&&(!f.runtime||(m.runtime&&m.runtime<=Number(f.runtime)))&&(!f.availability||(f.availability==='internal'?canPlay(m):f.availability==='free'?(providers.free?.length||providers.ads?.length):Object.values(providers).some(x=>x?.length)));
 }).sort((a,b)=>(f.sort==='rating'?(b.rating??-1)-(a.rating??-1):f.sort==='year'?(b.year??0)-(a.year??0):0)||a.title.localeCompare(b.title,'pt-BR'));
}
