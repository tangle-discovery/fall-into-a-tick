"""From a blow to what the crown feels. Two flexible bodies touch, the blow sets their modes ringing, their pivots push on the jewels, plate and bridges
carry it to the bore of the stem. Everything is linear but the contact.

    . ~/shop/env.sh; python analysis/fe/knock.py          20 s; needs out/fork.json, escape.json, balance.json, movement.json, blows.json; writes out/knock.json, build/modes.json
"""
import json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / "out"; read = lambda n: json.loads((OUT / f"{n}.json").read_text())
G = json.loads((ROOT / "build/geometry.json").read_text())["escapement"]; P = json.loads((ROOT / "build/params.json").read_text()); INFO = json.loads((HERE / "solids.json").read_text())
E_NU = {"steel": (210e3, .31), "ruby": (400e3, .25), "brass": (95e3, .33)}
METAL = {"fork": 1e-3, "escape": 3e-4, "balance": 1e-3}   # loss factor of the metal itself, top of the range: Irvine rev. D table 2 after Cremer and Heckl 1988, brass 2e-4 to 1e-3, steel 2e-5 to 3e-4
JOINTED = .02          # loss factor of riveted or bolted sheet structures: CADFEM, Designing vibration damping, table; the same 0.02 for a bolted panel at sounddampedsteel.com
OIL = 150 * .907e-9    # 9010 at 20 C, 150 cSt x 0.907 g/ml (Moebius sheet, validation/outside/oils.csv), N s/mm2
HOLE = {"fork": (P["escapement"]["pallet_pivot_diameter"] / 2, (P["escapement"]["pallet_jewel_hole"] - P["escapement"]["pallet_pivot_diameter"]) / 2, .12), "escape": (.074, P["fits"]["side_shake"] / 2, .12), "balance": (P["balance"]["pivot_diameter"] / 2, P["balance"]["jewel_hole_clearance"] / 2, .10)}   # pivot radius, play on radius, length in the jewel (ASSUMED), mm
ESC2MOV = math.radians(INFO["frame"]["angle_deg"]); turn = lambda a, v: np.array([math.cos(a) * v[0] - math.sin(a) * v[1], math.sin(a) * v[0] + math.cos(a) * v[1]])


def film(body):
    """Damping of a round pivot squeezed about in its oiled hole, short bearing, centred, N s/mm: (pi/2) mu R L^3 / c^3."""
    R, c, L = HOLE[body]; return math.pi / 2 * OIL * R * L ** 3 / c ** 3


class Part:
    """Modes of one part. state 'oiled': pivots float in their holes on oil. 'dry': pivots lie against the hole and stay there, no oil."""
    def __init__(s, name, state="oiled", cut=100e3):
        r = [r for r in read(name)["runs"] if "shapes" in r and r["support"] == ("free" if state == "oiled" else "held")][0]["shapes"]; r = [m for m in r if m["f"] < cut]; s.name = name; s.w = 2 * math.pi * np.array([m["f"] if m["f"] > 1 else 0 for m in r]); s.n = len(r); s.f = s.w / 2 / math.pi
        s.at = {k: np.array([m["points"][k][:2] for m in r]) for k in r[0]["points"]}; s.C = np.diag(METAL[name] * s.w); s.K = np.diag(s.w ** 2)
        if state == "oiled": s.ways = [(p, film(name) * np.array([m["pivot_" + p][:2] for m in r]), 1) for p in ("low", "up")]; s.C = s.C + sum(np.array([m["pivot_" + p][:2] for m in r]) @ (film(name) * np.array([m["pivot_" + p][:2] for m in r])).T for p in ("low", "up"))
        else: s.ways = [(p, np.array([m["push_" + p][:2] for m in r]), 0) for p in ("low", "up")]
        A = np.block([[np.zeros((s.n, s.n)), np.eye(s.n)], [-s.K, -s.C]]); s.lam, s.V = np.linalg.eig(A); s.W = np.linalg.inv(s.V)

    def phi(s, point, n): return s.at[point] @ np.asarray(n)


