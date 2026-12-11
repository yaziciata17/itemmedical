# -*- coding: utf-8 -*-
"""Make itemmedical.com bilingual (English + Turkish) and set per-page SEO metadata.

Usage: python scripts/i18n/item_i18n.py site

- writes site/i18n.js (language runtime: EN/TR switch, Turkish text, titles, hreflang)
- updates every English page (lang, title, description, hreflang, i18n.js)
- generates the Turkish pages under site/tr/ (translated text in the HTML itself)
- regenerates site/sitemap.xml with both languages
Safe to run again.
"""
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dicts import ITEM, ITEM_DESC, ITEM_PRODUCTS, ITEM_HOME  # noqa: E402

BASE = "https://www.itemmedical.com"
START, END = "<!--I18N START-->", "<!--I18N END-->"


def page_path(rel):
    rel = rel.as_posix()
    if rel == "index.html":
        return "/"
    return "/" + rel[:-5]


def tr_path(p):
    return "/tr/" if p == "/" else "/tr" + p


def build_meta(site):
    meta = {"/": ITEM_HOME}
    for f in sorted((site / "products").glob("*.html")):
        slug = f.stem
        if slug not in ITEM_PRODUCTS:
            print("no product metadata for", slug)
            continue
        name, en_focus, tr_focus = ITEM_PRODUCTS[slug]
        h = html.unescape(f.read_text(encoding="utf-8"))
        desc = next((k for k in ITEM_DESC if k in h), None)
        en_d = (desc + " " if desc else "") + "Available in Türkiye through ITEM Medical Technologies."
        tr_d = (ITEM_DESC[desc] + " " if desc else "") + "Türkiye'de ITEM Medical Technologies aracılığıyla sunulmaktadır."
        meta["/products/" + slug] = {
            "en": {"t": f"{name} – {en_focus} | ITEM Medical Technologies", "d": en_d},
            "tr": {"t": f"{name} – {tr_focus} | ITEM Medical Technologies", "d": tr_d},
        }
    return meta


def esc(s):
    return html.escape(s, quote=True)


def set_title(h, t):
    return re.sub(r"<title>.*?</title>", "<title>" + esc(t) + "</title>", h, count=1, flags=re.S)


def set_meta(h, attr, key, val):
    pat = re.compile(r'(<meta\s+' + attr + r'="' + re.escape(key) + r'"\s+content=")[^"]*(")')
    if pat.search(h):
        return pat.sub(lambda m: m.group(1) + esc(val) + m.group(2), h, count=1)
    return h


def set_link(h, rel, href):
    pat = re.compile(r'(<link\s+rel="' + rel + r'"\s+href=")[^"]*(")')
    return pat.sub(lambda m: m.group(1) + href + m.group(2), h, count=1)


def set_lang(h, lang):
    def fix(m):
        tag = re.sub(r'\s+lang="[^"]*"', "", m.group(0))
        return tag[:-1] + f' lang="{lang}">'
    return re.sub(r"<html\b[^>]*>", fix, h, count=1)


ORG_LD = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "ITEM Medical Technologies, LLC",
    "url": BASE + "/",
    "email": "atayazici@itemmedical.com",
    "foundingDate": "1990",
    "address": [
        {"@type": "PostalAddress", "streetAddress": "62 NE 167th Street, Suite 1129", "addressLocality": "Miami",
         "addressRegion": "FL", "postalCode": "33162", "addressCountry": "US"},
        {"@type": "PostalAddress", "streetAddress": "Sinpaş Altınoran, Tower 2, No: 1", "addressLocality": "Çankaya",
         "addressRegion": "Ankara", "postalCode": "06550", "addressCountry": "TR"},
    ],
    "contactPoint": [
        {"@type": "ContactPoint", "telephone": "+1-754-295-6577", "contactType": "sales", "areaServed": "US"},
        {"@type": "ContactPoint", "telephone": "+90-552-623-5721", "contactType": "sales", "areaServed": "TR",
         "availableLanguage": ["Turkish", "English"]},
    ],
}


def head_block(p):
    en, tr = BASE + p, BASE + tr_path(p)
    b = START + '<script src="/i18n.js"></script>'
    b += f'<link rel="alternate" hreflang="en" href="{en}"><link rel="alternate" hreflang="tr" href="{tr}">'
    b += f'<link rel="alternate" hreflang="x-default" href="{en}">'
    if p == "/":
        b += '<script type="application/ld+json">' + json.dumps(ORG_LD, ensure_ascii=False) + "</script>"
    return b + END


