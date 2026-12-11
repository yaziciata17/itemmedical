"""Add Cloudflare Web Analytics (cookieless, no consent needed) to every page in site/.

Usage: python scripts/add_cloudflare.py site <beacon-token>
Safe to run again: the old block between the CF-ANALYTICS markers is replaced.
"""
import pathlib
import re
import sys

START = "<!-- CF-ANALYTICS START -->"
END = "<!-- CF-ANALYTICS END -->"
TAG = (START + "<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
       "data-cf-beacon='{\"token\": \"__T__\"}'></script>" + END)


def main():
    root, token = pathlib.Path(sys.argv[1]), sys.argv[2]
    if not re.fullmatch(r"[0-9a-f]{32}", token):
        sys.exit("Not a Cloudflare beacon token: " + token)
    block = TAG.replace("__T__", token)
    pat = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)
    n = 0
    for f in sorted(root.rglob("*.html")):
        h = f.read_text(encoding="utf-8")
        if START in h:
            new = pat.sub(lambda m: block, h, count=1)
        elif "<head>" in h:
            i = h.find("<head>") + len("<head>")
            new = h[:i] + block + h[i:]
        else:
            continue
        if new != h:
            f.write_text(new, encoding="utf-8")
            n += 1
    print(n, "file(s) changed")


if __name__ == "__main__":
    main()
