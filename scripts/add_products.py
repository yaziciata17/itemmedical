# Adds partner products that are not in Framer's CMS to the static site:
#   - a product page for each (same layout as the DySIS Medical page),
#   - a card in the home page product grid (added in the browser after Framer loads),
#   - sitemap entries,
# and renames NanoFabrx to Nufabrx in the menu and search.
# Safe to run more than once.
#
#   python scripts/add_products.py site
import glob, json, os, re, sys
from bs4 import BeautifulSoup, Comment

SITE_DIR = sys.argv[1] if len(sys.argv) > 1 else "site"
TEMPLATE = "dysis-medical"
T_NAME = "DySIS Medical"
T_DESC = "Providers of high-resolution digital Smart Colposcopy systems for early detection of cervical lesions."
T_SITE = "https://www.dysismedical.com/"
T_MAIN = "j4hdT8UTNhs"

PRODUCTS = [
    {
        "slug": "guided-therapeutics",
        "name": "Guided Therapeutics",
        "desc": "Experts in biophotonic technology for early, non-invasive cancer detection, including the LuViva Advanced Cervical Scan.",
        "site": "https://www.guidedinc.com/",
        "main": "YuHGRhBBSDY",
        "gallery": ["3Fvfw3C5leI", "2IzFHoohogg", "yc95qgR-Wcs"],
        "after": "dysis-medical",
        "menu": "Gynecology",
    },
    {
        "slug": "nufabrx",
        "name": "Nufabrx",
        "desc": "Creators of HealthWear®, capsaicin-infused compression sleeves for targeted, opioid-free pain relief.",
        "site": "https://nufabrxglobal.com/",
        "main": "DwvMy68NfQk",
        "gallery": ["Em90_tqZxtY", "e3CYN5LKaM4", "VOJBec3NQIg"],
        "after": "arcuro-medical",
        "menu": "Orthopedics",
    },
]

OLD_NUFABRX_DESC = "Innovators in advanced drug delivery platforms and specialized nanomedicine."
NUFABRX_DESC = PRODUCTS[1]["desc"]


def build_page(p):
    html = open(os.path.join(SITE_DIR, "products", TEMPLATE + ".html"), encoding="utf-8").read()
    soup = BeautifulSoup(html, "lxml")
    # Static page: no Framer runtime or hydration data.
    for s in soup.find_all("script"):
        s.decompose()
    for l in soup.find_all("link", rel=lambda v: v and "modulepreload" in v):
        l.decompose()
    main = soup.find(id="main")
    if main and main.has_attr("data-framer-hydrate-v2"):
        del main["data-framer-hydrate-v2"]
    # The CryoFos-only video section.
    for sec in soup.find_all("section"):
        if "See CryoFos" in sec.get_text():
            c = sec
            while c.parent and not any("-container" in x for x in (c.get("class") or [])):
                c = c.parent
            (c if c.parent else sec).decompose()
            break
    for t in soup.find_all(string=True):
        if isinstance(t, Comment):
            continue
        new = t.replace(T_NAME, p["name"]).replace(T_DESC, p["desc"])
        if new != t:
            t.replace_with(new)
    for tag in soup.find_all(True):
        for attr in ("content", "href", "alt", "title", "aria-label"):
            v = tag.get(attr)
            if isinstance(v, str):
                v2 = (v.replace(T_NAME, p["name"]).replace(T_DESC, p["desc"]).replace(T_SITE, p["site"])
                        .replace("/products/" + TEMPLATE, "/products/" + p["slug"]))
                if v2 != v:
                    tag[attr] = v2
    for f in soup.find_all("iframe"):
        if T_MAIN in f.get("src", ""):
            f["src"] = "https://www.youtube.com/embed/%s?iv_load_policy=3&rel=0&modestbranding=1&playsinline=1" % p["main"]
    for i, vid in enumerate(p["gallery"], 1):
        for card in soup.find_all(attrs={"data-framer-name": "Video Link %d" % i}):
            art = card.find("article")
            if not art:
                continue
            img = art.find("img")
            if img:
                img["src"] = "https://i.ytimg.com/vi/%s/sddefault.jpg" % vid
                img["alt"] = "%s video %d" % (p["name"], i)
            fr = art.find("iframe")
            if fr:
                fr["src"] = "https://www.youtube.com/embed/%s?iv_load_policy=3&rel=0&modestbranding=1&playsinline=1&autoplay=0" % vid
            art["data-yt"] = vid
    out = str(soup)
    left = [w for w in ("DySIS", "dysis", T_MAIN, "Ocf_lR0P5z0", "UZzA51oBygc", "See CryoFos") if w in out]
    assert not left, (p["slug"], left)
    play = ('<script>document.addEventListener("click",function(e){var a=e.target.closest("article[data-yt]");'
            'if(!a||a.dataset.playing)return;a.dataset.playing="1";var f=a.querySelector("iframe"),i=a.querySelector("img"),'
            'b=a.querySelector("button");if(f){f.src=f.src.replace("autoplay=0","autoplay=1");f.style.display="block";}'
            'if(i)i.style.display="none";if(b)b.style.display="none";});</script>')
    out = out.replace("</body>", play + "</body>")
    path = os.path.join(SITE_DIR, "products", p["slug"] + ".html")
    open(path, "w", encoding="utf-8").write(out)
    print("page", path, len(out))


def rename_nufabrx(text):
    return (text.replace("NanoFabRx", "Nufabrx").replace("NanoFabrx", "Nufabrx")
                .replace("/products/nanofabrx", "/products/nufabrx").replace("slug:`nanofabrx`", "slug:`nufabrx`")
                .replace(OLD_NUFABRX_DESC, NUFABRX_DESC))