def line_contact(R, L, a, b, F):
    """Secant stiffness N/mm of a cylinder R lying along L on a flat, at F newton (Hertz half width; approach: Johnson, Contact Mechanics, 1985, chapter 5.6, depth 0.3 mm on both sides)."""
    inv = sum((1 - n * n) / E for E, n in (E_NU[a], E_NU[b])); p = max(F, 1e-4) / L; h = math.sqrt(4 * p * R / math.pi * inv)
    return L * math.pi / sum((1 - n * n) / E * (2 * math.log(2 * .3 / h) - n / (1 - n)) for E, n in (E_NU[a], E_NU[b]))


def strike(A, B, v, k, wall=None, T=60e-6, dt=2e-8, still=False):
    """A = (part, point, direction) runs into B at v mm/s. wall: (part, vector, k), the banking behind the lever, touching from the start. Returns force(t) and what each body kept."""
    bodies = [A, B]; phi = [p.phi(q, n) for p, q, n in bodies]; q = [np.zeros(p.n) for p, _, _ in bodies]; u = [np.zeros(p.n) for p, _, _ in bodies]
    rigid = [p.w < 1 for p, _, _ in bodies]; m = [1 / max(1e-30, (f[r] ** 2).sum()) for f, r in zip(phi, rigid)]      # tonne felt at the point of contact
    s = 0 if m[0] > m[1] or still else 1                                                                                 # the heavier one is given the speed, as a rigid body
    u[0][rigid[0]] = v * m[0] * phi[0][rigid[0]]; F, W = [], []; n = int(T / dt); D = [np.diag(p.C) * 0 + p.w * METAL[p.name] for p, _, _ in bodies]
    for i in range(n):
        d = phi[0] @ q[0] - phi[1] @ q[1]; f = k * d if d > 0 else 0.; w = 0.
        if wall is not None: g = wall[0] @ q[1]; w = wall[1] * g if g > 0 else 0.
        for j, (p, _, _) in enumerate(bodies): a = -p.w ** 2 * q[j] - D[j] * u[j] + (-1 if j == 0 else 1) * phi[j] * f; a = a - (wall[0] * w if j == 1 and wall is not None else 0); u[j] = u[j] + dt * a; q[j] = q[j] + dt * u[j]
        F.append(f); W.append(w)
        if i > 50 and f == 0 and max(F[-40:]) == 0 and wall is None: break
    F, W = np.array(F), np.array(W); on = np.nonzero(F > 0)[0]; after = [phi[j][rigid[j]] @ u[j][rigid[j]] for j in (0, 1)]; mr = 1 / (1 / m[0] + 1 / m[1])
    rest = [.5 * (u[j][rigid[j]] ** 2).sum() for j in (0, 1)]; ring = [.5 * ((u[j] ** 2).sum() + (p.w ** 2 * q[j] ** 2).sum()) - rest[j] for j, (p, _, _) in enumerate(bodies)]
    return dict(dt=dt, F=F, W=W, touch_us=(on[-1] - on[0] + 1) * dt * 1e6 if len(on) else 0, peak_N=float(F.max()), impulse=float(F.sum() * dt), bounce=(after[1] - after[0]) / v, mass_mg=mr * 1e9, blow_nJ=.5 * mr * v * v * 1e6, ring_nJ=[r * 1e6 for r in ring])


def laplace(F, dt, s):
    """Of a short force, at any complex s."""
    t = np.arange(len(F)) * dt; return np.array([(F * np.exp(-z * t)).sum() * dt for z in np.atleast_1d(s)])


class Way:
    """Plate, bridges and cock as one body: from a jewel to the bore of the stem. Loss factor of a screwed structure."""
    def __init__(s, case="free"):
        r = read("movement")["cases"][case]; f = np.array(r["f_Hz"]); k = f > 100; s.f = f[k]; s.w = 2 * math.pi * s.f; s.at = {n: np.array(v)[k] for n, v in r["at"].items()}; s.eta = JOINTED

    def gain(s, z, load):
        """Acceleration of the stem's bore (x, y, z) for {jewel: force transform (x, y)} at complex frequencies z."""
        Q = sum(s.at[j][:, :2] @ np.atleast_2d(np.asarray(F)) for j, F in load.items()); return z ** 2 * (s.at["stem"].T @ (Q / (z ** 2 + s.eta * s.w[:, None] * z + s.w[:, None] ** 2)))


