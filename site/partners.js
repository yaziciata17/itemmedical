(function(){
var CSS="#item-partners{width:100%;box-sizing:border-box;padding:8px 20px 28px;display:flex;flex-direction:column;align-items:center;gap:14px;font-family:Inter,\"Inter Placeholder\",system-ui,sans-serif}\n#item-partners .ip-t{margin:0;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:rgb(15,76,129);text-align:center}\n#item-partners .ip-r{display:flex;flex-wrap:wrap;justify-content:center;gap:16px;width:100%;max-width:760px}\n#item-partners a{flex:1 1 240px;max-width:360px;display:flex;flex-direction:column;align-items:center;gap:10px;padding:18px 20px;background:#fff;border:1px solid rgba(15,76,129,.12);border-radius:18px;box-shadow:0 8px 18px rgba(15,76,129,.06);text-decoration:none;transition:transform .2s,box-shadow .2s}\n#item-partners a:hover{transform:translateY(-2px);box-shadow:0 12px 24px rgba(15,76,129,.12)}\n#item-partners img{height:44px;width:auto;max-width:100%;object-fit:contain}\n#item-partners span{font-size:14px;font-weight:500;color:rgb(15,34,56)}\n#item-partners .ip-g{margin-top:14px}\n#item-partners .ip-c{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;max-width:760px}\n#item-partners .ip-c b{font-size:14px;font-weight:500;color:rgb(15,34,56);background:#fff;border:1px solid rgba(15,76,129,.15);border-radius:999px;padding:7px 14px}", CARDS="<a href=\"https://www.onvitron.com\" target=\"_blank\" rel=\"noopener\"><img alt=\"Onvitron\" src=\"/partners/onvitron.png\"><span>www.onvitron.com</span></a><a href=\"https://www.diagnotech.com.tr\" target=\"_blank\" rel=\"noopener\"><img alt=\"Diagnotech\" src=\"/partners/diagnotech.png\"><span>www.diagnotech.com.tr</span></a>";
var TITLE={en:"Our Cooperative Companies",tr:"İş Birliği Yaptığımız Firmalar"};
var RT={en:"Our Regions in Diagnostics",tr:"Diagnostik Alanındaki Bölgelerimiz"};
var RG={en:["Türkiye","Azerbaijan","Uzbekistan","Georgia","Turkmenistan","Kazakhstan","Kyrgyzstan","Iraq"],tr:["Türkiye","Azerbaycan","Özbekistan","Gürcistan","Türkmenistan","Kazakistan","Kırgızistan","Irak"]};
function lang(){return (window.__siteLang==="tr"||/^\/tr(\/|$)/.test(location.pathname)||document.documentElement.lang==="tr")?"tr":"en";}
function ensure(){
  if(!document.getElementById("ip-css")){var s=document.createElement("style");s.id="ip-css";s.textContent=CSS;(document.head||document.documentElement).appendChild(s);}
  var heroes=document.querySelectorAll('[data-framer-name="Premium Medical Technology Hero"]');
  for(var i=0;i<heroes.length;i++){var h=heroes[i],prev=h.previousElementSibling;
    if(prev&&prev.className==="item-partners-wrap")continue;
    var sec=document.createElement("section");sec.className="item-partners-wrap";
    sec.innerHTML='<div id="item-partners"><p class="ip-t">'+TITLE[lang()]+'</p><div class="ip-r">'+CARDS+'</div><p class="ip-t ip-g">'+RT[lang()]+'</p><div class="ip-c"><b>'+RG[lang()].join('</b><b>')+'</b></div></div>';
    sec.style.width="100%";h.parentNode.insertBefore(sec,h);}
}
var q=0;function sch(){if(q)return;q=1;(window.requestAnimationFrame||setTimeout)(function(){q=0;try{ensure();}catch(e){}});}
function start(){ensure();new MutationObserver(sch).observe(document.body,{childList:true,subtree:true});}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start);else start();
window.addEventListener("load",sch);
})();
