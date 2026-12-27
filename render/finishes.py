"""Every finish of the watch as plain Cycles nodes, by name, in millimetres (1 Blender unit = 1 mm). No OSL and no pictures, so it runs on a graphics card too.
The grain is real slope, not paint: a finish is a pattern of grooves that turns the surface normal by a few hundredths, and the light does the rest.
Two attributes come with every mesh: `home`, where the point is in the assembled watch (stripes and perlage run on from part to part, and stay on the part in the exploded view),
and `own`, the same measured from the part's own axis (circular grain, sunray). Groove widths and depths are read off photographs or assumed; no profile was measured."""
import math
import bpy


class S:
    """A socket that can be added and multiplied."""
    def __init__(s, g, k): s.g, s.k = g, k
    def __add__(s, o): return s.g.m("ADD", s, o)
    __radd__ = __add__
    def __sub__(s, o): return s.g.m("SUBTRACT", s, o)
    def __rsub__(s, o): return s.g.m("SUBTRACT", o, s)
    def __mul__(s, o): return s.g.m("MULTIPLY", s, o)
    __rmul__ = __mul__
    def __truediv__(s, o): return s.g.m("DIVIDE", s, o)
    def __rtruediv__(s, o): return s.g.m("DIVIDE", o, s)
    def __neg__(s): return s * -1.0


