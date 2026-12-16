import {test} from 'node:test';import assert from 'node:assert/strict';import {filterMovies} from '../site/search.js';
const movies=[{title:'Ciência',genres:['Drama'],year:2014,runtime:100,rating:8,cast:['Ana Silva'],providers:{ads:['Canal']}},{title:'Outro',genres:['Drama'],year:1990}];
test('normalizes accents and combines filters',()=>assert.equal(filterMovies(movies,{query:'ciencia ana',genre:'Drama',decade:'2010',rating:'8',runtime:'120',availability:'free'}).length,1));
test('unknown runtime excluded',()=>assert.equal(filterMovies(movies,{runtime:'90'}).length,0));
test('empty query returns all',()=>assert.equal(filterMovies(movies).length,2));
test('unknown provider is not free',()=>assert.equal(filterMovies(movies,{availability:'free'}).length,1));

test('filters original PDF provenance',()=>assert.equal(filterMovies([{title:'PDF',source_records:[1]},{title:'Other'}],{origin:'pdf'})[0].title,'PDF'));
