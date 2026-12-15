# Hides partner products from itemmedical.com for now (currently: MeMed).
#   - adds a small script to every page that hides the home page card, menu
#     entries and any other block linking to these product pages (also after
#     Framer re-renders the page),
#   - deletes their product pages (EN and TR).
# To bring a product back: remove it from HIDE and restore its pages from git history.
# Safe to run more than once.
#
#   python scripts/hide_products.py site
import pathlib
import re
import sys

SITE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "site")
HIDE = ["memed"]
MARK = "/*item-hide*/"

pat = "|".join(re.escape(s) for s in HIDE)
JS = (
    "<script>" + MARK + "(function(){"
    "var re=new RegExp('products/(?:" + pat + ")(?:\\\\.html)?(?:[?#/]|$)','i');"
    "function bad(a){return re.test(a.getAttribute('href')||'');}"
    "function run(){var L=document.querySelectorAll('a[href]');"
    "for(var k=0;k<L.length;k++){var a=L[k];if(!bad(a))continue;var e=a;"
    "while(e.parentElement&&e.parentElement!==document.body){var p=e.parentElement,"
    "ls=p.querySelectorAll('a[href*=\"products/\"]'),only=true;"
    "for(var i=0;i<ls.length;i++){if(!bad(ls[i])){only=false;break;}}"
    "if(!only)break;e=p;}"
    "if(e.style.display!=='none')e.style.setProperty('display','none','important');}}"
    "var q=0;function sch(){if(q)return;q=1;(window.requestAnimationFrame||setTimeout)(function(){q=0;run();});}"
    "new MutationObserver(sch).observe(document.documentElement,{childList:true,subtree:true});"
    "document.addEventListener('DOMContentLoaded',run);window.addEventListener('load',run);"
    "})();</script>"
)

block = re.compile(r"<script>" + re.escape(MARK) + r".*?</script>", re.S)

n = 0
for f in sorted(SITE.rglob("*.html")):
    if f.parent.name == "products" and f.stem in HIDE:
        continue
    t = f.read_text(encoding="utf-8")
    new = block.sub("", t)
    if "</head>" in new:
        new = new.replace("</head>", JS + "</head>", 1)
    elif "</body>" in new:
        new = new.replace("</body>", JS + "</body>", 1)
    if new != t:
        f.write_text(new, encoding="utf-8")
        n += 1
print("pages updated:", n)

for slug in HIDE:
    for f in list(SITE.rglob(slug + ".html")):
        if f.parent.name == "products":
            f.unlink()
            print("deleted", f)