class G:
    """Builds nodes from sums."""
    def __init__(g, name):
        g.mat = bpy.data.materials.new(name); g.mat.use_nodes = True; g.t = g.mat.node_tree; g.t.nodes.clear(); g.out = g.n("ShaderNodeOutputMaterial")
    def n(g, kind, **k):
        o = g.t.nodes.new(kind)
        for a, b in k.items(): setattr(o, a, b)
        return o
    def put(g, sock, v):
        if isinstance(v, S): g.t.links.new(v.k, sock)
        elif v is not None: sock.default_value = v
    def m(g, op, *a):
        o = g.n("ShaderNodeMath", operation=op)
        for i, v in enumerate(a): g.put(o.inputs[i], v)
        return S(g, o.outputs[0])
    def step(g, a, b, x):      # smooth step, a may be larger than b
        o = g.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); lo, hi, u, v = (a, b, 0.0, 1.0) if a < b else (b, a, 1.0, 0.0)
        for k, w in (("Value", x), ("From Min", lo), ("From Max", hi), ("To Min", u), ("To Max", v)): g.put(o.inputs[k], w)
        return S(g, o.outputs[0])
    def mix(g, f, a, b): return a + (b - a) * f
    def vec(g, x=0.0, y=0.0, z=0.0):
        o = g.n("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)): g.put(o.inputs[i], v)
        return S(g, o.outputs[0])
    def xyz(g, v): o = g.n("ShaderNodeSeparateXYZ"); g.put(o.inputs[0], v); return [S(g, k) for k in o.outputs]
    def v(g, op, *a):
        o = g.n("ShaderNodeVectorMath", operation=op); j = 0
        for v in a:
            if op == "SCALE" and j == 1: g.put(o.inputs["Scale"], v)
            else: g.put(o.inputs[j], v)
            j += 1
        return S(g, o.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"])
    def attr(g, name): o = g.n("ShaderNodeAttribute", attribute_name=name); return S(g, o.outputs["Vector"])
    def noise(g, p, detail=2.0, rough=.6):      # about -1 to 1
        o = g.n("ShaderNodeTexNoise", noise_dimensions="3D"); g.put(o.inputs["Vector"], p); g.put(o.inputs["Scale"], 1.0); g.put(o.inputs["Detail"], detail); g.put(o.inputs["Roughness"], rough); return S(g, o.outputs[0]) * 3.0 - 1.5
    def rnd(g, x, y, z=0.0): o = g.n("ShaderNodeTexWhiteNoise", noise_dimensions="3D"); g.put(o.inputs["Vector"], g.vec(x, y, z)); return S(g, o.outputs["Value"])
    def base(g, r=.012):      # no edge of a real part is sharper than this
        o = g.n("ShaderNodeBevel", samples=6); g.put(o.inputs["Radius"], r); return S(g, o.outputs[0])
    def color(g, f, a, b):
        o = g.n("ShaderNodeMix", data_type="RGBA"); g.put(o.inputs[0], f); g.put(o.inputs[6], a if isinstance(a, S) else (*a, 1.0)); g.put(o.inputs[7], b if isinstance(b, S) else (*b, 1.0)); return S(g, o.outputs[2])
    def done(g, shader, volume=None):
        g.t.links.new(shader, g.out.inputs["Surface"])
        if volume: g.t.links.new(volume, g.out.inputs["Volume"])
        return g.mat


# Colour of the bare metals at normal light, linear sRGB. Measured optical data folded to three numbers (steel from iron, brass Cu70Zn30, gold); nickel plate from nickel.
NICKEL, STEEL, GOLD, BRASS = (.66, .61, .53), (.56, .555, .55), (1.0, .72, .33), (.89, .70, .37)
GLUCYDUR = (.93, .71, .43)      # a beryllium bronze: assumed between brass and copper, from photographs


def metal(g, f0, rough, normal, across=None, aniso=0.0, edge=(1.0, 1.0, 1.0)):
    b = g.n("ShaderNodeBsdfPrincipled", distribution="MULTI_GGX"); i = b.inputs
    g.put(i["Base Color"], f0 if isinstance(f0, S) else (*f0, 1.0)); g.put(i["Metallic"], 1.0); g.put(i["Roughness"], rough); g.put(i["Normal"], normal); g.put(i["Specular Tint"], edge if isinstance(edge, S) else (*edge, 1.0))
    if across is not None: g.put(i["Anisotropic"], aniso); g.put(i["Tangent"], across)
    return b.outputs[0]


def tilt(g, N, d, s):      # turn the normal N by the slope s along the unit vector d
    return g.v("NORMALIZE", g.v("SUBTRACT", N, g.v("SCALE", d, s)))


def scratches(g, P, N, s=.004):      # what a polished face keeps: a very slow wave and a few hairlines
    return tilt(g, N, g.v("NORMALIZE", g.vec(1.0, .4, .3)), g.noise(P, 1.0) * s)


def straight(g, P, N, f=55.0, s=.07, ang=None):
    """Fine lines. On a wall they run level, on a face they run along ang."""
    x, y, z = g.xyz(P)
    if ang is None: q = g.vec(x * .9, y * .9, z * f); d = (0.0, 0.0, 1.0)
    else: c, w = math.cos(ang), math.sin(ang); q = g.vec((x * c + y * w) * .9, (y * c - x * w) * f, z * .9); d = (-w, c, 0.0)
    return tilt(g, N, d, g.noise(q, 3.0, .7) * s), d


def nickel_striped(name, w=4.0, a=.42, pitch=.16, deep=.13, lean=.13):
    """Cotes de Geneve, after refs cdg_6498.jpg: a cup wheel a little smaller than the stripe is wide, dragged in parallel passes. It leaves scoops one beside the other, each an arc that starts square to one border and ends nearly along the other,
    each with one flank in the light. Where a pass ends stands a small step with the teeth of the scoops in it, in shadow. pitch: 0.18 mm measured on that photograph against the jewel (1.97 mm), 0.15 to 0.2 in LOOK.md.
    deep: slope at the edge of a scoop, 0.13 over 0.16 mm is a depth of 5 micrometres (assumed). lean: how far the surface turns across one stripe, 0.13 is 7.4 degrees, more than the 2 to 4 of LOOK.md, because the cards here are close and soft."""
    g = G(name); P = g.attr("home"); N = g.base(); x, y, z = g.xyz(P); ca, sa = math.cos(a), math.sin(a)
    X, Y = x * ca + y * sa, y * ca - x * sa; X = X + g.noise(g.vec(X * .2, Y * .5), 1.0) * .012; u = X / w; i = g.m("FLOOR", u); f = u - i - .5; R = w * .99; off = f * w + .43 * w; ry = g.m("SQRT", g.m("MAXIMUM", R * R - off * off, .02))
    ac = Y + g.rnd(i, 3.1) * 5.0 - ry; ax, ay = off / R, ry / R      # across the scoops: distance, and its direction in the stripe's own frame
    ph = ac / pitch + g.noise(g.vec(ac * 3.0, i * 7.0), 1.0) * .22; j = g.m("FLOOR", ph); t = ph - j; h = g.rnd(j, i); h2 = g.rnd(j, i, 4.0)
    ridge = (t - .5) * 2.0 * deep * (.55 + .75 * h); burr = g.step(.86, .95, t) * g.step(1.0, .97, t) * (.10 + .30 * h2)      # the scoop, and the thin wall the grit pushes up beside it
    fine = g.noise(g.vec(ac * 60.0, off * 2.0, i * 3.0), 3.0, .7) * .045
    d = lambda p, q: g.vec(p * ca - q * sa, p * sa + q * ca, 0.0)
    acr = d(ax, ay); n = tilt(g, tilt(g, N, acr, ridge + fine - burr), (ca, sa, 0.0), f * lean)
    edge = (.5 - f) * w; tooth = .030 + .055 * t; dark = g.step(.012, -.012, edge - tooth); n = tilt(g, n, (ca, sa, 0.0), dark * -.7)      # the step at the end of a pass: it looks away from the light
    c = g.color(dark * .80 + burr * .5, NICKEL, (.030, .027, .024)); return g.done(metal(g, c, .17, n, acr, .60))


def nickel_perlage(name, D=.82, dx=.56, dy=.47):
    """Overlapping spots from a turning abrasive peg. Later spots lie on top of earlier ones, so each shows as a crescent."""
    g = G(name); P = g.attr("home"); N = g.base(); x, y, z = g.xyz(P); R = D / 2; jx, jy = g.m("FLOOR", x / dx), g.m("FLOOR", y / dy); ex, ey, er, eid = 0.0, 0.0, 9.0, 0.0
    for r in (-1, 0, 1):
        iy = jy + float(r); odd = g.m("FLOORED_MODULO", iy, 2.0) * .5
        for c in (-1, 0, 1, 2):
            ix = jx + float(c); k = g.rnd(ix, iy); px = x - (ix + odd + (k - .5) * .06) * dx; py = y - (iy + .5 + (g.rnd(iy, ix) - .5) * .06) * dy
            l = g.m("SQRT", px * px + py * py); on = g.m("LESS_THAN", l, R); ex, ey, er, eid = g.mix(on, ex, px), g.mix(on, ey, py), g.mix(on, er, l), g.mix(on, eid, k)
    q = g.m("MAXIMUM", er, .004); d = g.vec(ex / q, ey / q, 0.0); th = g.m("ARCTAN2", ey, ex)
    s = g.noise(g.vec(er * 75.0, th * .5, eid * 91.0), 3.0, .7) * .085 + er / R * .10 - .05 - g.step(.93, 1.0, er / R) * .22
    return g.done(metal(g, NICKEL, .17, tilt(g, N, d, s), d, .78))


def turned(name, f0, f=60.0, s=.045, rough=.13, aniso=.7, edge=(1, 1, 1), walls=True):
    """Circular grain round the part's own axis, as a lathe or a turning pad leaves it. Walls get level lines."""
    g = G(name); P = g.attr("own"); N = g.base(); x, y, z = g.xyz(P); r = g.m("MAXIMUM", g.m("SQRT", x * x + y * y), .004); er = g.vec(x / r, y / r, 0.0); th = g.m("ARCTAN2", y, x)
    a = tilt(g, N, er, g.noise(g.vec(r * f, th * r * .35, z * 3.0), 3.0, .7) * s)
    return g.done(metal(g, f0, rough, a, er, aniso, edge))


def steel_sunray(name, swirl=.08):
    """Hundreds of strokes from the middle outwards, of uneven depth and length: a disc pulled under coarse paper. The light stands in two fans that walk round as the watch moves."""
    g = G(name); P = g.attr("own"); N = g.base(); x, y, z = g.xyz(P); r = g.m("MAXIMUM", g.m("SQRT", x * x + y * y), .02); th = g.m("ARCTAN2", y, x) - g.m("LOGARITHM", r, math.e) * swirl
    c, k = 1 / math.hypot(1, swirl), swirl / math.hypot(1, swirl); ux, uy = x / r, y / r; ac = g.vec(-uy * c - ux * k, ux * c - uy * k, 0.0); co, si = g.m("COSINE", th), g.m("SINE", th)
    ray = lambda F, l, q: g.noise(g.vec(co * F, si * F, r * l + q), 2.0, .7); a, b = ray(75.0, .55, 0.0), ray(210.0, 1.1, 9.0); cut = g.m("MAXIMUM", g.m("ABSOLUTE", ray(48.0, .8, 21.0)) - .42, 0.0) * g.m("SIGN", ray(48.0, .8, 21.0))
    return g.done(metal(g, STEEL, .20, tilt(g, N, ac, a * .060 + b * .050 + cut * .55), ac, .86))


def domed(g, N, s=.008):
    """A lapped face is a very flat dome: half a degree at a millimetre from its middle. Without it a mirror shows one even tone."""
    x, y, z = g.xyz(g.attr("own")); r = g.m("MAXIMUM", g.m("SQRT", x * x + y * y), .01); up = g.step(.9, .99, g.m("ABSOLUTE", g.xyz(N)[2])); return tilt(g, N, g.vec(x / r, y / r, 0.0), g.m("MINIMUM", r, 2.0) * -s * up)


def polished(name, f0, rough=.035, wave=.004, edge=(1, 1, 1), r=.012, dome=.008):
    g = G(name); return g.done(metal(g, f0, rough, scratches(g, g.attr("home"), domed(g, g.base(r), dome), wave), edge=edge))


def grained(name, f0, f=55.0, s=.07, rough=.16, aniso=.7, ang=None):
    """Lines along the wall on upright faces, along one direction on level ones."""
    g = G(name); P = g.attr("home"); N = g.base(); nz = g.m("ABSOLUTE", g.xyz(N)[2]); up = g.step(.5, .8, nz); a, d = straight(g, P, N, f, s); b, e = straight(g, P, N, f, s, .35 if ang is None else ang)
    n = g.v("NORMALIZE", g.v("ADD", g.v("SCALE", a, 1.0 - up), g.v("SCALE", b, up))); ac = g.v("ADD", g.v("SCALE", d, 1.0 - up), g.v("SCALE", e, up))
    return g.done(metal(g, f0, rough, n, ac, aniso))


def satin(name, f0, rough=.24, s=.03):      # tumbled or finely blasted: no direction
    g = G(name); P = g.attr("home"); N = domed(g, g.base(), .010); n = tilt(g, tilt(g, N, (1.0, 0.0, 0.0), g.noise(g.v("SCALE", P, 45.0), 2.0) * s), (0.0, 1.0, 0.0), g.noise(g.v("SCALE", P, 47.0), 2.0) * s); return g.done(metal(g, f0, rough, n))


def steel_blued(name):
    """Polished steel under some 60 nm of oxide, grown by heat. The film eats red and most of the green; seen flat it turns to violet, and on the bevel, where the heat came first, it is thinner and lighter. A mirror: blue only where it finds a card, near black elsewhere."""
    g = G(name); P = g.attr("home"); N = g.base(); w = g.n("ShaderNodeLayerWeight"); w.inputs[0].default_value = .35; f = S(g, w.outputs["Facing"]); nz = g.m("ABSOLUTE", g.xyz(N)[2]); rim = g.step(.45, .62, nz) * g.step(.97, .88, nz)
    q = g.n("ShaderNodeObjectInfo"); o1 = S(g, q.outputs["Random"]); o2 = g.m("FRACT", o1 * 7.31)      # no two heads are lapped to quite the same plane (up to 5 degrees here, more than a good shop allows: a choice, so that two or three of them catch the card)
    c = g.color(g.step(.15, .85, f + g.noise(g.v("SCALE", P, .8), 1.0) * .10), (.016, .030, .105), (.038, .026, .105)); c = g.color(rim * .8, c, (.075, .070, .24))
    return g.done(metal(g, c, .040, scratches(g, P, domed(g, tilt(g, tilt(g, N, (1.0, 0.0, 0.0), (o1 - .5) * .17), (0.0, 1.0, 0.0), (o2 - .5) * .17), .0085), .004), edge=(.42, .40, .85)))


def clear(name, ior, through, depth=1.0, rough=0.0, glow=None, r=.01, cloud=0.0):
    """A clear body. through: the share of red, green and blue that is left after `depth` millimetres. Colour comes from the path inside, so thin edges are pale and deep ones dark."""
    g = G(name); b = g.n("ShaderNodeBsdfPrincipled", distribution="MULTI_GGX"); i = b.inputs; g.put(i["Base Color"], (1, 1, 1, 1)); g.put(i["Transmission Weight"], 1.0); g.put(i["IOR"], ior); g.put(i["Roughness"], rough); g.put(i["Normal"], g.base(r))
    k = [-math.log(t) / depth for t in through]; d = max(k); a = g.n("ShaderNodeVolumeAbsorption"); a.inputs["Color"].default_value = (*[1 - q / d for q in k], 1); a.inputs["Density"].default_value = d; v = a.outputs[0]
    if cloud: c = g.n("ShaderNodeVolumeScatter"); c.inputs["Color"].default_value = (1, .80, .48, 1); c.inputs["Density"].default_value = cloud; j = g.n("ShaderNodeAddShader"); g.t.links.new(v, j.inputs[0]); g.t.links.new(c.outputs[0], j.inputs[1]); v = j.outputs[0]
    if glow: e = g.n("ShaderNodeEmission"); e.inputs[0].default_value = (*glow[:3], 1); e.inputs[1].default_value = glow[3]; j = g.n("ShaderNodeAddShader"); g.t.links.new(v, j.inputs[0]); g.t.links.new(e.outputs[0], j.inputs[1]); v = j.outputs[0]
    return g.done(b.outputs[0], v)


def ink(name, c=(.010, .009, .008), rough=.42):
    g = G(name); b = g.n("ShaderNodeBsdfPrincipled"); i = b.inputs; g.put(i["Base Color"], (*c, 1)); g.put(i["Roughness"], rough); P = g.attr("home"); g.put(i["Normal"], tilt(g, g.base(), (1.0, 0.0, 0.0), g.noise(g.v("SCALE", P, 30.0)) * .08)); return g.done(b.outputs[0])


def milled(name, f0, feed=.045):
    """A face fresh from the cutter: fine steps of the feed, one beside the other, and a broad sheen."""
    g = G(name); P = g.attr("home"); x, y, z = g.xyz(P); N = g.base(.006); q = z + (x + y) * .10; t = g.m("FRACT", q / feed + g.noise(g.vec(x * .6, y * .6, z * 2.0), 1.0) * .35) - .5; k = g.rnd(g.m("FLOOR", q / feed), 1.0); s = t * (.16 + .30 * k) + g.noise(g.vec(x * 1.5, y * 1.5, q * 70.0), 3.0, .7) * .16
    patch = g.noise(g.v("SCALE", P, 3.1), 2.0); n = tilt(g, tilt(g, N, (0.0, 0.0, 1.0), s), (.43, .90, 0.0), patch * .10); return g.done(metal(g, f0, g.mix(g.step(-.8, .8, patch), .34, .52), n, (0.0, 0.0, 1.0), .35))


def coil(name):
    """The blade of the hairspring: rolled bright, its long edges rounded by the rolls. The rounding is what draws one thin line of light along every turn."""
    g = G(name); P = g.attr("home"); return g.done(metal(g, (.60, .62, .67), .17, tilt(g, g.base(.011), (0.0, 0.0, 1.0), g.noise(g.v("SCALE", P, 6.0), 1.0) * .03)))


def blackened(name):
    """Black oxide on steel: near black and satin, rubbed back to bright steel on the edges."""
    g = G(name); P = g.attr("home"); q = g.n("ShaderNodeNewGeometry"); flat = S(g, q.outputs["Normal"]); N = g.base(.05); worn = g.step(.004, .05, 1.0 - g.v("DOT_PRODUCT", N, flat) + g.noise(g.v("SCALE", P, 2.5), 3.0) * .012)
    return g.done(metal(g, g.color(worn * .85, (.042, .042, .046), (.42, .41, .40)), g.mix(worn, .36, .22), satin_normal(g, P, N)))


def satin_normal(g, P, N, s=.02): return tilt(g, tilt(g, N, (1.0, 0.0, 0.0), g.noise(g.v("SCALE", P, 45.0), 2.0) * s), (0.0, 1.0, 0.0), g.noise(g.v("SCALE", P, 47.0), 2.0) * s)


def plain(name, c, rough=.4, coat=0.0, bump=None, sheen=0.0):
    """Everything that is not metal and not clear: the ground the watch lies on, the dial, a hand's lume."""
    g = G(name); b = g.n("ShaderNodeBsdfPrincipled"); i = b.inputs; g.put(i["Base Color"], (*c, 1)); g.put(i["Roughness"], rough); g.put(i["Coat Weight"], coat); g.put(i["Coat Roughness"], .04); g.put(i["Sheen Weight"], sheen); N = g.base(.03)
    if bump: P = g.v("SCALE", g.attr("home"), bump[0]); N = tilt(g, tilt(g, N, (1.0, 0.0, 0.0), g.noise(P, 3.0) * bump[1]), (0.0, 1.0, 0.0), g.noise(g.v("ADD", P, (31.0, 7.0, 3.0)), 3.0) * bump[1])
    g.put(i["Normal"], N); return g.done(b.outputs[0])


def wood(name):
    """Dark oiled walnut: long pores along x."""
    g = G(name); P = g.attr("home"); x, y, z = g.xyz(P); v = g.noise(g.vec(x * .02, y * .35, z * .35), 4.0); q = g.noise(g.vec(x * .35, y * 7.0, z * 7.0), 3.0); b = g.n("ShaderNodeBsdfPrincipled"); i = b.inputs
    g.put(i["Base Color"], g.color(g.step(-.6, .7, v + q * .3), (.020, .010, .006), (.085, .042, .022))); g.put(i["Roughness"], .42); g.put(i["Normal"], tilt(g, g.base(.05), (0.0, 1.0, 0.0), q * .10)); g.put(i["Coat Weight"], .15); return g.done(b.outputs[0])


FINISH = {
    "nickel_striped": nickel_striped, "nickel_perlage": nickel_perlage,
    "nickel_plain": lambda n: satin(n, NICKEL, .36, .05), "bevel_polished": lambda n: polished(n, NICKEL, .045, .006), "bevel_steel": lambda n: polished(n, STEEL, .040, .005), "bevel_brass": lambda n: polished(n, BRASS, .045, .005), "bevel_gold": lambda n: polished(n, GOLD, .045, .005), "bevel_glucydur": lambda n: polished(n, GLUCYDUR, .045, .005),
    "bench_brass": lambda n: satin(n, (.20, .125, .050), .30, .02),      # the holder stays behind the watch: old brass
    "steel_blued": steel_blued, "steel_black_polished": lambda n: polished(n, STEEL, .018, .0025), "steel_plain": lambda n: satin(n, STEEL, .20, .02),
    "steel_grained": lambda n: grained(n, STEEL), "nickel_grained": lambda n: grained(n, NICKEL), "steel_sunray": steel_sunray,
    "brass_gilt": lambda n: turned(n, GOLD, 60, .04, .15), "brass_plain": lambda n: turned(n, BRASS, 40, .05, .20, .5),
    "glucydur": lambda n: turned(n, GLUCYDUR, 26, .050, .11, .7), "hairspring": coil, "spring_steel": lambda n: grained(n, STEEL, 70, .05, .13),
    "mainspring": lambda n: turned(n, (.47, .50, .54), 20, .03, .14, .5),
    "ruby": lambda n: clear(n, 1.768, (.93, .13, .34), .8, glow=(1, .03, .10, .05)), "ruby_pallet": lambda n: clear(n, 1.768, (.90, .018, .060), .6),
    "oil": lambda n: clear(n, 1.48, (.985, .90, .55), .3), "shellac": lambda n: clear(n, 1.52, (.97, .66, .20), .15, .10, cloud=7.0), "grease": lambda n: clear(n, 1.48, (.90, .72, .35), .2, .25, cloud=4.0), "glass": lambda n: clear(n, 1.52, (.985, .99, .985), 2.0),
    "steel_circular": lambda n: turned(n, STEEL, 30, .055, .17, .75), "steel_thread": lambda n: satin(n, STEEL, .26, .02), "brass_circular": lambda n: turned(n, (.95, .71, .35), 60, .045, .16), "gold": lambda n: turned(n, GOLD, 30, .03, .13, .4), "rhodium": lambda n: satin(n, (.79, .76, .74), .18, .02), "aluminium": lambda n: grained(n, (.91, .92, .92), 35, .05, .28),
    "engraving_ink": ink, "engraving_gilt": lambda n: satin(n, GOLD, .34, .10),
    "dial_enamel": lambda n: plain(n, (.87, .85, .80), .22, coat=.6), "dial_ink": lambda n: plain(n, (.012, .012, .014), .35), "lume": lambda n: plain(n, (.70, .76, .60), .75), "rubber": lambda n: plain(n, (.018, .018, .019), .55, bump=(18, .10)), "leather": lambda n: plain(n, (.040, .020, .012), .48, bump=(3.5, .22)),
    "felt": lambda n: plain(n, (.020, .032, .028), .95, bump=(9, .35), sheen=.5), "wood": wood,
    # the faces a cut opens (render/cut.py): the bare metal under the plating, ground with fine lines
    "cut_brass": lambda n: milled(n, (.93, .64, .26)), "cut_nickel": lambda n: milled(n, (.66, .66, .67)), "cut_steel": lambda n: milled(n, (.36, .37, .40)),
    "steel_blackened": blackened,
}


def bevel_of(names):
    """bevel_polished says only how a face is worked. The metal is that of the piece: whatever most of its other faces are. names: [(material, area)]."""
    w = {}
    for m, a in names:
        k = "steel_blued" if m == "steel_blued" else "bevel_steel" if m.startswith(("steel", "spring", "mainspring", "hairspring")) else "bevel_glucydur" if m == "glucydur" else "bevel_gold" if m in ("gold", "brass_gilt") else "bevel_brass" if m.startswith("brass") else "bevel_polished" if m.startswith(("nickel", "rhodium", "aluminium")) else None
        if k: w[k] = w.get(k, 0) + a
    return max(w, key=w.get) if w else "bevel_polished"


def get(name):
    """The material for a name; an unknown name is said aloud and shown as plain steel, never hidden."""
    key = name.split(".")[0]
    if name in bpy.data.materials: return bpy.data.materials[name]
    if key not in FINISH: print("NO SUCH FINISH", name, "-> steel_plain"); key = "steel_plain"
    m = FINISH[key](name); m.name = name; return m
