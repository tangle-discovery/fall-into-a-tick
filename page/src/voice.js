// Every part has something to say (crew/voice, by two old hands). Touch it, and the paper prints one sentence; touch it again: the next.
// The small line under it names the source, and its last word says how it is known.
import VOICES from '#voices';

const ours = s => /(^|\s)(crew|build|analysis|engine|page|render|validation|cad|tests)\/|\.(json|jsonl|ya?ml|md|py|m?js)\b/.test(s);
export const sourceLine = v => { const s = (v.src || '').split(/;\s*/).filter(q => q && !ours(q)).join('; '), t = v.tag === 'guess' ? 'guessed' : v.tag; return s ? `${s}. ${t[0].toUpperCase() + t.slice(1)}` : t; };
export const plain = kind => kind.replace(/_(\d+)$/, '').replace(/_/g, ' ');
export function createVoice({ say }) {
  const at = new Map(), said = [];
  return { said, has: k => !!VOICES[k]?.length, speak(kind) { const l = VOICES[kind]; if (!l?.length) return null; const i = at.get(kind) || 0, v = l[i % l.length]; at.set(kind, i + 1); say(v.say, sourceLine(v)); if (!said.includes(v)) said.push(v); return v; } };
}