JEWEL = {("fork", "low"): "main_plate@pallet", ("fork", "up"): "pallet_bridge@pallet", ("escape", "low"): "main_plate@escape", ("escape", "up"): "train_bridge@escape", ("balance", "low"): "main_plate@balance", ("balance", "up"): "balance_cock@balance"}


def through(way, hits, z, straight=None):
    """Acceleration at the stem for z on a grid. hits: [(part, how far it stands turned, modal force, force transform at z)], straight: extra {jewel or wall: force in the movement frame}."""
    load = {}
    for part, back, g, F in hits:
        X = part.V @ ((part.W[:, part.n:] @ g)[:, None] * F / (z[None, :] - part.lam[:, None])); q, u = X[:part.n], X[part.n:]; a = ESC2MOV + back; r = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        for p, R, rate in part.ways: j = JEWEL[(part.name, p)]; load[j] = load.get(j, 0) + r @ (R.T @ (u if rate else q))
    for j, v in (straight or {}).items(): load[j] = load.get(j, 0) + v
    return way.gain(z, load)


def blow(kind, e, parts, way, v=None):
    """One of the engine's blows, the engine's speed, point and angles: how it rings. Returns grid spectrum, poles, contact."""
    fork, wheel, bal = parts; th, ph = e["theta"], e["phi"]; stone = e.get("stone") or ("exit" if e["point"][0] > 0 else "entry"); side = "right" if e["point"][0] > math.sin(-ph) * 3.9 else "left"; speed = (v or e["speed"]) * 1e3; wall = None; T = 60e-6
    def tooth(k, point, n):
        """The wheel turned so that its tooth k is the one at work; n: direction in the escapement frame."""
        c = np.array(G["C_ep"]); p = np.array(e["point"]) - c; q = {"toe": np.array(G["escape_wheel"]["toe"]), "plane": np.array(G["escape_wheel"]["toe"]) * .5 + np.array(G["escape_wheel"]["heel"]) * .5}[point]; a = math.atan2(q[1], q[0]) - math.atan2(p[1], p[0]) + 2 * math.pi * k / 15; return (wheel, f"{point}_{k}", turn(a, n)), -a
    if kind in ("notch", "impulse", "rebank", "overbank"):
        nf = np.array([1., 0.]) * (1 if side == "right" else -1); pt = f"notch_{side}"
        if kind in ("rebank", "overbank"): pt = f"outer_{side}"; nf = -nf; T = 600e-6
        A = (bal, "jewel_" + ("right" if nf[0] > 0 else "left"), turn(ph - th, nf)); B = (fork, pt, nf); k = lambda F: line_contact(.244, .22, "ruby", "brass", F)
        if kind in ("rebank", "overbank"): b = "left" if ph > 0 else "right"; g = -np.array(G["bankings"][b]["normal"]); wall = (fork.phi(f"bank_{b}", turn(-ph, g)), line_contact(.5, .22, "brass", "brass", .5))
        both = [((A, th), B)]
    elif kind == "bank": b = "left" if ph > 0 else "right"; g = turn(-ph, G["bankings"][b]["normal"]); return knock_on_wall(e, fork, way, f"bank_{b}", g, speed)
    elif kind == "guard": nf = np.array([0., -1.]); both = [(((bal, "jewel_back", turn(ph - th, nf)), th), (fork, "guard", nf))]; k = lambda F: line_contact(.05, .12, "steel", "brass", F)
    else:
        S = G["stones"][stone]; n = {"lock": S["normal_locking"], "unlock": S["normal_impulse"], "plane": S["normal_impulse"]}[kind]; n = -np.array(n); pt = {"lock": f"{stone}_lock", "unlock": f"{stone}_impulse", "plane": f"{stone}_letoff"}[kind]; k = lambda F: line_contact(.02 if kind != "plane" else .015, .13, "steel", "ruby", F)
        both = [(tooth(t, "plane" if kind == "plane" else "toe", turn(ph, n)), (fork, pt, n)) for t in range(0, 15, 2)]
    grid = 2j * math.pi * np.arange(400., 45001., 25.); Y2 = 0; poles = []; seen = None
    for (A, turned), B in both:
        F0 = .2
        for _ in range(4): c = strike(A, B, speed, k(F0), wall, T, 2e-8 if T < 1e-4 else 5e-8); F0 = max(c["peak_N"], 1e-3)
        c["k_N_per_mm"] = k(F0); seen = seen or c

        def stem(z):
            f = laplace(c["F"], c["dt"], z); hits = [(A[0], turned, -A[0].phi(A[1], A[2]), f), (B[0], ph, B[0].phi(B[1], B[2]), f)]; straight = {}
            if wall is not None: w = laplace(c["W"], c["dt"], z); hits.append((B[0], ph, -wall[0], w)); straight["bank"] = np.outer(turn(ESC2MOV, g), w)
            return through(way, hits, z, straight)
        Y2 = Y2 + (np.abs(stem(grid)) ** 2).sum(0) / len(both); poles += [(z, r / math.sqrt(len(both)), who) for z, r, who in residues(stem, [A[0], B[0]], way)]
    return dict(contact=seen, f=grid.imag / 2 / math.pi, Y2=Y2, poles=merge(poles))


