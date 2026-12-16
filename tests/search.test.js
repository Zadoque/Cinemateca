import {test} from 'node:test';import assert from 'node:assert/strict';import {filterMovies} from '../site/src/utils/movie-search.ts';
const movies=[{title:'Ciência',genres:['Drama'],year:2014,runtime:100,rating:8,cast:['Ana Silva'],providers:{ads:['Canal']}},{title:'Outro',genres:['Drama'],year:1990}];
test('normalizes accents and combines filters',()=>assert.equal(filterMovies(movies,{query:'ciencia ana',genre:'Drama',decade:'2010',rating:'8',runtime:'120',availability:'free'}).length,1));
test('unknown runtime excluded',()=>assert.equal(filterMovies(movies,{runtime:'90'}).length,0));
test('empty query returns all',()=>assert.equal(filterMovies(movies).length,2));
test('unknown provider is not free',()=>assert.equal(filterMovies(movies,{availability:'free'}).length,1));

test('filters original PDF provenance',()=>assert.equal(filterMovies([{title:'PDF',source_records:[1]},{title:'Other'}],{origin:'pdf'})[0].title,'PDF'));

const languages=[{title:'Audio PT',languages:{audio_languages:['pt'],subtitle_languages:[]}},{title:'Audio ES',languages:{audio_languages:['es'],subtitle_languages:['pt']}},{title:'Unknown',original_language:'pt'},{title:'French',languages:{audio_languages:['fr'],subtitle_languages:[]}}];
test('filters actual video language and declared subtitles',()=>{assert.equal(filterMovies(languages,{language:'pt-es'}).length,2);assert.equal(filterMovies(languages,{language:'audio-pt'}).length,1);assert.equal(filterMovies(languages,{language:'sub-pt'})[0].title,'Audio ES');assert.equal(filterMovies(languages,{language:'unknown'})[0].title,'Unknown');assert.equal(filterMovies(languages,{language:'es'}).length,1);});
