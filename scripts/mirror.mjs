// Mirrors the live Framer site (www.itemmedical.com) into ./site as a static site
// that no longer depends on Framer hosting. Runs on GitHub Actions.
//
//   node scripts/mirror.mjs [origin]
//
// 1. Reads the sitemap, opens every page in a headless browser (scrolling to the
//    bottom so lazy content loads) and records every file it requests.
// 2. Downloads the raw HTML of each page plus every framerusercontent.com file
//    (scripts, fonts, images, videos, CMS data), following imports inside scripts.
// 3. Rewrites https://framerusercontent.com/... to local /fuc/... paths and removes
//    Framer's analytics and editor scripts.

import { chromium } from "playwright"
import fs from "node:fs/promises"
import path from "node:path"

const ORIGIN = (process.argv[2] || "https://www.itemmedical.com").replace(/\/$/, "")
const OUT = path.resolve("site")
const CDN = "https://framerusercontent.com"
const LOCAL = "/fuc"
// Files are referenced by absolute URL on the site's own domain, because Framer's
// scripts pass these URLs to new URL() without a base.
const SITE = new URL(ORIGIN).origin

const TEXT_EXT = /\.(mjs|js|json|css|svg|txt|html|xml)$/i

const assetUrls = new Set() // framerusercontent URLs without query string
const done = new Set()

function clean(u) {
    try {
        const url = new URL(u)
        if (url.host !== "framerusercontent.com") return null
        url.search = ""
        url.hash = ""
        return url.toString()
    } catch {
        return null
    }
}

function collectFromText(text, baseUrl) {
    const found = new Set()
    const abs = /https?:(?:\\?\/){2}framerusercontent\.com[^"'\x60\s)<>]*/g
    for (const m of text.matchAll(abs)) {
        const s = m[0].replace(/\\\//g, "/").split("\\")[0].replace(/&amp;.*$/, "")
        const u = clean(s)
        if (u && new URL(u).pathname.length > 1) found.add(u)
    }
    if (baseUrl && baseUrl.startsWith(CDN)) {
        const rel = /["'\x60](\.{1,2}\/[^"'\x60\s]+?\.(?:mjs|js|json|css|wasm|framercms))["'\x60]/g
        for (const m of text.matchAll(rel)) {
            const u = clean(new URL(m[1], baseUrl).toString())
            if (u) found.add(u)
        }
    }
    // new URL("./file", "https://framerusercontent.com/modules/.../x.js") (CMS data)
    const withBase = /new URL\(\s*["'\x60]([^"'\x60]+)["'\x60]\s*,\s*["'\x60](https:\/\/framerusercontent\.com\/[^"'\x60]+)["'\x60]/g
    for (const m of text.matchAll(withBase)) {
        const u = clean(new URL(m[1], m[2]).toString())
        if (u) found.add(u)
    }
    return found
}

function rewrite(text) {
    return text
        .replaceAll("https://framerusercontent.com/", SITE + LOCAL + "/")
        .replaceAll("https:\\/\\/framerusercontent.com\\/", SITE.replaceAll("/", "\\/") + "\\/fuc\\/")
}

// Framer's CMS asks the CDN for byte ranges with a ?range=a-b query parameter.
// Static hosting ignores the query, so this serves those ranges from the whole file.
const RANGE_SHIM = "<script>(()=>{const of=window.fetch,c={};window.fetch=function(i,o){try{const u=new URL(typeof i===\"string\"?i:(i&&i.url)||String(i),location.href);const r=u.searchParams.get(\"range\");if(r&&u.pathname.endsWith(\".framercms\")){u.search=\"\";const k=u.href;return(c[k]||(c[k]=of(k).then(x=>{if(!x.ok)throw Error(\"HTTP \"+x.status);return x.arrayBuffer()}))).then(b=>{const a=new Uint8Array(b),p=r.split(\",\").map(s=>s.split(\"-\").map(Number));let n=0;for(const[f,e]of p)n+=e-f+1;const out=new Uint8Array(n);let d=0;for(const[f,e]of p){out.set(a.subarray(f,e+1),d);d+=e-f+1}return new Response(out,{status:200})})}}catch(e){}return of.apply(this,arguments)}})()</script>"

function stripFramer(html) {
    return html
        .replace(/<head(\s[^>]*)?>/, (m) => m + RANGE_SHIM)
        // Framer analytics
        .replace(/<script[^>]*src="https:\/\/events\.framer\.com\/[^"]*"[^>]*><\/script>/g, "")
        // Editor bar loader (only meant for logged-in Framer editors)
        .replace(/<script\b[^>]*>([\s\S]*?)<\/script>/g, (tag, body) =>
            body.includes("__framer_force_showing_editorbar_since") ? "" : tag
        )
        .replace(/<link[^>]*framer\.com\/edit[^>]*>/g, "")
        // "Made in Framer" badge, if present
        .replace(/<div id="__framer-badge-container"[\s\S]*?<\/div>\s*<\/div>/g, "")
}

async function fetchWithRetry(url, opts = {}, tries = 4) {
    for (let i = 0; i < tries; i++) {
        try {
            const res = await fetch(url, opts)
            if (res.ok || res.status === 404) return res
        } catch (e) {
            if (i === tries - 1) throw e
        }
        await new Promise((r) => setTimeout(r, 1000 * (i + 1)))
    }
    return fetch(url, opts)
}

function localPathFor(url) {
    const u = new URL(url)
    return path.join(OUT, LOCAL, decodeURIComponent(u.pathname))
}

async function download(url) {
    if (done.has(url)) return []
    done.add(url)
    const res = await fetchWithRetry(url)
    if (!res.ok) {
        console.warn("  ! " + res.status + " " + url)
        return []
    }
    const file = localPathFor(url)
    await fs.mkdir(path.dirname(file), { recursive: true })
    // Decide by file extension only: binary files (images, video, .framercms CMS data)
    // must be saved byte for byte.
    if (TEXT_EXT.test(new URL(url).pathname)) {
        const text = await res.text()
        const more = collectFromText(text, url)
        await fs.writeFile(file, rewrite(text))
        return [...more]
    }
    const buf = Buffer.from(await res.arrayBuffer())
    await fs.writeFile(file, buf)
    return /\.(framercms|bin)$/i.test(url) ? [...collectFromText(buf.toString("latin1"), url)] : []
}

async function pageList() {
    const xml = await (await fetchWithRetry(ORIGIN + "/sitemap.xml")).text()
    const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]).pathname)
    if (!urls.includes("/")) urls.unshift("/")
    return urls
}

