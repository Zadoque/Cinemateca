export const MIN_RUNTIME_MINUTES=40;
export function eligibleRuntime(movie){
 return Number.isFinite(movie.runtime)&&movie.runtime>=MIN_RUNTIME_MINUTES&&(movie.duration_seconds==null||(Number.isFinite(movie.duration_seconds)&&movie.duration_seconds>=MIN_RUNTIME_MINUTES*60));
}

export const MIN_RELEASE_YEAR=1965;
export function eligibleYear(movie){
 return Number.isInteger(movie.year)&&movie.year>=MIN_RELEASE_YEAR;
}
export function eligibleMovie(movie){
 return eligibleYear(movie)&&eligibleRuntime(movie);
}

export function eligibleLanguage(movie){
 const l=movie.languages||{};
 return [...(l.audio_languages||[]),...(l.subtitle_languages||[])].some(x=>x==='pt'||x==='es');
}
export function eligiblePublicMovie(movie){return eligibleMovie(movie)&&eligibleLanguage(movie);}
