#!/usr/bin/env node
// WCAG 2.x contrast checker.
// Usage: node contrast.mjs <foreground> <background> [<foreground> <background> ...]
// Colors: #rgb, #rrggbb, or #rrggbbaa (alpha is composited over the background).

function parse(hex) {
  let h = hex.trim().replace(/^#/, "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  if (!/^[0-9a-f]{6}([0-9a-f]{2})?$/i.test(h)) throw new Error(`bad color: ${hex}`);
  const n = (i) => parseInt(h.slice(i, i + 2), 16);
  return { r: n(0), g: n(2), b: n(4), a: h.length === 8 ? n(6) / 255 : 1 };
}

function over(fg, bg) {
  const mix = (f, b) => Math.round(f * fg.a + b * (1 - fg.a));
  return { r: mix(fg.r, bg.r), g: mix(fg.g, bg.g), b: mix(fg.b, bg.b), a: 1 };
}

function luminance({ r, g, b }) {
  const lin = (c) => {
    const s = c / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

function ratio(fgHex, bgHex) {
  const bg = parse(bgHex);
  const fg = over(parse(fgHex), bg);
  const [hi, lo] = [luminance(fg), luminance(bg)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const args = process.argv.slice(2);
if (args.length < 2 || args.length % 2) {
  console.error("usage: node contrast.mjs <fg> <bg> [<fg> <bg> ...]");
  process.exit(2);
}

let failed = false;
for (let i = 0; i < args.length; i += 2) {
  const r = ratio(args[i], args[i + 1]);
  const body = r >= 4.5;
  const large = r >= 3;
  if (!body) failed = true;
  console.log(
    `${args[i]} on ${args[i + 1]}: ${r.toFixed(2)}:1  ` +
      `body ${body ? "PASS" : "FAIL"}  large/UI ${large ? "PASS" : "FAIL"}`
  );
}
process.exit(failed ? 1 : 0);
