# Adds the "Our Cooperative Companies" block (Onvitron, Diagnotech) under the
# ITEM logo on the home page (EN and TR). Logos are downloaded from the
# companies' own websites and trimmed. Safe to run more than once.
#
#   python scripts/add_partners.py site
import io
import json
import pathlib
import re
import sys
import urllib.request

from PIL import Image

SITE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "site")
OUT = SITE / "partners"
OUT.mkdir(exist_ok=True)

PARTNERS = [
    {"slug": "onvitron", "name": "Onvitron", "url": "https://www.onvitron.com", "label": "www.onvitron.com",
     "logo": "https://onvitron.com/wp-content/uploads/2026/04/OnvitronWebLogo1-scaled.png", "h": 44},
    {"slug": "diagnotech", "name": "Diagnotech", "url": "https://www.diagnotech.com.tr", "label": "www.diagnotech.com.tr",
     "logo": "https://diagnotech.com.tr/logo.png", "h": 44},
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


for p in PARTNERS:
    im = Image.open(io.BytesIO(fetch(p["logo"]))).convert("RGBA")
    # Trim transparent / white margins.
    px = im.load()
    w, h = im.size
    mask = Image.new("L", im.size, 0)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 20 and not (r > 240 and g > 240 and b > 240):
                mp[x, y] = 255
    box = mask.getbbox() or (0, 0, w, h)
    im = im.crop(box)
    # Keep 3x the display height for sharp screens, never upscale.
    th = min(im.height, p["h"] * 3)
    if im.height > th:
        im = im.resize((round(im.width * th / im.height), th), Image.LANCZOS)
    im.save(OUT / (p["slug"] + ".png"), optimize=True)
    print("logo", p["slug"], im.size)

CSS = """#item-partners{width:100%;box-sizing:border-box;padding:8px 20px 28px;display:flex;flex-direction:column;align-items:center;gap:14px;font-family:Inter,"Inter Placeholder",system-ui,sans-serif}
#item-partners .ip-t{margin:0;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:rgb(15,76,129);text-align:center}
#item-partners .ip-r{display:flex;flex-wrap:wrap;justify-content:center;gap:16px;width:100%;max-width:760px}
#item-partners a{flex:1 1 240px;max-width:360px;display:flex;flex-direction:column;align-items:center;gap:10px;padding:18px 20px;background:#fff;border:1px solid rgba(15,76,129,.12);border-radius:18px;box-shadow:0 8px 18px rgba(15,76,129,.06);text-decoration:none;transition:transform .2s,box-shadow .2s}
#item-partners a:hover{transform:translateY(-2px);box-shadow:0 12px 24px rgba(15,76,129,.12)}
#item-partners img{height:44px;width:auto;max-width:100%;object-fit:contain}
#item-partners span{font-size:14px;font-weight:500;color:rgb(15,34,56)}
#item-partners .ip-g{margin-top:14px}
#item-partners .ip-c{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;max-width:760px}
#item-partners .ip-c b{font-size:17px;font-weight:700;color:rgb(15,34,56);background:#fff;border:1px solid rgba(15,76,129,.15);border-radius:999px;padding:8px 17px}"""

cards = "".join(
    '<a href="%s" target="_blank" rel="noopener"><img alt="%s" src="/partners/%s.png"><span>%s</span></a>'
    % (p["url"], p["name"], p["slug"], p["label"]) for p in PARTNERS)

JS = """(function(){
var CSS=%s, CARDS=%s;
var TITLE={en:"Our Cooperative Companies",tr:"İş Birliği Yaptığımız Firmalar"};
var RT={en:"Our Regions in Diagnostics",tr:"Diagnostik Alanındaki Bölgelerimiz"};
var RG={en:["Türkiye","Azerbaijan","Uzbekistan","Georgia","Turkmenistan","Kazakhstan","Kyrgyzstan","Iraq"],tr:["Türkiye","Azerbaycan","Özbekistan","Gürcistan","Türkmenistan","Kazakistan","Kırgızistan","Irak"]};
function lang(){return (window.__siteLang==="tr"||/^\\/tr(\\/|$)/.test(location.pathname)||document.documentElement.lang==="tr")?"tr":"en";}
function ensure(){
  if(!document.getElementById("ip-css")){var s=document.createElement("style");s.id="ip-css";s.textContent=CSS;(document.head||document.documentElement).appendChild(s);}
  var heroes=document.querySelectorAll('[data-framer-name="Premium Medical Technology Hero"]');
  for(var i=0;i<heroes.length;i++){var h=heroes[i],prev=h.previousElementSibling;
    if(prev&&prev.className==="item-partners-wrap")continue;
    var sec=document.createElement("section");sec.className="item-partners-wrap";sec.id=i?"":"item-partners";
    sec.innerHTML='<div id="item-partners"><p class="ip-t">'+TITLE[lang()]+'</p><div class="ip-r">'+CARDS+'</div><p class="ip-t ip-g">'+RT[lang()]+'</p><div class="ip-c"><b>'+RG[lang()].join('</b><b>')+'</b></div></div>';
    sec.style.width="100%%";h.parentNode.insertBefore(sec,h);}
}
var q=0;function sch(){if(q)return;q=1;(window.requestAnimationFrame||setTimeout)(function(){q=0;try{ensure();}catch(e){}});}
function start(){ensure();new MutationObserver(sch).observe(document.body,{childList:true,subtree:true});}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start);else start();
window.addEventListener("load",sch);
})();
""" % (json.dumps(CSS), json.dumps(cards))

# The CSS targets #item-partners; several hero variants may exist, so style by class too.
JS = JS.replace('sec.id=i?"":"item-partners";', '')
(SITE / "partners.js").write_text(JS, encoding="utf-8")

import hashlib
TAG = '<script src="/partners.js?v=%s" defer></script>' % hashlib.md5(JS.encode("utf-8")).hexdigest()[:8]
for f in [SITE / "index.html", SITE / "tr" / "index.html"]:
    if not f.exists():
        continue
    t = f.read_text(encoding="utf-8")
    t2 = re.sub(r'<script src="/partners\.js[^"]*" defer></script>', "", t)
    t2 = t2.replace("</head>", TAG + "</head>", 1)
    if t2 != t:
        f.write_text(t2, encoding="utf-8")
        print("tag", f)
