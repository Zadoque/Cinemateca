import {test} from 'node:test';
import assert from 'node:assert/strict';
import {browserRecommendation,isBraveBrowser,appendBrowserHelp} from '../site/browser-help.js';
const chrome='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36';
const safari='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15';
test('desktop recommendations use official stores',()=>{
 assert.match(browserRecommendation({userAgent:chrome}).url,/^https:\/\/chromewebstore\.google\.com\//);
 assert.match(browserRecommendation({userAgent:chrome+' Edg/140.0'}).url,/^https:\/\/microsoftedge\.microsoft\.com\//);
 assert.match(browserRecommendation({userAgent:'Mozilla Firefox/140'}).url,/^https:\/\/addons\.mozilla\.org\//);
 assert.match(browserRecommendation({userAgent:safari}).url,/1440147259/);
 assert.match(browserRecommendation({userAgent:chrome+' OPR/100'}).url,/chromewebstore/);
});
test('Android never receives desktop Chrome extensions',()=>{
 assert.match(browserRecommendation({userAgent:'Mozilla Android Chrome/140 Mobile Safari/537'}).url,/play\.google\.com/);
 assert.match(browserRecommendation({userAgent:'Mozilla Android Firefox/140'}).url,/addons\.mozilla\.org/);
});
test('iOS Safari and iPad desktop UA receive iOS store; other iOS browsers do not',()=>{
 assert.match(browserRecommendation({userAgent:'Mozilla iPhone Version/18.0 Mobile Safari/605'}).url,/1047223162/);
 assert.match(browserRecommendation({userAgent:safari,platform:'MacIntel',maxTouchPoints:5}).url,/1047223162/);
 assert.equal(browserRecommendation({userAgent:'Mozilla iPhone CriOS/140 Mobile Safari/605'}),null);
 assert.equal(browserRecommendation({userAgent:'Mozilla iPhone FxiOS/140 Mobile Safari/605'}),null);
});
test('Brave and unknown browsers are not prompted',async()=>{
 assert.equal(browserRecommendation({userAgent:chrome,brave:true}),null);
 assert.equal(browserRecommendation({userAgent:'unknown'}),null);
 assert.equal(browserRecommendation({userAgent:chrome,mobile:true}),null);
 assert.equal(await isBraveBrowser({brave:{isBrave:async()=>true}}),true);
 assert.equal(await isBraveBrowser({brave:{isBrave:async()=>{throw Error('blocked')}}}),false);
});
test('detached player is not modified after asynchronous detection',async()=>{
 const area={isConnected:false,insertBefore(){throw Error('unexpected mutation')}};
 await appendBrowserHelp(area,{userAgent:chrome});
});
