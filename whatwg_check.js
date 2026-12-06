// Reads JSON lines {i, a, b} (original, attacked) from stdin; parses both with the
// WHATWG URL Standard parser (Node's global URL), prefixing http:// when no scheme.
// Emits {i, ok_a, ok_b, host_a, host_b, href_a, href_b}.
const rl = require('readline').createInterface({ input: process.stdin });
const pre = s => (/^[A-Za-z][A-Za-z0-9+.-]*:\/\//.test(s) ? s : 'http://' + s);
const parse = s => { try { const u = new URL(pre(s)); return [true, u.hostname, u.href]; } catch (e) { return [false, null, null]; } };
rl.on('line', l => {
  const r = JSON.parse(l); const [oa, ha, fa] = parse(r.a); const [ob, hb, fb] = parse(r.b);
  process.stdout.write(JSON.stringify({ i: r.i, ok_a: oa, ok_b: ob, host_a: ha, host_b: hb, href_a: fa, href_b: fb }) + '\n');
});
