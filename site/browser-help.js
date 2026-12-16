// Optional browser-side recommendation. Never modifies provider playback.
// Disable this flag to remove the recommendation without changing the player.
export const BROWSER_HELP_ENABLED=true;
const DISMISS_KEY='cinemateca-browser-help-dismissed';
const LINKS=Object.freeze({
 firefox:'https://addons.mozilla.org/firefox/addon/ublock-origin/',
 chrome:'https://chromewebstore.google.com/detail/ublock-origin-lite/ddkjiahejlhfcafbddmgiahcphecmpfh',
 edge:'https://microsoftedge.microsoft.com/addons/detail/ublock-origin-lite/cimighlppcgcoapaliogpjjdehbnofhn',
 ios:'https://apps.apple.com/br/app/adguard-ad-blocker-para-safari/id1047223162',
 mac:'https://apps.apple.com/br/app/adguard-ad-blocker-para-safari/id1440147259',
 android:'https://play.google.com/store/apps/details?hl=pt-BR&id=com.brave.browser'
});

export function browserRecommendation({userAgent='',platform='',maxTouchPoints=0,mobile=false,brave=false}={}){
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

export async function isBraveBrowser(nav){
 try{return typeof nav?.brave?.isBrave==='function'&&await nav.brave.isBrave()===true;}catch{return false;}
}

function dismissed(){
 try{return localStorage.getItem(DISMISS_KEY)==='1';}catch{return false;}
}
export async function appendBrowserHelp(area,nav=globalThis.navigator){
 if(!BROWSER_HELP_ENABLED||!nav||dismissed())return;
 const brave=await isBraveBrowser(nav);
 if(!area.isConnected||dismissed())return;
 const rec=browserRecommendation({userAgent:nav.userAgent,platform:nav.platform,maxTouchPoints:nav.maxTouchPoints,mobile:nav.userAgentData?.mobile,brave});
 if(!rec)return;
 const banner=document.createElement('aside');banner.className='browser-help';banner.setAttribute('aria-label','Opções do navegador');
 const content=document.createElement('div');
 const title=document.createElement('strong');title.textContent='Quer reduzir anúncios e interrupções?';
 const text=document.createElement('p');text.textContent=(rec.detail?rec.detail+' ':'')+'Instalação opcional. Não há garantia de reprodução sem anúncios; o provedor controla o player.';
 content.append(title,text);
 const actions=document.createElement('div');actions.className='browser-help-actions';
 const link=document.createElement('a');link.className='browser-help-link';link.href=rec.url;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Instalar '+rec.label;
 const close=document.createElement('button');close.type='button';close.textContent='Não mostrar novamente';close.className='browser-help-dismiss';
 close.addEventListener('click',()=>{try{localStorage.setItem(DISMISS_KEY,'1');}catch{}banner.remove();});
 actions.append(link,close);banner.append(content,actions);
 // Outside the iframe, after the provider player; never cover controls.
 area.insertBefore(banner,area.children[1]||null);
}
