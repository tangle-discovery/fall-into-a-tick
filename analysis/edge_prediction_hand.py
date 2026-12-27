"""The sum behind the lead's prediction in edge.md. Written and committed BEFORE any bent spring was computed with weight.
First order in weight, first order in how far the ends pull the coils. No solver, no engine: pencil work put into a file.

A flat Archimedean spring, both ends clamped. Energy argument: torque on the balance = slope of the weight's height.
Inner end:  c_in(theta)  turns with the collet, size r1^2/L, rate curve U(A) = alpha*J0(A) + J1(A)/A
            alpha = (2+q)/(3(1+q)), q = (r1/r2)^2: the share of an end displacement that the mean of the coils follows,
            because a coil's give under a side force grows as its radius squared. For r1 = 0 this is Haag's 2/3.
Stud end:   the clamp makes every coil's centre wander by r2^2 th/L - r2^3 th^2/L^2 + ... ; the collet drags the mean back
            by alpha. What is left in th^2 is a constant stiffness: C = 2 (1-alpha) r2^3/L^2, along the stud, no fading.
"""
import math
from scipy.special import j0, j1
from scipy.optimize import brentq
r1, r2, N, h, rho, I, f = 0.65, 3.4, 13.5, 0.15, 8.0, 63.0, 2.5      # movement.yaml, 2026-12-24T01:56Z; E = 190 GPa
E = 190e9
L = math.pi * N * (r1 + r2)                                         # mm
k = I * 1e-10 * (2 * math.pi * f) ** 2                              # I: 1 mg cm2 = 1e-10 kg m2
t = (12 * L * 1e-3 * k / (E * h * 1e-3)) ** (1 / 3)                 # m
m = L * 1e-3 * h * 1e-3 * t * rho * 1000
q = (r1 / r2) ** 2; al = (2 + q) / (3 * (1 + q))
U = lambda a: al * j0(a) + j1(a) / a
inner, stud = r1 ** 2 / L * 1e-3, 2 * (1 - al) * r2 ** 3 / L ** 2 * 1e-3   # m
sd = lambda c: 86400 * 0.5 * m * 9.81 * c / k
deg = math.radians
print(f"L {L:.1f} mm, thickness {t*1e6:.1f} um, mass {m*1e6:.2f} mg, k {k:.3e} N m/rad, alpha {al:.3f}")
print(f"inner part zero at {math.degrees(brentq(U, 2.4, 3.3)):.1f} and {math.degrees(brentq(U, 5.0, 6.2)):.1f} deg")
print(f"inner part, best direction: {sd(inner)*U(1e-9):+.2f} s/d at rest, {sd(inner)*U(deg(220)):+.2f} at 220, {sd(inner)*U(deg(270)):+.2f} at 270, {sd(inner)*U(deg(300)):+.2f} at 300")
print(f"stud part, best direction: {sd(stud):+.2f} s/d at every swing; ratio to the inner part at 220: {stud/(inner*abs(U(deg(220)))):.2f}")
