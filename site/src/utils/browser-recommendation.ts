import type { BrowserEnvironment, BrowserRecommendation } from '../types/browser.ts'
// Optional browser-side recommendation. Never modifies provider playback.
// Disable this flag to remove the recommendation without changing the player.
export const BROWSER_HELP_ENABLED=true;
const LINKS=Object.freeze({
 firefox:'https://addons.mozilla.org/firefox/addon/ublock-origin/',
 chrome:'https://chromewebstore.google.com/detail/ublock-origin-lite/ddkjiahejlhfcafbddmgiahcphecmpfh',
 edge:'https://microsoftedge.microsoft.com/addons/detail/ublock-origin-lite/cimighlppcgcoapaliogpjjdehbnofhn',
 ios:'https://apps.apple.com/br/app/adguard-ad-blocker-para-safari/id1047223162',
 mac:'https://apps.apple.com/br/app/adguard-ad-blocker-para-safari/id1440147259',
 android:'https://play.google.com/store/apps/details?hl=pt-BR&id=com.brave.browser'
});

export function browserRecommendation({userAgent='',platform='',maxTouchPoints=0,mobile=false,brave=false}: BrowserEnvironment = {}): BrowserRecommendation | null {
 if(brave)return null;
 const ua=userAgent.toLowerCase();
 const ios=/iphone|ipad|ipod/.test(ua)||(/mac/i.test(platform)&&maxTouchPoints>1);
 const android=ua.includes('android');
 const firefox=/firefox|fxios/.test(ua);
 const safari=ua.includes('safari')&&!/chrome|chromium|crios|edg|opr|opios|fxios|firefox|vivaldi|samsungbrowser/.test(ua);
 if(ios)return safari?{label:'AdGuard para Safari',url:LINKS.ios,detail:'Disponível para o Safari. Ative a extensão nas configurações do iOS.'}:null;
 if(android)return firefox?{label:'uBlock Origin para Firefox',url:LINKS.firefox}:{label:'Brave para Android',url:LINKS.android,detail:'Abra a Cinemateca pelo navegador instalado.'};
 if(mobile||/mobile|tablet/.test(ua))return null;
 if(firefox)return {label:'uBlock Origin para Firefox',url:LINKS.firefox};
 if(ua.includes('edg/'))return {label:'uBlock Origin Lite para Edge',url:LINKS.edge};
 if(safari&&/mac/.test(ua))return {label:'AdGuard para Safari',url:LINKS.mac};
 if(/chrome|chromium|opr\/|vivaldi/.test(ua))return {label:'uBlock Origin Lite',url:LINKS.chrome};
 return null;
}

export async function isBraveBrowser(nav: { brave?: { isBrave?: () => Promise<boolean> } }){
 try{return typeof nav?.brave?.isBrave==='function'&&await nav.brave.isBrave()===true;}catch{return false;}
}
