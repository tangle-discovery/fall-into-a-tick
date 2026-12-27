"""Single stroke capitals as a pantograph engraver cuts them: one round cutter runs along each line, so every end is round and every line is equally wide.

    words("JEWELS 17", .93)            # shapely shape, capitals .93 high standing on y = 0, first letter at x = 0, stroke .15 * h
    run("JEWELS", .93)                 # the same letter by letter: [(letter, middle x, shape about x = 0), ...], to set words on a curve

Drawn by hand for this watch, after the wide round capitals on old bridges: O nearly a circle, E F L two thirds as wide as high, S with an upright back.
Letters are spaced by eye, that is by the open area between them, not by a fixed step. Known: A-Z 0-9 space . , - + / ' : and " or the double prime. Lower case is read as capitals.
"""
import functools, math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

STROKE = .15                    # of the height: .14 mm on letters .93 high, as measured on a 6498
AIR = .30                       # open space between two letters, mean over the height, in heights


def _arc(cx, cy, rx, ry, a0, a1):
    n = max(3, int(abs(a1 - a0) / 9)); t = np.radians(np.linspace(a0, a1, n + 1)); return list(zip(cx + rx * np.cos(t), cy + ry * np.sin(t)))
def _bez(*p):
    p = np.array(p, float); t = np.linspace(0, 1, 13)[:, None]; return [tuple(q) for q in (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]]


def _glyphs():
    """Middle line of the cutter. y from 0 to 1, x from 0. O is .5 round points a little past both lines, as good lettering does."""
    o = .012; T, B = 1 + o, -o; H = .5 + o
    O = _arc(.47, .5, .47, H, 90, 450)
    G = {
        "A": [[(0, 0), (.41, 1), (.82, 0)], [(.135, .33), (.685, .33)]],
        "B": [[(0, 0), (0, 1), (.36, 1)] + _arc(.36, .765, .235, .235, 90, -90) + [(0, .53)], [(.36, .53)] + _arc(.38, .265, .265, .265, 90, -90) + [(0, 0)]],
        "C": [_arc(.47, .5, .47, H, 47, 313)],
        "D": [[(0, 0), (0, 1), (.30, 1)] + _arc(.30, .5, .49, .5, 90, -90) + [(0, 0)]],
        "E": [[(.60, 1), (0, 1), (0, 0), (.62, 0)], [(0, .515), (.50, .515)]],
        "F": [[(.60, 1), (0, 1), (0, 0)], [(0, .50), (.49, .50)]],
        "G": [_arc(.47, .5, .47, H, 47, 330) + [(.877, .44), (.53, .44)]],
        "H": [[(0, 0), (0, 1)], [(.74, 0), (.74, 1)], [(0, .515), (.74, .515)]],
        "I": [[(0, 0), (0, 1)]],
        "J": [[(.44, 1), (.44, .255)] + _arc(.22, .255, .22, .255 + o, 0, -160)],
        "K": [[(0, 0), (0, 1)], [(.64, 1), (0, .36)], [(.235, .595), (.68, 0)]],
        "L": [[(0, 1), (0, 0), (.58, 0)]],
        "M": [[(0, 0), (.07, 1), (.46, .13), (.85, 1), (.92, 0)]],
        "N": [[(0, 0), (0, 1), (.74, 0), (.74, 1)]],
        "O": [O],
        "P": [[(0, 0), (0, 1), (.35, 1)] + _arc(.35, .725, .275, .275, 90, -90) + [(0, .45)]],
        "Q": [O, [(.58, .26), (.90, -.07)]],
        "R": [[(0, 0), (0, 1), (.35, 1)] + _arc(.35, .735, .265, .265, 90, -90) + [(0, .47)], [(.33, .47), (.66, 0)]],
        "S": [_arc(.31, .745, .255, .255 + o, 32, 90) + _bez((.31, T), (.14, T), (.045, .90), (.045, .765)) + _bez((.045, .765), (.045, .43), (.61, .60), (.61, .26)) + _bez((.61, .26), (.61, .09), (.48, B), (.315, B)) + _arc(.315, .27, .30, .27 + o, 270, 208)],
        "T": [[(0, 1), (.74, 1)], [(.37, 1), (.37, 0)]],
        "U": [[(0, 1), (0, .35)] + _arc(.355, .35, .355, .35 + o, 180, 360) + [(.71, 1)]],
        "V": [[(0, 1), (.40, 0), (.80, 1)]],
        "W": [[(0, 1), (.28, 0), (.56, .90), (.84, 0), (1.12, 1)]],
        "X": [[(0, 0), (.72, 1)], [(.03, 1), (.75, 0)]],
        "Y": [[(0, 1), (.385, .47), (.77, 1)], [(.385, .47), (.385, 0)]],
        "Z": [[(.03, 1), (.67, 1), (0, 0), (.70, 0)]],
        "0": [_arc(.32, .5, .32, H, 90, 450)],
        "1": [[(0, .80), (.24, 1), (.24, 0)]],
        "2": [_arc(.305, .705, .285, .295 + o, 165, 0) + _bez((.59, .705), (.59, .46), (.19, .26), (0, 0)) + [(.62, 0)]],
        "3": [_arc(.285, .755, .245, .245 + o, 150, -90) + [(.22, .51)], [(.285, .51)] + _arc(.29, .25, .29, .26, 90, 0) + _arc(.29, .25, .29, .25 + o, 0, -152)],
        "4": [[(.48, 0), (.48, 1), (0, .27), (.66, .27)]],
        "5": [[(.55, 1), (.09, 1), (.045, .535)] + _arc(.285, .32, .315, .32 + o, 130, -148)],
        "6": [_arc(.31, .315, .31, .315 + o, 90, 450), _bez((.49, 1), (.22, .88), (0, .62), (0, .315))],
        "7": [[(0, 1), (.62, 1), (.20, 0)]],
        "8": [_arc(.305, .755, .235, .245 + o, -90, 270), _arc(.305, .255, .305, .255 + o, 90, 450)],
        "9": [[(.62 - x, 1 - y) for x, y in _arc(.31, .315, .31, .315 + o, 90, 450)], [(.62 - x, 1 - y) for x, y in _bez((.49, 1), (.22, .88), (0, .62), (0, .315))]],
        ".": [_arc(.02, .02, .02, .02, 0, 360)], ",": [[(.04, .02), (.05, -.04), (0, -.17)]], ":": [_arc(.02, .16, .02, .02, 0, 360), _arc(.02, .68, .02, .02, 0, 360)], "-": [[(0, .46), (.36, .46)]], "+": [[(0, .46), (.56, .46)], [(.28, .18), (.28, .74)]],
        "/": [[(0, -.08), (.44, 1.08)]], "'": [[(.05, 1.02), (0, .74)]], '"': [[(.05, 1.02), (0, .74)], [(.25, 1.02), (.20, .74)]],
    }
    G["\u2033"] = G['"']; G["\u2032"] = G["\u2019"] = G["'"]; G["\u2013"] = G["\u2212"] = G["-"]; return G
