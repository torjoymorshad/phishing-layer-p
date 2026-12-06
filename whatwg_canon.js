// Browser-canonicalization baseline: reads JSON lines {i, u}; returns the URL as a browser
// would serialise it under the WHATWG URL Standard (Node's global URL): host lower-casing,
// IDNA/UTS #46 processing (incl. removal of ignored code points such as U+200B), IPv4
// number-form canonicalisation, host percent-decoding, path dot-segment removal.
// Scheme-less inputs are parsed with a temporary http:// prefix that is removed again.
// Unparseable inputs are returned unchanged (ok=false). Emits {i, ok, c}.
const rl = require('readline').createInterface({ input: process.stdin });
const HAS = /^[A-Za-z][A-Za-z0-9+.-]*:\/\//;
rl.on('line', l => {
  const r = JSON.parse(l); const had = HAS.test(r.u);
  let ok = true, c = r.u;
  try { c = new URL(had ? r.u : 'http://' + r.u).href; if (!had) c = c.replace(/^http:\/\//, ''); }
  catch (e) { ok = false; c = r.u; }
  process.stdout.write(JSON.stringify({ i: r.i, ok, c }) + '\n');
});
