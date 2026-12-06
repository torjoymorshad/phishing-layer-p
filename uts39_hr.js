// uts39_hr.js -- restriction level of a label following UTS #39 Section 5.1 (resolved script set, with
// Script_Extensions and the Han/Japanese/Korean augmentation) and Section 5.2 (Highly Restrictive), using the
// Script_Extensions property of the ICU bundled with Node.js. Identifier profiles (Section 3) are NOT applied:
// IdentifierStatus.txt is not part of this runtime. Mixed-number detection (Section 5.3) is done in Python.
// stdin: JSON array of labels; stdout: JSON array of {level, scripts}
const fs = require('fs');
const names = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));   // script property value names
const RX = [];
for (const n of names) { try { RX.push([n, new RegExp(`\\p{scx=${n}}`, 'u')]); } catch (e) { } }
const CACHE = new Map();
function scx(ch) {
  if (CACHE.has(ch)) return CACHE.get(ch);
  const s = new Set(RX.filter(([n, r]) => r.test(ch)).map(([n]) => n));
  CACHE.set(ch, s); return s;
}
const AUG = { Han: ['Hanb', 'Jpan', 'Kore'], Hiragana: ['Jpan'], Katakana: ['Jpan'], Hangul: ['Kore'], Bopomofo: ['Hanb'] };
function augmented(s) {
  if (s.has('Common') || s.has('Inherited')) return null;          // null = all scripts
  const o = new Set(s); for (const k of s) for (const a of (AUG[k] || [])) o.add(a); return o;
}
const HR = [['Latin', 'Han', 'Hiragana', 'Katakana', 'Jpan'], ['Latin', 'Han', 'Bopomofo', 'Hanb'], ['Latin', 'Han', 'Hangul', 'Kore']].map(x => new Set(x));
function level(label) {
  const chars = [...label];
  if (chars.every(c => c.codePointAt(0) < 128)) return { level: 'ascii_only', scripts: [] };
  let resolved = null; const used = new Set();
  const sets = chars.map(c => augmented(scx(c)));
  for (const s of sets) {
    if (s === null) continue;
    for (const k of s) if (!['Jpan', 'Kore', 'Hanb'].includes(k)) used.add(k);
    resolved = resolved === null ? new Set(s) : new Set([...resolved].filter(x => s.has(x)));
  }
  if (resolved === null || resolved.size > 0) return { level: 'single_script', scripts: [...used] };
  for (const H of HR) if (sets.every(s => s === null || [...s].some(x => H.has(x)))) return { level: 'highly_restrictive', scripts: [...used] };
  return { level: 'moderately_restrictive_or_less', scripts: [...used] };
}
const labels = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(labels.map(level)));