EXTRA_OLD = "if(v.indexOf(T.desc)>-1)v=v.split(T.desc).join(p.desc);"
EXTRA_NEW = EXTRA_OLD + ("var TD=window.__trDict;if(TD&&TD[T.desc]&&TD[p.desc]&&v.indexOf(TD[T.desc])>-1)"
                         "v=v.split(TD[T.desc]).join(TD[p.desc]);")


def english(h, p, m):
    h = re.sub(re.escape(START) + ".*?" + re.escape(END), "", h, flags=re.S)
    h = h.replace("<head>", "<head>" + head_block(p), 1)
    h = set_lang(h, "en")
    if m:
        e = m["en"]
        h = set_title(h, e["t"])
        h = set_meta(h, "name", "description", e["d"])
        for a, k in (("property", "og:title"), ("name", "twitter:title")):
            h = set_meta(h, a, k, e["t"])
        for a, k in (("property", "og:description"), ("name", "twitter:description")):
            h = set_meta(h, a, k, e["d"])
    h = set_link(h, "canonical", BASE + p)
    h = set_meta(h, "property", "og:url", BASE + p)
    if "__trDict" not in h:
        h = h.replace(EXTRA_OLD, EXTRA_NEW)
    return h


SPLIT = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->)", re.S | re.I)
TEXT = re.compile(r">([^<]+)<")
ATTR = re.compile(r'\b(alt|placeholder|aria-label|title)="([^"]*)"')


def tr_text(raw):
    s = html.unescape(raw)
    k = re.sub(r"\s+", " ", s).strip()
    if not k or k not in ITEM:
        return None
    lead = re.match(r"\s*", s).group(0)
    trail = re.search(r"\s*$", s).group(0)
    return lead + html.escape(ITEM[k], quote=False) + trail


def turkish(h_en, p, m):
    h = set_lang(h_en, "tr")
    if m:
        t = m["tr"]
        h = set_title(h, t["t"])
        h = set_meta(h, "name", "description", t["d"])
        for a, k in (("property", "og:title"), ("name", "twitter:title")):
            h = set_meta(h, a, k, t["t"])
        for a, k in (("property", "og:description"), ("name", "twitter:description")):
            h = set_meta(h, a, k, t["d"])
    h = set_link(h, "canonical", BASE + tr_path(p))
    h = set_meta(h, "property", "og:url", BASE + tr_path(p))
    parts = SPLIT.split(h)
    for i in range(0, len(parts), 2):
        seg = TEXT.sub(lambda mm: ">" + (tr_text(mm.group(1)) or mm.group(1)) + "<", parts[i])

        def attr(mm):
            v = html.unescape(mm.group(2)).strip()
            if v in ITEM:
                return f'{mm.group(1)}="{esc(ITEM[v])}"'
            return mm.group(0)
        parts[i] = ATTR.sub(attr, seg)
    return "".join(parts)


def main():
    site = pathlib.Path(sys.argv[1])
    meta = build_meta(site)
    runtime = (HERE / "runtime.js").read_text(encoding="utf-8")
    config = {"dict": ITEM, "meta": meta, "base": BASE, "framer": True}
    (site / "i18n.js").write_text(runtime.replace("__CONFIG__", json.dumps(config, ensure_ascii=False)), encoding="utf-8")

    urls = []
    for f in sorted(site.rglob("*.html")):
        rel = f.relative_to(site)
        if rel.parts[0] == "tr" or rel.name == "404.html":
            continue
        p = page_path(rel)
        m = meta.get(p)
        h_en = english(f.read_text(encoding="utf-8"), p, m)
        f.write_text(h_en, encoding="utf-8")
        out = site / "tr" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(turkish(h_en, p, m), encoding="utf-8")
        urls.append(p)
        print("ok", p)

    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for p in urls:
        en, tr = BASE + p, BASE + tr_path(p)
        alts = (f'<xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
                f'<xhtml:link rel="alternate" hreflang="tr" href="{tr}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{en}"/>')
        for loc in (en, tr):
            sm.append(f"<url><loc>{loc}</loc>{alts}</url>")
    sm.append("</urlset>")
    (site / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    print(len(urls), "pages x 2 languages")


if __name__ == "__main__":
    main()