async function crawlInBrowser(paths) {
    const browser = await chromium.launch()
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
    const mobile = await browser.newContext({
        viewport: { width: 390, height: 844 },
        userAgent:
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        isMobile: true,
        hasTouch: true,
    })
    for (const c of [ctx, mobile]) {
        const page = await c.newPage()
        page.on("request", (req) => {
            const u = clean(req.url())
            if (u) assetUrls.add(u)
        })
        for (const p of paths) {
            console.log("browse " + p)
            try {
                await page.goto(ORIGIN + p, { waitUntil: "networkidle", timeout: 60000 })
                for (let y = 0; y < 30; y++) {
                    await page.mouse.wheel(0, 700)
                    await page.waitForTimeout(150)
                }
                await page.waitForTimeout(1500)
            } catch (e) {
                console.warn("  ! " + p + ": " + e.message)
            }
        }
        await page.close()
    }
    await browser.close()
}

async function main() {
    await fs.rm(OUT, { recursive: true, force: true })
    await fs.mkdir(OUT, { recursive: true })

    const paths = await pageList()
    console.log("Pages:", paths)

    await crawlInBrowser(paths)

    // Raw HTML of every page
    for (const p of paths) {
        const res = await fetchWithRetry(ORIGIN + p)
        let html = await res.text()
        collectFromText(html).forEach((u) => assetUrls.add(u))
        html = rewrite(stripFramer(html))
        const file = p === "/" ? path.join(OUT, "index.html") : path.join(OUT, p.replace(/^\//, "") + ".html")
        await fs.mkdir(path.dirname(file), { recursive: true })
        await fs.writeFile(file, html)
        console.log("page " + p + " -> " + path.relative(OUT, file))
    }

    // 404 page: send visitors to the home page
    await fs.writeFile(
        path.join(OUT, "404.html"),
        '<!doctype html><meta charset="utf-8"><title>ITEM Medical</title><meta http-equiv="refresh" content="0; url=/"><a href="/">ITEM Medical</a>\n'
    )

    // Download every asset, following references found inside downloaded files
    const queue = [...assetUrls]
    while (queue.length) {
        const batch = queue.splice(0, 16)
        const results = await Promise.all(batch.map((u) => download(u).catch((e) => (console.warn("  ! " + u + " " + e.message), []))))
        for (const list of results) for (const u of list) if (!done.has(u) && !queue.includes(u)) queue.push(u)
    }
    console.log("Downloaded " + done.size + " files")

    // Static extras
    for (const f of ["robots.txt", "sitemap.xml"]) {
        const res = await fetchWithRetry(ORIGIN + "/" + f)
        if (res.ok) await fs.writeFile(path.join(OUT, f), await res.text())
    }
    await fs.writeFile(path.join(OUT, "CNAME"), new URL(ORIGIN).host + "\n")
    await fs.writeFile(path.join(OUT, ".nojekyll"), "")
}

main().catch((e) => {
    console.error(e)
    process.exit(1)
})
// Mirrors the live Framer site (www.itemmedical.com) into ./site as a static site
// that no longer depends on Framer hosting. Runs on GitHub Actions.
//
//   node scripts/mirror.mjs [origin]
//
// 1. Reads the sitemap, opens every page in a headless browser (scrolling to the
//    bottom so lazy content loads) and records every file it requests.
// 2. Downloads the raw HTML of each page plus every framerusercontent.com file
//    (scripts, fonts, images, videos, CMS data), following imports inside scripts.
// 3. Rewrites https://framerusercontent.com/... to local /fuc/... paths and removes
//    Framer's analytics and editor scripts.

import { chromium } from "playwright"
import fs from "node:fs/promises"
import path from "node:path"

const ORIGIN = (process.argv[2] || "https://www.itemmedical.com").replace(/\/$/, "")
const OUT = path.resolve("site")
const CDN = "https://framerusercontent.com"
const LOCAL = "/fuc"
// Files are referenced by absolute URL on the site's own domain, because Framer's
// scripts pass these URLs to new URL() without a base.
const SITE = new URL(ORIGIN).origin

const TEXT_EXT = /\.(mjs|js|json|css|svg|txt|html|xml)$/i

const assetUrls = new Set() // framerusercontent URLs without query string
const done = new Set()

function clean(u) {
    try {
        const url = new URL(u)
        if (url.host !== "framerusercontent.com") return null
        url.search = ""
        url.hash = ""
        return url.toString()
    } catch {
        return null
    }
}

function collectFromText(text, baseUrl) {
    const found = new Set()
    const abs = /https?:(?:\\?\/){2}framerusercontent\.com[^"'\x60\s)<>]*/g
    for (const m of text.matchAll(abs)) {
        const s = m[0].replace(/\\\//g, "/").split("\\")[0].replace(/&amp;.*$/, "")
        const u = clean(s)
        if (u && new URL(u).pathname.length > 1) found.add(u)
    }
    if (baseUrl && baseUrl.startsWith(CDN)) {
        const rel = /["'\x60](\.{1,2}\/[^"'\x60\s]+?\.(?:mjs|js|json|css|wasm|framercms))["'\x60]/g
        for (const m of text.matchAll(rel)) {
            const u = clean(new URL(m[1], baseUrl).toString())
            if (u) found.add(u)
        }
    }
    // new URL("./file", "https://framerusercontent.com/modules/.../x.js") (CMS data)
    const withBase = /new URL\(\s*["'\x60]([^"'\x60]+)["'\x60]\s*,\s*["'\x60](https:\/\/framerusercontent\.com\/[^"'\x60]+)["'\x60]/g
    for (const m of text.matchAll(withBase)) {
        const u = clean(new URL(m[1], m[2]).toString())
        if (u) found.add(u)
    }
    return found
}

function rewrite(text) {
    return text
        .replaceAll("https://framerusercontent.com/", SITE + LOCAL + "/")
        .replaceAll("https:\\/\\/framerusercontent.com\\/", SITE.replaceAll("/", "\\/") + "\\/fuc\\/")
}

function stripFramer(html) {
    return html
        // Framer analytics
        .replace(/<script[^>]*src="https:\/\/events\.framer\.com\/[^"]*"[^>]*><\/script>/g, "")
        // Editor bar loader (only meant for logged-in Framer editors)
        .replace(/<script\b[^>]*>([\s\S]*?)<\/script>/g, (tag, body) =>
            body.includes("__framer_force_showing_editorbar_since") ? "" : tag
        )
        .replace(/<link[^>]*framer\.com\/edit[^>]*>/g, "")
        // "Made in Framer" badge, if present
        .replace(/<div id="__framer-badge-container"[\s\S]*?<\/div>\s*<\/div>/g, "")
}

async function fetchWithRetry(url, opts = {}, tries = 4) {
    for (let i = 0; i < tries; i++) {
        try {
            const res = await fetch(url, opts)
            if (res.ok || res.status === 404) return res
        } catch (e) {
            if (i === tries - 1) throw e
        }
        await new Promise((r) => setTimeout(r, 1000 * (i + 1)))
    }
    return fetch(url, opts)
}

function localPathFor(url) {
    const u = new URL(url)
    return path.join(OUT, LOCAL, decodeURIComponent(u.pathname))
}

async function download(url) {
    if (done.has(url)) return []
    done.add(url)
    const res = await fetchWithRetry(url)
    if (!res.ok) {
        console.warn("  ! " + res.status + " " + url)
        return []
    }
    const file = localPathFor(url)
    await fs.mkdir(path.dirname(file), { recursive: true })
    const type = res.headers.get("content-type") || ""
    if (TEXT_EXT.test(new URL(url).pathname) || /javascript|json|css|svg|text/.test(type)) {
        const text = await res.text()
        const more = collectFromText(text, url)
        await fs.writeFile(file, rewrite(text))
        return [...more]
    }
    await fs.writeFile(file, Buffer.from(await res.arrayBuffer()))
    return []
}

async function pageList() {
    const xml = await (await fetchWithRetry(ORIGIN + "/sitemap.xml")).text()
    const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]).pathname)
    if (!urls.includes("/")) urls.unshift("/")
    return urls
}

async function crawlInBrowser(paths) {
    const browser = await chromium.launch()
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
    const mobile = await browser.newContext({
        viewport: { width: 390, height: 844 },
        userAgent:
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        isMobile: true,
        hasTouch: true,
    })
    for (const c of [ctx, mobile]) {
        const page = await c.newPage()
        page.on("request", (req) => {
            const u = clean(req.url())
            if (u) assetUrls.add(u)
        })
        for (const p of paths) {
            console.log("browse " + p)
            try {
                await page.goto(ORIGIN + p, { waitUntil: "networkidle", timeout: 60000 })
                for (let y = 0; y < 30; y++) {
                    await page.mouse.wheel(0, 700)
                    await page.waitForTimeout(150)
                }
                await page.waitForTimeout(1500)
            } catch (e) {
                console.warn("  ! " + p + ": " + e.message)
            }
        }
        await page.close()
    }
    await browser.close()
}

async function main() {
    await fs.rm(OUT, { recursive: true, force: true })
    await fs.mkdir(OUT, { recursive: true })

    const paths = await pageList()
    console.log("Pages:", paths)

    await crawlInBrowser(paths)

    // Raw HTML of every page
    for (const p of paths) {
        const res = await fetchWithRetry(ORIGIN + p)
        let html = await res.text()
        collectFromText(html).forEach((u) => assetUrls.add(u))
        html = rewrite(stripFramer(html))
        const file = p === "/" ? path.join(OUT, "index.html") : path.join(OUT, p.replace(/^\//, "") + ".html")
        await fs.mkdir(path.dirname(file), { recursive: true })
        await fs.writeFile(file, html)
        console.log("page " + p + " -> " + path.relative(OUT, file))
    }

    // 404 page
    {
        const res = await fetchWithRetry(ORIGIN + "/__missing-page-" + Date.now())
        const html = await res.text()
        collectFromText(html).forEach((u) => assetUrls.add(u))
        await fs.writeFile(path.join(OUT, "404.html"), rewrite(stripFramer(html)))
    }

    // Download every asset, following references found inside downloaded files
    const queue = [...assetUrls]
    while (queue.length) {
        const batch = queue.splice(0, 16)
        const results = await Promise.all(batch.map((u) => download(u).catch((e) => (console.warn("  ! " + u + " " + e.message), []))))
        for (const list of results) for (const u of list) if (!done.has(u) && !queue.includes(u)) queue.push(u)
    }
    console.log("Downloaded " + done.size + " files")

    // Static extras
    for (const f of ["robots.txt", "sitemap.xml"]) {
        const res = await fetchWithRetry(ORIGIN + "/" + f)
        if (res.ok) await fs.writeFile(path.join(OUT, f), await res.text())
    }
    await fs.writeFile(path.join(OUT, "CNAME"), new URL(ORIGIN).host + "\n")
    await fs.writeFile(path.join(OUT, ".nojekyll"), "")
}

main().catch((e) => {
    console.error(e)
    process.exit(1)
})
