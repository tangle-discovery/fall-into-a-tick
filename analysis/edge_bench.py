"""What a timing machine could settle (edge.md, the box at its top). Run: python analysis/edge_bench.py, a second; writes build/edge_bench.json
Reads the computed watches of runs C and E as if they were readings on a bench: eight hanging directions, several swings, a heavy spot nobody knows. The difference between
opposite positions is fitted with three known curves: a heavy spot J1(A)/A, the collet's share (2/3) J0(A) + J1(A)/A, and the stud's share, the same at every swing.
The question: does the stud's share come back, although the escapement was running and the fit is told nothing about it? And how well must one read?
"""
import json, pathlib
import numpy as np
B = pathlib.Path(__file__).resolve().parent.parent / 'build'
D, t = np.pi / 180, np.pi * (np.arange(64) + 0.5) / 64
J = lambda n, x: np.cos(n * t - np.outer(x, np.sin(t))).mean(1)
def curves(A):
    x = np.asarray(A, float) * D
    return np.stack([J(1, x) / x / 0.2, 2 / 3 * J(0, x) + J(1, x) / x, np.ones(len(x))], 1)      # the first is in units of what it does near 150
def fit(read, swings):
    """read[(direction, swing)] in s/day -> the three shares as vectors, and how far one reading's error of 1 s/day moves each"""
    dirs = sorted({d for d, _ in read}); half = [d for d in dirs if d < 180]
    M, y = [], []
    for A in swings:
        f = curves([A])[0]
        for d in half:
            M.append(np.r_[f * np.cos(d * D), f * np.sin(d * D)]); y.append((read[d, A] - read[d + 180, A]) / 2)
    M, y = np.array(M), np.array(y)
    q, *_ = np.linalg.lstsq(M, y, rcond=None)
    err = np.sqrt(np.diag(np.linalg.inv(M.T @ M)) / 2)
    turn = {A: float(abs(np.angle(complex(q[1], q[4]) * curves([A])[0][1] / complex(q[2], q[5]))) / D) for A in swings}      # angle between the collet's pull and the stud's
    return dict(stud=float(np.hypot(q[2], q[5])), angle_collet_to_stud=turn, stud_error_per_1_s=float(err[2]), spot=float(np.hypot(q[0], q[3])), collet=float(np.hypot(q[1], q[4])), left=float(np.sqrt(np.mean((M @ q - y) ** 2))))
out, c, e = {'src': 'computed', 'about': 'python analysis/edge_bench.py'}, json.load(open(B / 'edge_c.json')), json.load(open(B / 'edge_e.json'))
sw = [A for A in c['swings'] if A >= 160]
for k in c['cases']:
    out['run C, ' + k] = fit({(r['d'], r['A']): r['rate'] for r in c['rows'] if r['id'] == k}, sw)
for k in dict.fromkeys(r['id'] for r in e['runs']):
    for i, n in enumerate(('no spot', 'spot at the jewel')):
        out['run E, %s, %s' % (k, n)] = fit({(r['dir'], q['A']): q['rate'] + (q['spot'][0] if i else 0) for r in e['runs'] if r['id'] == k and r['dir'] != 'lying' for q in r['rows']}, [150, 200, 250, 300])
real = [150, 180, 210, 240, 270]                                                    # what a hanging watch passes through on its way down: 278 fully wound
b = {A: curves([A])[0] for A in real}; M = np.array([b[A] for A in real for _ in range(4)])                                # one direction of the vector at a time: four pairs give it twice over
out['bench'] = dict(swings=real, readings=8 * len(real), stud_error_per_1_s=float(np.sqrt(np.linalg.inv(M.T @ M / 2)[2, 2] / 2)))
print('share of the stud, s/day: opposite positions differ by twice this, at every swing')
for k, v in out.items():
    if k.startswith('run'): print('  %-42s stud %.2f, give or take %.2f for each 1 s/day of a reading; heavy spot %.1f, collet %.1f, left over %.2f' % (k, v['stud'], v['stud_error_per_1_s'], v['spot'], v['collet'], v['left']))
print('on a bench: eight directions at %s, %d readings; the share of the stud comes back to %.2f for each 1 s/day of a reading' % (real, out['bench']['readings'], out['bench']['stud_error_per_1_s']))
(B / 'edge_bench.json').write_text(json.dumps(out, indent=1) + '\n')
