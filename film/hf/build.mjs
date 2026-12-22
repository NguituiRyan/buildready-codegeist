// Assembles compositions/<id>.html from src/<id>.html (style, markup, script) + the shared kit, and index.html from src/film.json.
// Run: node film/hf/build.mjs
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const H = path.dirname(fileURLToPath(import.meta.url)), rd = f => fs.readFileSync(path.join(H, f), "utf8");
const css = rd("src/kit.css"), kit = rd("src/kit.js"), film = JSON.parse(rd("src/film.json")), DUR = 114.4;
const cur = `<svg class="cursor" viewBox="0 0 46 62"><path d="M3 2 L3 47 L14 37 L21.500 55 L30 51.500 L22.500 34 L38 34 Z" fill="#111" stroke="#fff" stroke-width="3.500" stroke-linejoin="round"/></svg>`;
const tracks = n => { const f = path.join(H, "assets/3d", n + "-track.json"); return fs.existsSync(f) ? fs.readFileSync(f, "utf8") : "null"; };
for (const s of film.scenes) {
  let h = rd(`src/${s.id}.html`);
  const part = t => (h.match(new RegExp(`<${t}>([\\s\\S]*?)</${t}>`)) || [, ""])[1];
  const style = part("style"), script = part("script").replace(/__TRACK_(\w+)__/g, (_, n) => tracks(n));
  const body = h.replace(/<style>[\s\S]*?<\/style>/, "").replace(/<script>[\s\S]*?<\/script>/, "").trim()
    .replace(/<lens id="([\w-]+)">/g, (_, i) => `<svg width="0" height="0" style="position:absolute"><filter id="${s.id}-${i}-f" x="0" y="0" width="1920" height="1080" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="0 0"/></filter></svg><div class="lens" id="${i}">`).replace(/<\/lens>/g, "</div>")
    .replace(/<ground( flip)?\/>/g, (_, f) => `<div class="ground"><div class="vg" id="gnd"><div class="vg"${f ? ' style="transform:scaleX(-1)"' : ""}><img class="pl" id="plate" src="assets/plates/board.jpg" alt=""></div></div><img class="vg" src="assets/vignette.png" alt=""></div>`)
    .replace(/<clip name="(\w+)" dur="([\d.]+)"\/>/g, (_, n, d) => `<div class="push" id="push"><video id="vid" class="clip" muted playsinline data-start="0" data-duration="${d}" data-track-index="0" src="assets/3d/${n}.mp4"></video></div><img class="vg" src="assets/vignette.png" alt="">`)
    .replace(/<cursor id="([\w-]+)"\/>/g, (_, i) => cur.replace("<svg", `<svg id="${i}"`)).replace(/\bid="(?!u\d|s\d)([\w-]+)"/g, `id="${s.id}-$1"`);
  fs.writeFileSync(path.join(H, "compositions", s.id + ".html"), `<template>
<style>
${css}${style.trim()}
</style>
<div id="root" data-composition-id="${s.id}" data-start="0" data-duration="${s.dur}" data-width="1920" data-height="1080">
${body}
</div>
<script>
(() => {
const P = "${s.id}", DUR = ${s.dur}, AT = ${s.start}, T = abs => +(abs - AT).toFixed(4);
${kit}
${script.trim()}
if ($("plate")) tl.fromTo($("plate"), { scale: 1 }, { scale: 1.05, duration: DUR, ease: "none" }, 0);
window.__timelines = window.__timelines || {}; window.__timelines["${s.id}"] = tl;
})();
</script>
</template>
`);
}
const hosts = film.scenes.map((s, i) => `<div id="${s.id}" data-composition-id="${s.id}" data-composition-src="compositions/${s.id}.html" data-start="${s.start}" data-duration="${s.dur}" data-track-index="${1 + i % 2}" data-track-kind="graphics" data-width="1920" data-height="1080" style="z-index:${s.z}"></div>`).join("\n");
fs.writeFileSync(path.join(H, "index.html"), `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>BuildReady launch film</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>body{margin:0;background:#0A1A14}#root{position:relative;width:1920px;height:1080px;overflow:hidden;background:#0A1A14}
#finish{position:absolute;inset:0;z-index:90;pointer-events:none;overflow:hidden}
#grain{position:absolute;left:-512px;top:-512px;width:2944px;height:2104px;background:url("assets/grain.png")}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="${DUR}" data-width="1920" data-height="1080" data-fps="30">
${hosts}
<div id="finish"><div id="grain" data-layout-ignore></div></div>
</div>
<script>
const tl = gsap.timeline({ paused: true }), G = document.getElementById("grain");
let f = 0; const grain = { get f() { return f }, set f(v) { f = v; const k = Math.floor((v + .01) / 2), h = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return Math.floor((s - Math.floor(s)) * 512) }; G.style.transform = "translate(" + h(k) + "px," + h(k + 9000) + "px)" } };
tl.fromTo(grain, { f: 0 }, { f: ${DUR * 30}, duration: ${DUR}, ease: "none" }, 0);
window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl;
</script></body></html>
`);
console.log("built", film.scenes.map(s => s.id).join(" "));
