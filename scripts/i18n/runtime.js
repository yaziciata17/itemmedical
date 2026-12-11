/* Site language (EN/TR) runtime. Generated file: edit scripts/i18n and rebuild. */
(function () {
  var C = __CONFIG__;
  var D = C.dict, M = C.meta || {}, BASE = C.base;
  var W = window, d = document, L = location, docEl = d.documentElement;
  var bot = /bot|crawl|spider|slurp|google|bing|yandex|baidu|duckduck|lighthouse|headless|prerender/i.test(navigator.userAgent);
  function store(v) {
    try {
      if (v === undefined) return localStorage.getItem("site_lang");
      localStorage.setItem("site_lang", v);
    } catch (e) {}
    return null;
  }
  function enPath(p) { p = p.replace(/^\/tr(?=\/|$)/, ""); return p || "/"; }
  function trPath(p) { p = enPath(p); return "/tr" + (p === "/" ? "/" : p); }
  function cleanPath(p) { p = enPath(p).replace(/\.html$/, "").replace(/\/index$/, "/"); return p; }

  var path = L.pathname, isTr = /^\/tr(\/|$)/.test(path), lang;
  if (isTr) {
    lang = "tr";
    if (!bot) store("tr");
  } else {
    var s = bot ? null : store();
    var nav = ((navigator.languages && navigator.languages[0]) || navigator.language || "").toLowerCase();
    if (!bot && (s === "tr" || (!s && nav.indexOf("tr") === 0))) {
      if (!s) store("tr");
      L.replace(trPath(path) + L.search + L.hash);
      return;
    }
    lang = "en";
  }
  W.__siteLang = lang;
  if (lang === "tr") W.__trDict = D;
  if (isTr && C.framer) {
    // Framer's router only knows the English routes: let it hydrate on the English path.
    try { history.replaceState(history.state, "", enPath(path) + L.search + L.hash); } catch (e) {}
  }
  docEl.setAttribute("lang", lang);

  /* ---------- text translation ---------- */
  var ATTR = ["placeholder", "aria-label", "alt", "title"];
  var SKIP = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, CODE: 1, PRE: 1, TITLE: 1 };
  function tx(s) {
    var k = s.replace(/\s+/g, " ").trim();
    if (!k || !Object.prototype.hasOwnProperty.call(D, k)) return null;
    var v = D[k];
    return s.match(/^\s*/)[0] + v + s.match(/\s*$/)[0];
  }
  function skipped(el) {
    return !el || SKIP[el.nodeName] || (el.closest && el.closest("[data-no-tr]"));
  }
  function txNode(n) {
    if (skipped(n.parentNode)) return;
    var v = tx(n.nodeValue);
    if (v !== null && v !== n.nodeValue) n.nodeValue = v;
  }
  function txEl(e) {
    if (!e.getAttribute) return;
    for (var i = 0; i < ATTR.length; i++) {
      var a = e.getAttribute(ATTR[i]);
      if (a) { var v = tx(a); if (v !== null && v !== a) e.setAttribute(ATTR[i], v); }
    }
  }
  function walk(r) {
    if (!r) return;
    if (r.nodeType === 3) { txNode(r); return; }
    if (r.nodeType !== 1 || skipped(r)) return;
    txEl(r);
    var w = d.createTreeWalker(r, 5, null), n;
    while ((n = w.nextNode())) { if (n.nodeType === 3) txNode(n); else txEl(n); }
  }

  /* ---------- head: title, description, canonical, hreflang ---------- */
  var head = d.head || docEl;
  function all(sel, make, attr, val) {
    var l = d.querySelectorAll(sel);
    if (!l.length) { var e = make(); head.appendChild(e); l = [e]; }
    for (var i = 0; i < l.length; i++) if (l[i].getAttribute(attr) !== val) l[i].setAttribute(attr, val);
  }
  function meta(attr, key, val) {
    all("meta[" + attr + '="' + key + '"]', function () {
      var e = d.createElement("meta"); e.setAttribute(attr, key); return e;
    }, "content", val);
  }
  function link(rel, href, hl) {
    all('link[rel="' + rel + '"]' + (hl ? '[hreflang="' + hl + '"]' : ""), function () {
      var e = d.createElement("link"); e.setAttribute("rel", rel); if (hl) e.setAttribute("hreflang", hl); return e;
    }, "href", href);
  }
  function setMeta() {
    var p = cleanPath(L.pathname);
    var m = M[p] && M[p][lang];
    if (m) {
      if (d.title !== m.t) d.title = m.t;
      meta("name", "description", m.d);
      meta("property", "og:title", m.t);
      meta("property", "og:description", m.d);
      meta("name", "twitter:title", m.t);
      meta("name", "twitter:description", m.d);
    }
    var en = BASE + p, tr = BASE + trPath(p);
    link("canonical", lang === "tr" ? tr : en);
    meta("property", "og:url", lang === "tr" ? tr : en);
    meta("property", "og:locale", lang === "tr" ? "tr_TR" : "en_US");
    link("alternate", en, "en");
    link("alternate", tr, "tr");
    link("alternate", en, "x-default");
    if (docEl.getAttribute("lang") !== lang) docEl.setAttribute("lang", lang);
  }
  var pend = false;
  function later() {
    if (pend) return;
    pend = true;
    Promise.resolve().then(function () { pend = false; setMeta(); });
  }

  var mo = new MutationObserver(function (ms) {
    if (lang === "tr") {
      for (var i = 0; i < ms.length; i++) {
        var m = ms[i];
        if (m.type === "childList") { for (var j = 0; j < m.addedNodes.length; j++) walk(m.addedNodes[j]); }
        else if (m.type === "characterData") txNode(m.target);
        else if (m.type === "attributes" && ATTR.indexOf(m.attributeName) > -1) txEl(m.target);
      }
    }
    later();
  });
  mo.observe(docEl, lang === "tr"
    ? { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTR.concat(["href", "content"]) }
    : { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["href", "content"] });

  ["pushState", "replaceState"].forEach(function (k) {
    var f = history[k];
    history[k] = function () { var r = f.apply(this, arguments); later(); return r; };
  });
  W.addEventListener("popstate", later);

  /* ---------- EN | TR switch ---------- */
  function ui() {
    if (d.getElementById("lang-switch") || !d.body) return;
    var st = d.createElement("style");
    st.textContent = "#lang-switch{position:fixed;right:16px;bottom:16px;z-index:2147483646;display:flex;gap:2px;" +
      "background:#fff;border:1px solid rgba(0,0,0,.12);border-radius:999px;box-shadow:0 4px 18px rgba(0,0,0,.14);" +
      "padding:3px;font:600 12px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Roboto,Arial,sans-serif}" +
      "#lang-switch a{display:block;padding:8px 12px;border-radius:999px;color:#1a1f36;text-decoration:none;letter-spacing:.05em}" +
      "#lang-switch a.on{background:#1a1f36;color:#fff}";
    d.head.appendChild(st);
    var p = cleanPath(L.pathname);
    var b = d.createElement("nav");
    b.id = "lang-switch";
    b.setAttribute("data-no-tr", "");
    b.setAttribute("aria-label", "Language / Dil");
    b.innerHTML = '<a href="' + p + '" hreflang="en" data-l="en"' + (lang === "en" ? ' class="on" aria-current="true"' : "") + ">EN</a>" +
      '<a href="' + trPath(p) + '" hreflang="tr" data-l="tr"' + (lang === "tr" ? ' class="on" aria-current="true"' : "") + ">TR</a>";
    b.addEventListener("click", function (e) {
      var a = e.target.closest("a");
      if (!a) return;
      e.preventDefault();
      var l = a.getAttribute("data-l");
      store(l);
      var cp = cleanPath(L.pathname);
      L.href = (l === "tr" ? trPath(cp) : cp) + L.hash;
    });
    d.body.appendChild(b);
  }

  if (lang === "tr") walk(docEl);
  setMeta();
  function ready() { if (lang === "tr") walk(d.body); setMeta(); ui(); }
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", ready); else ready();
  W.addEventListener("load", function () { setMeta(); ui(); });
})();