# Home page grid: clone the DySIS Medical card after Framer has rendered the page.
CARD_SCRIPT_MARK = "/*item-extra-cards*/"


def card_script():
    data = [{k: p[k] for k in ("slug", "name", "desc", "site", "main", "after", "menu")} for p in PRODUCTS]
    js = """<script>%s(function(){
var P=%s,T={slug:%s,name:%s,desc:%s,site:%s,main:%s};
function itemOf(a,list){var e=a;while(e&&e.parentElement!==list)e=e.parentElement;return e;}
function fix(c,p){
 var w=document.createTreeWalker(c,NodeFilter.SHOW_TEXT),n;
 while(n=w.nextNode()){var v=n.nodeValue;if(v.indexOf(T.name)>-1)v=v.split(T.name).join(p.name);if(v.indexOf(T.desc)>-1)v=v.split(T.desc).join(p.desc);if(v!==n.nodeValue)n.nodeValue=v;}
 c.querySelectorAll("a[href]").forEach(function(a){var h=a.getAttribute("href");if(h.indexOf("products/"+T.slug)>-1)a.setAttribute("href",h.replace("products/"+T.slug,"products/"+p.slug));else if(h===T.site)a.setAttribute("href",p.site);});
 c.querySelectorAll("img").forEach(function(i){if(i.src.indexOf(T.main)>-1){i.src="https://i.ytimg.com/vi/"+p.main+"/sddefault.jpg";i.removeAttribute("srcset");}});
 c.querySelectorAll("iframe").forEach(function(f){if(f.src.indexOf(T.main)>-1)f.src="https://www.youtube.com/embed/"+p.main+"?iv_load_policy=3&rel=0&modestbranding=1&playsinline=1&autoplay=0";});
 c.querySelectorAll("article").forEach(function(a){a.setAttribute("data-yt",p.main);});
 c.setAttribute("data-extra-card",p.slug);
}
function run(){
 P.forEach(function(p){
  document.querySelectorAll('[data-framer-name="'+p.menu+' Product Grid"]').forEach(function(g){
   if(g.querySelector('[data-extra-link="'+p.slug+'"]')||!g.firstElementChild)return;
   var c=g.firstElementChild.cloneNode(true),a=c.querySelector("a");if(!a)return;
   a.textContent=p.name;a.setAttribute("href","./products/"+p.slug);
   c.setAttribute("data-framer-name",p.name+" Link Card");c.setAttribute("data-extra-link",p.slug);g.appendChild(c);
  });
 });
 document.querySelectorAll('a[href="./products/'+T.slug+'"]').forEach(function(a){
  if(a.closest('[data-framer-name$="Product Grid"]'))return;
  var list=a.parentElement;while(list&&list.children.length<10)list=list.parentElement;if(!list)return;
  var tpl=itemOf(a,list);if(!tpl)return;
  P.forEach(function(p){
   if(list.querySelector('[data-extra-card="'+p.slug+'"]'))return;
   var ref=list.querySelector('a[href="./products/'+p.after+'"]');var refItem=ref?itemOf(ref,list):null;
   var c=tpl.cloneNode(true);fix(c,p);
   if(refItem&&refItem.nextSibling)list.insertBefore(c,refItem.nextSibling);else list.appendChild(c);
  });
 });
}
document.addEventListener("click",function(e){var a=e.target.closest("[data-extra-card] article[data-yt]");if(!a||a.dataset.playing)return;e.preventDefault();a.dataset.playing="1";var f=a.querySelector("iframe"),i=a.querySelector("img"),b=a.querySelector("button");if(f){f.src=f.src.replace("autoplay=0","autoplay=1");f.style.display="block";}if(i)i.style.display="none";if(b)b.style.display="none";},true);
var t;function later(){clearTimeout(t);t=setTimeout(run,300);}
window.addEventListener("load",function(){setTimeout(function(){run();new MutationObserver(later).observe(document.getElementById("main")||document.body,{childList:true,subtree:true});},1200);});
})();</script>""" % (CARD_SCRIPT_MARK, json.dumps(data, ensure_ascii=False), json.dumps(TEMPLATE), json.dumps(T_NAME),
                    json.dumps(T_DESC), json.dumps(T_SITE), json.dumps(T_MAIN))
    return js


def main():
    for p in PRODUCTS:
        build_page(p)

    # Menu and search data (Framer modules) + server-rendered home page.
    for f in glob.glob(os.path.join(SITE_DIR, "fuc", "sites", "*", "*.mjs")):
        s = open(f, encoding="utf-8").read()
        s2 = rename_nufabrx(s)
        if s2 != s:
            open(f, "w", encoding="utf-8").write(s2)
            print("patched", f)
    idx = os.path.join(SITE_DIR, "index.html")
    s = open(idx, encoding="utf-8").read()
    s2 = rename_nufabrx(s)
    # Replace an earlier version of the card script, if any.
    s2 = re.sub(r"<script>" + re.escape(CARD_SCRIPT_MARK) + r".*?</script>", "", s2, flags=re.S)
    s2 = s2.replace("</body>", card_script() + "</body>")
    if s2 != s:
        open(idx, "w", encoding="utf-8").write(s2)
        print("patched", idx)

    sm = os.path.join(SITE_DIR, "sitemap.xml")
    xml = open(sm, encoding="utf-8").read()
    for p in PRODUCTS:
        loc = "https://www.itemmedical.com/products/" + p["slug"]
        if loc not in xml:
            xml = xml.replace("</urlset>", "<url><loc>%s</loc></url>\n</urlset>" % loc)
    open(sm, "w", encoding="utf-8").write(xml)
    print("sitemap ok")


main()
