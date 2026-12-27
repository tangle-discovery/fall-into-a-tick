// The record: pull the strip up and it comes out as a long sheet with the evidence printed on it. The text is evidence.json, written
// by other hands; this file only sets it.
const h = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;'), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export function printRoll({ setLift, machine: m, tape, roll, evidence, onFirst }) {
  roll.innerHTML = (evidence.roll || []).map(b => `<h2>${h(b.title)}</h2>` + (b.text || []).map(t => `<p>${h(t)}</p>`).join('')).join('') + rows(evidence);
  let y0 = null, x0 = 0, side = false, open = false, moved = 0; const full = () => innerHeight - tape.clientHeight - parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--bar'));
  m.addEventListener('pointerdown', e => { if (e.target.closest?.('#roll')) return; onFirst(); y0 = e.clientY; x0 = e.clientX; side = false; moved = 0; m.classList.add('moving'); m.style.transition = 'none'; m.setPointerCapture(e.pointerId); });
  m.addEventListener('pointermove', e => { if (y0 == null) return; const d = y0 - e.clientY, dx = e.clientX - x0; if (!open && !side && moved < 8 && Math.abs(dx) > 8 && Math.abs(dx) > 1.5 * Math.abs(d)) { side = true; m.style.transform = ''; } if (side) { setLift(dx); x0 = e.clientX; moved = 99; return; } moved = Math.max(moved, Math.abs(d)); m.style.transform = `translateY(${-clamp((open ? full() : 0) + d, 0, full())}px)`; });
  const end = e => { if (y0 == null) return; const d = side ? 0 : y0 - e.clientY; y0 = null; m.style.transition = ''; m.style.transform = ''; open = moved < 6 ? !open : open ? d > -60 : d > 60; m.classList.toggle('pulled', open); setTimeout(() => m.classList.remove('moving'), 520); };
  m.addEventListener('pointerup', end); m.addEventListener('pointercancel', end);
  addEventListener('keydown', e => { if (e.key === 'Escape' && open) { open = false; m.classList.remove('pulled'); } });
}
// one line of the record: two strokes on one ruled scale, so the distance between them is the verdict
const num = x => Array.isArray(x) ? `${x[0]} to ${x[1]}` : typeof x === 'number' ? String(x).replace('-', '\u2212') : h(x);
function rows(ev) {
  const one = r => { const v = [r.model, r.measured].flat().filter(x => typeof x === 'number'), e = r.error || 0, lo0 = Math.min(...v) - e, hi0 = Math.max(...v) + e, pad = Math.max((hi0 - lo0) * .45, Math.abs(hi0) * .02, 1e-9), lo = lo0 - pad, X = x => ((x - lo) / (hi0 + pad - lo) * 100).toFixed(2), mid = x => Array.isArray(x) ? (x[0] + x[1]) / 2 : x;
    const scale = v.length < 2 ? '' : `<svg class="rule" viewBox="0 0 100 9" preserveAspectRatio="none" aria-hidden="true"><path d="M0 8.5H100M0 6.5V8.5M10 7.2V8.5M20 7.2V8.5M30 7.2V8.5M40 7.2V8.5M50 6.5V8.5M60 7.2V8.5M70 7.2V8.5M80 7.2V8.5M90 7.2V8.5M100 6.5V8.5"/>${e ? `<path class="err" d="M${X(mid(r.measured) - e)} 4H${X(mid(r.measured) + e)}"/>` : ''}<path class="mea" d="M${X(mid(r.measured))} 1V7"/><path class="mod" d="M${X(mid(r.model))} 1V7"/></svg>`;
    return `<article id="ev-${h(r.id)}"><h3><span>${h(r.title)}</span><span>${h(r.tuned ? 'fitted, proves nothing' : r.verdict)}</span></h3><p class="two"><span>model ${num(r.model)} ${h(r.unit)}</span><span>${h(r.kind === 'published' ? 'published' : 'measured')} ${r.limit ? h(r.limit) + ' ' : ''}${num(r.measured)}${r.error ? ' \u00b1 ' + r.error : ''} ${h(r.unit)}</span></p>${scale}<p>${h(r.text)}</p><p class="src">${h(r.source)}${r.link ? `<br>${h(r.link)}` : ''}</p></article>`; };
  const t = ev.total, sum = t ? `<p class="sum">${t.hits} hits${t.narrow_hits != null ? `, ${t.narrow_hits} of them through a narrow door` : ''}; ${t.misses} misses; ${t.not_fair} not a fair test.</p>` : '';
  return sum + (ev.prediction ? `<h2>Said before it was run</h2><p>${h(ev.prediction.text)}</p><p>${h(ev.prediction.result)}</p>` : '') + (ev.rows || []).map(one).join('');
}
