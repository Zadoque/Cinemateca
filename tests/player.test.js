import {test} from 'node:test';
import assert from 'node:assert/strict';
import {attachSources,canPlay,commonsMedia} from '../site/src/utils/source-policy.ts';
import {filterMovies} from '../site/src/utils/movie-search.ts';
const a={id:'open',title:'Open',year:2008,source:{authorized:true,license:'CC BY 3.0',credit:'Creator',rights_evidence:'https://example.org/license',status:'AUTHORIZED_EMBED',type:'youtube',video_id:'YE7VzlLtp-4'}};
test('approved sources only',()=>{assert.equal(canPlay(a),true);assert.equal(canPlay({...a,source:{...a.source,authorized:false}}),false);assert.equal(canPlay({...a,source:{...a.source,video_id:'https://evil.invalid'}}),false);});
test('provider listing is not playable',()=>assert.equal(canPlay({providers:{free:['x']}}),false));
test('filter internally playable titles',()=>assert.deepEqual(filterMovies([a,{title:'Other'}],{availability:'internal'}),[a]));
test('attach existing title without duplicate',()=>assert.equal(attachSources([{id:'x',title:'Open',year:2008}],[a]).length,1));

test('Commons native video accepts only known media origins',()=>{assert.equal(commonsMedia('https://upload.wikimedia.org/wikipedia/commons/a/ab/Film.webm'),true);assert.equal(commonsMedia('https://commons.wikimedia.org/wiki/Special:Redirect/file/Film.webm'),true);assert.equal(commonsMedia('https://evil.example/Film.webm'),false);assert.equal(commonsMedia('https://commons.wikimedia.org/wiki/Film.webm'),false);});

import {eligibleRuntime} from '../site/src/utils/catalog-policy.ts';
test('minimum 40 minutes without rounding up',()=>{assert.equal(eligibleRuntime({runtime:39}),false);assert.equal(eligibleRuntime({runtime:40,duration_seconds:2399.999}),false);assert.equal(eligibleRuntime({runtime:40,duration_seconds:2400}),true);assert.equal(eligibleRuntime({}),false);});

import {eligibleYear,eligibleMovie} from '../site/src/utils/catalog-policy.ts';
test('release year 1965 inclusive',()=>{assert.equal(eligibleYear({year:1964}),false);assert.equal(eligibleYear({}),false);assert.equal(eligibleYear({year:'1965'}),false);assert.equal(eligibleMovie({year:1965,runtime:40}),true);assert.equal(eligibleMovie({year:1965,runtime:39}),false);});

import {eligiblePublicMovie} from '../site/src/utils/catalog-policy.ts';
test('public catalog requires PT/ES track evidence',()=>{const m={year:2000,runtime:90};assert.equal(eligiblePublicMovie(m),false);assert.equal(eligiblePublicMovie({...m,languages:{audio_languages:['en']}}),false);assert.equal(eligiblePublicMovie({...m,languages:{audio_languages:['es']}}),true);assert.equal(eligiblePublicMovie({...m,languages:{audio_languages:['en'],subtitle_languages:['pt']}}),true);});
