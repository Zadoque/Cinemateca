export const MIN_RUNTIME_MINUTES=40;
export function eligibleRuntime(movie){
 return Number.isFinite(movie.runtime)&&movie.runtime>=MIN_RUNTIME_MINUTES&&(movie.duration_seconds==null||(Number.isFinite(movie.duration_seconds)&&movie.duration_seconds>=MIN_RUNTIME_MINUTES*60));
}