GLYPHS = _glyphs()


@functools.lru_cache(None)
def _cut(c, k):
    """One letter for h = 1, k = stroke / h, ink starting at x = 0, with the free depth on its left and right at 24 heights."""
    m = 1 - k; q = unary_union([LineString([(x * m, k / 2 + y * m) for x, y in p]).buffer(k / 2, quad_segs=8) for p in GLYPHS[c]]); q = affinity.translate(q, -q.bounds[0], 0); x1 = q.bounds[2]; L = []; R = []
    for y in np.linspace(.04, .96, 24):
        b = q.intersection(box(-1, y - .02, 3, y + .02)); L.append(b.bounds[0] if not b.is_empty else 9); R.append(x1 - b.bounds[2] if not b.is_empty else 9)
    return q, x1, np.array(L), np.array(R)


def _gap(a, b, k):
    """How far b starts behind the end of a, so that the open area between them is the same for every pair and the metal between two cuts never gets thinner than .13."""
    r, l = _cut(a, k)[3], _cut(b, k)[2]; cap = .34; f = lambda d: np.minimum(np.minimum(r, .30) + np.minimum(l, .30) + d, cap + d).mean(); d = AIR - f(0)
    near = min(r[max(0, i - 3):i + 4].min() + l[i] for i in range(24)); return max(d, .13 - near)


def run(text, h, stroke=None, air=0.):
    """[(letter, middle x, shape with its middle at x = 0), ...]; air opens the spacing, in heights."""
    k = min(.4, (stroke or STROKE * h) / h); x = 0.; out = []; last = None; text = text if all(c in GLYPHS or c == " " for c in text) else text.upper()
    for c in text:
        if c == " ": x += .34 + air; continue
        if c not in GLYPHS: raise ValueError(f"no letter {c!r} on this pantograph")
        q, w, _, _ = _cut(c, k)
        if last: x += _gap(last, c, k) + air
        out.append((c, (x + w / 2) * h, affinity.scale(affinity.translate(q, -w / 2, 0), h, h, origin=(0, 0)))); x += w; last = c
    return out


def words(text, h, stroke=None, air=0.):
    """The whole line as one flat shape."""
    return unary_union([affinity.translate(q, x, 0) for c, x, q in run(text, h, stroke, air)]) if text.strip() else Polygon()
