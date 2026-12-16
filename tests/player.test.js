import {test} from 'node:test';
import assert from 'node:assert/strict';
import {attachSources,canPlay} from '../site/player.js';
import {filterMovies} from '../site/search.js';
const a={id:'open',title:'Open',year:2008,source:{authorized:true,license:'CC BY 3.0',credit:'Creator',rights_evidence:'https://example.org/license',status:'AUTHORIZED_EMBED',type:'youtube',video_id:'YE7VzlLtp-4'}};
test('approved sources only',()=>{assert.equal(canPlay(a),true);assert.equal(canPlay({...a,source:{...a.source,authorized:false}}),false);assert.equal(canPlay({...a,source:{...a.source,video_id:'https://evil.invalid'}}),false);});
test('provider listing is not playable',()=>assert.equal(canPlay({providers:{free:['x']}}),false));
test('filter internally playable titles',()=>assert.deepEqual(filterMovies([a,{title:'Other'}],{availability:'internal'}),[a]));
test('attach existing title without duplicate',()=>assert.equal(attachSources([{id:'x',title:'Open',year:2008}],[a]).length,1));
