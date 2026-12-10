"""Add Google Analytics 4 and a cookie consent banner to every page in site/.

Usage: python scripts/add_analytics.py site GTM-XXXXXXXX  (Google tag ID from GA4)

Safe to run again: the old block between the ITEM-ANALYTICS markers is replaced.
GA4 runs in Consent Mode v2: until a visitor clicks "Accept", Google receives only
cookieless pings and no cookies are stored. "Decline" keeps it that way.
"""
import pathlib
import re
import sys

START = "<!-- ITEM-ANALYTICS START -->"
END = "<!-- ITEM-ANALYTICS END -->"

HEAD = """<!-- ITEM-ANALYTICS START -->
<script>
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
(function(){
  var c = null;
  try { c = localStorage.getItem("item_consent"); } catch (e) {}
  var g = c === "granted" ? "granted" : "denied";
  gtag("consent", "default", {
    ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied",
    analytics_storage: g, wait_for_update: 500
  });
})();
gtag("js", new Date());
</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=__GA_ID__"></script>
<style>
#item-consent{position:fixed;left:16px;right:16px;bottom:16px;z-index:2147483647;max-width:440px;
  background:#fff;color:#1a1f36;border:1px solid rgba(0,0,0,.08);border-radius:14px;
  box-shadow:0 10px 40px rgba(0,0,0,.18);padding:16px 18px;
  font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Arial,sans-serif}
#item-consent p{margin:0 0 12px}
#item-consent .b{display:flex;gap:8px;justify-content:flex-end}
#item-consent button{cursor:pointer;border-radius:9px;padding:8px 16px;font:inherit;font-weight:600;border:1px solid #1a1f36}
#item-consent .a{background:#1a1f36;color:#fff}
#item-consent .d{background:#fff;color:#1a1f36}
</style>
<script>
(function(){
  function set(v){
    try { localStorage.setItem("item_consent", v); } catch (e) {}
    gtag("consent", "update", { analytics_storage: v });
  }
  function show(){
    if (document.getElementById("item-consent")) return;
    var d = document.createElement("div");
    d.id = "item-consent";
    d.setAttribute("role", "dialog");
    d.setAttribute("aria-label", "Cookie consent");
    d.innerHTML = '<p>We use analytics cookies to understand how visitors use this site. ' +
      'No advertising cookies are used.</p>' +
      '<div class="b"><button class="d" type="button">Decline</button>' +
      '<button class="a" type="button">Accept</button></div>';
    d.querySelector(".a").onclick = function(){ set("granted"); d.remove(); };
    d.querySelector(".d").onclick = function(){ set("denied"); d.remove(); };
    document.body.appendChild(d);
  }
  window.itemCookieSettings = show;
  var c = null;
  try { c = localStorage.getItem("item_consent"); } catch (e) {}
  if (c !== "granted" && c !== "denied") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", show);
    else show();
  }
})();
</script>
<!-- ITEM-ANALYTICS END -->"""


def main():
    root = pathlib.Path(sys.argv[1])
    ga_id = sys.argv[2]
    if not re.fullmatch(r"GTM-[A-Z0-9]{6,12}", ga_id):
        sys.exit(f"Not a Google tag ID: {ga_id}")
    block = HEAD.replace("__GA_ID__", ga_id)
    pattern = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)
    changed = 0
    for f in sorted(root.rglob("*.html")):
        html = f.read_text(encoding="utf-8")
        if START in html:
            new = pattern.sub(lambda m: block, html, count=1)
        else:
            i = html.find("<head>")
            if i < 0:
                print("no <head>:", f)
                continue
            i += len("<head>")
            new = html[:i] + block + html[i:]
        if new != html:
            f.write_text(new, encoding="utf-8")
            changed += 1
            print("updated", f)
    print(f"{changed} file(s) changed")


if __name__ == "__main__":
    main()