def knock_on_wall(e, fork, way, point, n, speed):
    """The lever turns home on the brass wall: the plate takes the blow itself, beside what comes through the pivots."""
    phi = fork.phi(point, n); rigid = fork.w < 1; m = 1 / (phi[rigid] ** 2).sum(); q, u = np.zeros(fork.n), np.zeros(fork.n); u[rigid] = -speed * m * phi[rigid]; dt, F = 2e-8, []; kc = line_contact(.5, .22, "brass", "brass", .2)
    for i in range(3000):
        d = -(phi @ q); f = kc * d if d > 0 else 0.; u = u + dt * (-fork.w ** 2 * q + phi * f); q = q + dt * u; F.append(f)
        if i > 50 and max(F[-40:]) == 0: break
    F = np.array(F); on = np.nonzero(F > 0)[0]; flex = .5 * ((u ** 2).sum() + (fork.w ** 2 * q ** 2).sum()) - .5 * (u[rigid] ** 2).sum()
    c = dict(dt=dt, F=F, W=F * 0, touch_us=(on[-1] - on[0] + 1) * dt * 1e6, peak_N=F.max(), impulse=F.sum() * dt, bounce=(phi[rigid] @ u[rigid]) / speed, mass_mg=m * 1e9, blow_nJ=.5 * m * speed ** 2 * 1e6, ring_nJ=[0, flex * 1e6], k_N_per_mm=kc)
    b = -turn(ESC2MOV, turn(e["phi"], n)); stem = lambda z: through(way, [(fork, e["phi"], phi, laplace(F, dt, z))], z, {"bank": np.outer(b, laplace(F, dt, z))}); grid = 2j * math.pi * np.arange(400., 45001., 25.)
    return dict(contact=c, f=grid.imag / 2 / math.pi, Y2=(np.abs(stem(grid)) ** 2).sum(0), poles=merge(residues(stem, [fork], way)))


def residues(stem, parts, way):
    """Every decaying sine in the motion of the stem: pole, amplitude (all three directions together), and whose it is."""
    out = []; P_ = [(z, p.name) for p in parts for z in p.lam if z.imag > 2 * math.pi * 400 and z.imag < 2 * math.pi * 45e3 and -z.real < .5 * z.imag] + [(complex(-way.eta * w / 2, w * math.sqrt(1 - way.eta ** 2 / 4)), "plate and bridges") for w in way.w if w < 2 * math.pi * 45e3]
    for z, who in P_:
        h = 1e-4 * abs(z); ring = h * np.exp(2j * math.pi * np.arange(4) / 4); r = (stem(z + ring) * ring).sum(1) / 4; out.append((z, 2 * float(np.linalg.norm(np.abs(r))), who))      # residue by a small circle round the pole
    return out


