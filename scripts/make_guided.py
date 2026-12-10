# Builds site/products/guided-therapeutics.html from the DySIS Medical page
# (same Framer layout), as a static page with its own small video script.
import re, sys
from bs4 import BeautifulSoup, Comment

src, out = sys.argv[1], sys.argv[2]
html = open(src, encoding="utf-8").read()

NAME = "Guided Therapeutics"
DESC = "Experts in biophotonic technology for early, non-invasive cancer detection, including the LuViva Advanced Cervical Scan."
SITE = "https://www.guidedinc.com/"
MAIN = "YuHGRhBBSDY"
GALLERY = ["3Fvfw3C5leI", "2IzFHoohogg", "yc95qgR-Wcs"]

soup = BeautifulSoup(html, "lxml")

# Drop Framer runtime, hydration data and preloads: this page is static.
for s in soup.find_all("script"):
    s.decompose()
for l in soup.find_all("link", rel=lambda v: v and ("modulepreload" in v)):
    l.decompose()
main = soup.find(id="main")
if main and main.has_attr("data-framer-hydrate-v2"):
    del main["data-framer-hydrate-v2"]

# Remove the CryoFos-only video showcase section.
for sec in soup.find_all("section"):
    if "See CryoFos" in sec.get_text():
        c = sec
        while c.parent and not any("-container" in x for x in (c.get("class") or [])):
            c = c.parent
        (c if c.parent else sec).decompose()
        break

# Text replacements.
for t in soup.find_all(string=True):
    if isinstance(t, Comment):
        continue
    new = t.replace("DySIS Medical", NAME).replace(
        "Providers of high-resolution digital Smart Colposcopy systems for early detection of cervical lesions.", DESC)
    if new != t:
        t.replace_with(new)
for tag in soup.find_all(True):
    for attr in ("content", "href", "alt", "title", "aria-label"):
        v = tag.get(attr)
        if isinstance(v, str):
            v2 = (v.replace("DySIS Medical", NAME)
                    .replace("Providers of high-resolution digital Smart Colposcopy systems for early detection of cervical lesions.", DESC)
                    .replace("https://www.dysismedical.com/", SITE)
                    .replace("/products/dysis-medical", "/products/guided-therapeutics"))
            if v2 != v:
                tag[attr] = v2

# Main video.
for f in soup.find_all("iframe"):
    if "j4hdT8UTNhs" in f.get("src", ""):
        f["src"] = "https://www.youtube.com/embed/%s?iv_load_policy=3&rel=0&modestbranding=1&playsinline=1" % MAIN

# Gallery cards (Video Link 1..3).
for i, vid in enumerate(GALLERY, 1):
    for card in soup.find_all(attrs={"data-framer-name": "Video Link %d" % i}):
        art = card.find("article")
        if not art:
            continue
        img = art.find("img")
        if img:
            img["src"] = "https://i.ytimg.com/vi/%s/sddefault.jpg" % vid
            img["alt"] = "LuViva video %d" % i
        fr = art.find("iframe")
        if fr:
            fr["src"] = "https://www.youtube.com/embed/%s?iv_load_policy=3&rel=0&modestbranding=1&playsinline=1&autoplay=0" % vid
        art["data-yt"] = vid

out_html = str(soup)
leftover = [w for w in ("DySIS", "dysis", "j4hdT8UTNhs", "Ocf_lR0P5z0", "UZzA51oBygc", "See CryoFos") if w in out_html]
assert not leftover, leftover

# Click a gallery card to play it (Framer's own script is not loaded on this page).
PLAY = """<script>document.addEventListener("click",function(e){var a=e.target.closest("article[data-yt]");if(!a||a.dataset.playing)return;a.dataset.playing="1";var f=a.querySelector("iframe"),i=a.querySelector("img"),b=a.querySelector("button");if(f){f.src=f.src.replace("autoplay=0","autoplay=1");f.style.display="block";}if(i)i.style.display="none";if(b)b.style.display="none";});</script>"""
out_html = out_html.replace("</body>", PLAY + "</body>")
open(out, "w", encoding="utf-8").write(out_html)
print("ok", len(out_html))

# Add the page to the sitemap if a sitemap path was given.
if len(sys.argv) > 3:
    sm = sys.argv[3]
    xml = open(sm, encoding="utf-8").read()
    loc = "https://www.itemmedical.com/products/guided-therapeutics"
    if loc not in xml:
        xml = xml.replace("</urlset>", "<url><loc>%s</loc></url>\n</urlset>" % loc)
        open(sm, "w", encoding="utf-8").write(xml)
        print("sitemap updated")