def merge(poles, near=.035):
    """Lines closer than the ear or a chart can part are drawn together by energy."""
    poles = sorted(poles, key=lambda p: -p[1] ** 2 / -p[0].real); out = []
    for z, r, who in poles:
        f, tau = z.imag / 2 / math.pi, -1 / z.real
        for o in out:
            if abs(f - o["f"]) < near * o["f"] and who == o["whose"]: o["a2"] += r * r * tau / o["tau"]; break
        else: out.append(dict(f=f, tau=tau, a2=r * r, whose=who))
    return sorted(out, key=lambda o: -o["a2"] * o["tau"])


KINDS = [("notch", "jewel_strikes_notch|exit|notch"), ("unlock", "impulse_starts|exit|impulse_face"), ("impulse", "jewel_impulse|exit|notch"), ("plane", "tooth_strikes|exit|tooth_plane"), ("bank", "bank|entry|"), ("lock", "lock|entry|locking_face")]
FAULTS = [("rebank", "gallop", "rebank|entry|horn_back"), ("overbank", "overbanked", "overbank|entry|horn_back"), ("guard", "no_draw", "guard_pin||")]


def bands(f, Y2):
    """Share of the energy in third octaves."""
    c = 1000 * 2 ** (np.arange(-3, 17) / 3); e = np.array([Y2[(f >= x * 2 ** (-1 / 6)) & (f < x * 2 ** (1 / 6))].sum() for x in c]); return {int(round(x, -1)): round(float(v), 4) for x, v in zip(c, e / e.sum())}


def main():
    B = read("blows"); out = {}
    for state in ("oiled", "dry"):
        parts = [Part(n, state) for n in ("fork", "escape", "balance")]
        for case in ("free", "edge gripped by a case"):
            way = Way(case); tag = f"{state}, {'loose' if case == 'free' else 'cased'}"; out[tag] = {}
            for kind, e in [(k, B["sound"]["blows"][n]) for k, n in KINDS] + [(k, B[c]["blows"][n]) for k, c, n in FAULTS]:
                r = blow(kind, e, parts, way); c = r["contact"]; E = r["Y2"].sum() * 25; top = r["poles"][:8]
                out[tag][kind] = dict(engine_nJ=e["energy_J"] * 1e9, speed_mm_s=e["speed"] * 1e3, contact_us=round(c["touch_us"], 2), peak_N=round(c["peak_N"], 4), impulse_uNs=round(c["impulse"] * 1e6, 4), bounce=round(c["bounce"], 3), blow_nJ=round(c["blow_nJ"], 2), into_ringing=round(sum(c["ring_nJ"]) / max(c["blow_nJ"], 1e-9), 3), felt_mass_mg=round(c["mass_mg"], 3), flat_to_20kHz=round(float(abs(laplace(c["F"], c["dt"], 2j * math.pi * 2e4)[0]) / (c["impulse"] or 1)), 3),
                    loudness=float(math.sqrt(E)), thirds=bands(r["f"], r["Y2"]), modes=[dict(Hz=round(o["f"]), ms=round(o["tau"] * 1e3, 3), a=float(math.sqrt(o["a2"])), whose=o["whose"]) for o in top])
                print(f"{tag:14s} {kind:9s} touch {c['touch_us']:6.1f} us  bounce {c['bounce']:6.2f}  loud {math.sqrt(E):9.3g}  " + "  ".join(f"{o['f']:.0f}/{o['tau'] * 1e3:.2f}ms {o['whose'][:4]}" for o in top[:6]), flush=True)
    (OUT / "knock.json").write_text(json.dumps(out, indent=1) + "\n"); return out


if __name__ == "__main__": main()
