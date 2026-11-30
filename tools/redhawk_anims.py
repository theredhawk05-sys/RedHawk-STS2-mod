"""RedHawk idle / fly idle motion, from the animation handover. Coordinates are .ora pixels.
idle_cfg(t) / fly_cfg(t) -> ({layer name: 3x3 matrix}, {hidden layer names}).
LAYERS is read from redhawk_layers.json (written by make_idle.py): id, name and position of each exported layer."""
import json, math, os
import numpy as np

FPS = 30
T = 3.0
N = int(FPS * T)
TAU = 2 * math.pi


def S(t, P, ph=0.0): return math.sin(TAU * t / P + ph)


def M_rot(deg, cx, cy):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, cx - c * cx + s * cy], [s, c, cy - s * cx - c * cy], [0, 0, 1.]])


def M_tr(dx, dy): return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1.]])


def M_scale(sx, sy, cx, cy): return np.array([[sx, 0, cx - sx * cx], [0, sy, cy - sy * cy], [0, 0, 1.]])


HEAD = ['Face', 'EYE', 'EYEbrow', 'Hair', 'Hair 2', 'hair 3', 'hair 4', 'hair 5', 'cowlick']


# the epsilon keeps float noise at the blink edges from changing which frames are closed
def blink(t, start, dur=4 / 30): return start - 1e-9 <= t < start + dur - 1e-9


def idle_cfg(t):
    P = 1.5
    b = (1 - math.cos(TAU * t / P)) / 2
    b2 = (1 - math.cos(TAU * t / P - 0.5)) / 2
    FOOT = 1165
    legs = M_scale(1, 1 - 0.008 * b, 700, FOOT)
    drop = (FOOT - 600) * 0.008 * b
    torso = M_tr(0, drop) @ M_scale(1, 1 + 0.007 * (1 - b2), 700, 620)
    head = torso @ M_rot(1.0 * S(t, P, -1.0) + 0.6 * S(t, T, 0.3), 775, 300)
    m = {'legs': legs, 'Jacket': torso, 'Neck': torso}
    m['Zipper'] = torso @ M_rot(7 * S(t, P, -1.6), 797, 412)
    m['arm 2'] = torso @ M_rot(1.8 * S(t, P, -0.9), 590, 325)
    m['Arm 1'] = torso @ M_rot(-2.2 * S(t, P, -1.2), 845, 395)
    wa = 4.0 * S(t, P, -0.7)
    m['Wing 1'] = torso @ M_rot(wa, 840, 345)
    m['wing 2'] = torso @ M_rot(-wa * 0.9, 640, 330)
    for k in HEAD: m[k] = head
    hair = {'Hair': (760, 215, 1.0, -1.6), 'Hair 2': (820, 180, 2.0, -1.9), 'hair 3': (800, 215, 2.5, -2.0),
            'hair 4': (790, 200, 3.0, -2.1), 'hair 5': (800, 190, 2.5, -2.2), 'cowlick': (845, 150, 5.0, -2.4)}
    for k, (x, y, a, ph) in hair.items(): m[k] = head @ M_rot(a * S(t, P, ph), x, y)
    hidden = {'EYE'} if (blink(t, 0.9) or blink(t, 2.35)) else set()
    return m, hidden


def fly_cfg(t):
    P = 1.0; p = TAU * t / P
    wing = math.sin(p + 0.35 * math.sin(p))
    bob = -10 * math.sin(p - 0.5) + 4 * S(t, T)
    body = M_tr(0, bob) @ M_rot(0.6 * S(t, T, 1.0), 610, 700)
    m = {k: body for k in ['Jacket 1', 'Jacket 2', 'Neck', 'Belt']}
    m['Paint Layer 6'] = body @ M_rot(9 * math.sin(p - 1.7), 674, 523)
    m['Pants'] = body @ M_rot(1.2 * math.sin(p - 1.4), 612, 695)
    m['Arm 1'] = body @ M_rot(2.5 * math.sin(p - 1.1), 505, 495)
    m['Arm 2'] = body @ M_rot(-2.5 * math.sin(p - 1.3), 700, 495)
    m['Wing 1'] = body @ M_rot(8 * wing, 680, 470)
    m['wing 2'] = body @ M_rot(-8 * math.sin(p - 0.12 + 0.35 * math.sin(p - 0.12)), 548, 478)
    head = body @ M_rot(1.0 * math.sin(p - 1.0) + 0.7 * S(t, T, 2.0), 625, 445)
    for k in HEAD: m[k] = head
    hair = {'Hair': (590, 340, 1.2, -1.5), 'Hair 2': (640, 300, 2.2, -1.8), 'hair 3': (620, 360, 2.5, -1.9),
            'hair 4': (600, 330, 3.0, -2.0), 'hair 5': (620, 320, 2.5, -2.1), 'cowlick': (650, 300, 5.0, -2.3)}
    for k, (x, y, a, ph) in hair.items(): m[k] = head @ M_rot(a * math.sin(p + ph), x, y)
    hidden = {'EYE'} if (blink(t, 0.55) or blink(t, 2.1)) else set()
    return m, hidden


# ---- shots: one-shot, ATK seconds, played on every card. Fire leaves the palm at RELEASE (= C# ShotRules.Release) ----
ATK = 0.8
RELEASE = 0.25


def _smooth(u): return u * u * (3 - 2 * u)


def _out(u): return 1 - (1 - u) ** 3   # fast start, soft landing


def _env(keys, snap_from):
    """Piecewise curve through (time, value) keys; the segment starting at snap_from eases out (a snap)."""
    def f(t):
        if t <= keys[0][0] or t >= keys[-1][0]: return 0.0
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1:
                u = (t - t0) / (t1 - t0)
                return a + (b - a) * (_out(u) if t0 == snap_from else _smooth(u))
        return 0.0
    return f


# palm: drawn back while the fire gathers, punched out on the release frame, eased home
push = _env([(0.0, 0.0), (0.06, -0.2), (0.22, -0.6), (RELEASE, 1.0), (0.34, 0.55), (0.72, 0.0)], 0.22)
# recoil of the blast through the body, starting on release
recoil = _env([(0.0, 0.0), (RELEASE, 0.0), (0.31, 1.0), (0.42, 0.6), (0.7, 0.0)], RELEASE)


def lag(f, t, d): return f(t - d)   # secondary motion follows a few frames late


STRIKE_ARM = {"shoot": "Paint Layer 6", "fly_shoot": "Paint Layer 6 (2)"}
HAND = {"shoot": (1300, 262), "fly_shoot": (985, 512)}   # just in front of the open palm: where the fire comes out


def attack_cfg(t):
    """Ground shot (attack .ora, same scale as the idle art): feet planted, palm drawn back, blast out, recoil."""
    k, r = push(t), recoil(t)
    k1, r1, r2 = lag(push, t, 0.03), lag(recoil, t, 0.03), lag(recoil, t, 0.06)
    m = {'Legs': M_scale(1, 1 - 0.01 * r, 790, 1000)}
    torso = M_tr(5 * k - 12 * r, 3 * r) @ M_rot(3 * k - 4 * r, 780, 560)
    for n in ('Shirt 1', 'shirt 2', 'Neck'): m[n] = torso
    m['Zipper'] = torso @ M_rot(12 * r1, 845, 370)
    m['Paint Layer 6'] = torso @ M_tr(16 * k, 0) @ M_rot(-3 * r, 880, 290)
    m['Arm 1'] = torso @ M_rot(-6 * k1 + 5 * r1, 640, 300)
    m['Wing 1'] = torso @ M_rot(-3 * k1 + 9 * r2, 870, 330)
    m['wing 2'] = torso @ M_rot(3 * k1 - 8 * r2, 740, 330)
    head = torso @ M_rot(-2.5 * r1, 790, 330)
    for n in HEAD: m[n] = head
    hair = {'Hair': (781, 210, 2.0), 'Hair 2': (841, 175, 3.5), 'hair 3': (821, 210, 4.0),
            'hair 4': (811, 195, 5.0), 'hair 5': (821, 185, 4.0), 'cowlick': (866, 145, 8.0)}
    for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(-a * r2, x, y)
    return m, set()


def fly_attack_cfg(t):
    """Fly shot (same canvas and body as the fly idle): palm drawn back, blast out, recoil pushes him back in the air."""
    k, r = push(t), recoil(t)
    k1, r1, r2 = lag(push, t, 0.03), lag(recoil, t, 0.03), lag(recoil, t, 0.06)
    body = M_tr(6 * k - 16 * r, -3 * r) @ M_rot(2 * k - 4 * r, 610, 700)
    m = {n: body for n in ('Jacket 1', 'Jacket 2', 'Neck', 'Belt')}
    m['Paint Layer 6'] = body @ M_rot(12 * r1, 674, 523)
    m['Paint Layer 6 (2)'] = body @ M_tr(14 * k, 0) @ M_rot(-3 * r, 665, 490)
    m['Pants'] = body @ M_rot(-5 * r1, 612, 695)
    m['Arm 1'] = body @ M_rot(6 * r1, 505, 495)
    m['Wing 1'] = body @ M_rot(-4 * k1 + 12 * r2, 680, 470)
    m['wing 2'] = body @ M_rot(4 * k1 - 12 * r2, 548, 478)
    head = body @ M_rot(-2 * r1, 625, 445)
    for n in HEAD: m[n] = head
    hair = {'Hair': (590, 340, 2.0), 'Hair 2': (640, 300, 3.5), 'hair 3': (620, 360, 4.0),
            'hair 4': (600, 330, 5.0), 'hair 5': (620, 320, 4.0), 'cowlick': (650, 300, 8.0)}
    for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(-a * r2, x, y)
    return m, set()


SHOT_CFG = {"shoot": attack_cfg, "fly_shoot": fly_attack_cfg}


# ---- hurts: one-shots played when a hit lands (C# HurtRules picks which). Each starts and ends on the drawn pose. ----
HURT_LIGHT, HURT_HEAVY, HURT_FLY = 0.6, 0.8, 0.6   # seconds (= C# HurtRules.*Time)
FLY_HURT_STRENGTH = {1: 0.35, 2: 0.6, 3: 0.8, 4: 1.0}   # fly_hurt_1..4: recoil by damage taken

# hit from the right (enemy side): snap back fast, small overshoot forward, settle
hit = _env([(0.0, 0.0), (0.05, 1.0), (0.17, -0.22), (0.3, 0.08), (0.5, 0.0)], 0.0)
# heavy: big snap, a second stagger beat, overshoot forward, settle
heavy_hit = _env([(0.0, 0.0), (0.05, 1.0), (0.14, 0.55), (0.23, 0.8), (0.42, -0.15), (0.58, 0.05), (0.75, 0.0)], 0.0)


def hurt_light_cfg(t):
    """Light damage .ora (same canvas and body as the idle): snaps back, head and hair whip, wings flare."""
    h, h1, h2, h3 = hit(t), hit(t - 0.03), hit(t - 0.05), hit(t - 0.08)
    m = {'legs': M_tr(-3 * h, 0) @ M_scale(1, 1 - 0.012 * h, 700, 1165)}
    torso = M_tr(-14 * h, 5 * h) @ M_rot(-4 * h, 700, 650)
    for n in ('Jacket', 'Neck'): m[n] = torso
    m['Zipper'] = torso @ M_rot(14 * h1, 797, 412)
    m['Arm 1'] = torso @ M_rot(-6 * h1, 870, 360)       # raised fist jerks up and back
    m['arm 2'] = torso @ M_rot(5 * h1, 560, 340)        # low arm swings out behind
    m['Wing 1'] = torso @ M_rot(-7 * h2, 850, 330)      # both wings flare up
    m['wing 2'] = torso @ M_rot(6 * h2, 640, 320)
    head = torso @ M_rot(-5 * h1, 770, 285)             # head snaps back
    for n in HEAD: m[n] = head
    hair = {'Hair': (760, 215, 2.0), 'Hair 2': (820, 180, 3.5), 'hair 3': (800, 215, 4.0),
            'hair 4': (790, 200, 5.0), 'hair 5': (800, 190, 4.0), 'cowlick': (845, 150, 8.0)}
    for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(a * h3, x, y)   # hair lags, whips toward the hit
    return m, set()


def hurt_heavy_cfg(t):
    """Heavy hurt .ora: thrown back with a second stagger beat; legs pivot on the planted front foot."""
    h, h1, h2, h3 = heavy_hit(t), heavy_hit(t - 0.03), heavy_hit(t - 0.05), heavy_hit(t - 0.09)
    m = {'Legs': M_tr(-6 * h, 0) @ M_rot(-2 * h, 905, 1090) @ M_scale(1, 1 - 0.015 * h, 905, 1090)}
    torso = M_tr(-26 * h, 8 * h) @ M_rot(-7 * h, 680, 620)
    for n in ('Shirt back', 'Shirt front', 'Neck'): m[n] = torso
    m['Arm 1'] = torso @ M_rot(10 * h1, 430, 390)       # flung arm swings out behind
    m['Arm 2'] = torso @ M_rot(-4 * h1, 720, 300)       # hand clutching the chest jolts
    m['Wing 1'] = torso @ M_rot(-11 * h2, 730, 300)     # wings flare hard
    m['wing 2'] = torso @ M_rot(10 * h2, 480, 320)
    head = torso @ M_rot(-9 * h1, 590, 240)             # head whips back
    for n in ('Face', 'Eye closed', 'eyebrow', 'Small hair neck'): m[n] = head
    hair = {'Hair 1': (520, 200, 3.0), 'hair 2': (560, 150, 5.0), 'hair 3': (520, 190, 6.0),
            'hair 4': (540, 180, 7.0), 'Cowlick': (580, 110, 12.0)}
    for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(a * h3, x, y)
    return m, set()


def fly_hurt_cfg(strength):
    """Fly light hit .ora (same canvas and body as the fly idle): knocked back in the air, legs trail, wings beat.
    strength scales every amplitude (fly_hurt_1..4)."""
    def cfg(t):
        k = strength
        h, h1, h2, h3 = hit(t) * k, hit(t - 0.03) * k, hit(t - 0.05) * k, hit(t - 0.08) * k
        body = M_tr(-22 * h, -6 * h) @ M_rot(-6 * h, 610, 700)
        m = {n: body for n in ('Jacket 1', 'Jacket 2', 'Neck', 'Belt')}
        m['Paint Layer 6'] = body @ M_rot(16 * h1, 674, 523)
        m['Pants'] = body @ M_rot(-8 * h1, 612, 695)        # legs lag: feet swing forward
        m['Arm 1'] = body @ M_rot(9 * h1, 505, 495)
        m['Arm 2'] = body @ M_rot(-8 * h1, 700, 495)
        m['Wing 1'] = body @ M_rot(-12 * h2, 680, 470)     # wings snap up, then beat to catch him
        m['wing 2'] = body @ M_rot(11 * h2, 548, 478)
        head = body @ M_rot(-7 * h1, 625, 445)
        for n in HEAD: m[n] = head
        hair = {'Hair': (590, 340, 2.5), 'Hair 2': (640, 300, 4.0), 'hair 3': (620, 360, 4.5),
                'hair 4': (600, 330, 5.5), 'hair 5': (620, 320, 4.5), 'cowlick': (650, 300, 9.0)}
        for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(a * h3, x, y)
        return m, set()
    return cfg


# ---- charge: one-shot on melee and dive cards (C# ChargeRules picks the cards, ChargeDash moves him across) ----
# The rig only animates the drawn lunge pose in place; the dash to the target and back is a code tween.
CHARGE = 0.8          # seconds (= C# ChargeRules.Length)
CONTACT = 0.3         # fist reaches the target (= C# ChargeRules.Contact)

# draw back: body coils, fist pulled in, wings lift
coil = _env([(0.0, 0.0), (0.12, 1.0), (0.2, 0.0)], -1)
# lunge: snaps out, stretched through the hit, eases back to the drawn pose
lunge = _env([(0.12, 0.0), (0.24, 1.0), (0.42, 0.75), (0.74, 0.0)], 0.12)
# impact on contact: jolt back, small overshoot, settle
jolt = _env([(CONTACT - 0.02, 0.0), (CONTACT + 0.02, 1.0), (0.42, -0.3), (0.56, 0.0)], CONTACT - 0.02)


def wingbeat(t):
    """Two quick beats after the hit, carrying him home."""
    end = CHARGE - 0.06    # settled before the last frame, so it hands over on the drawn pose
    if t < 0.4 or t > end: return 0.0
    u = (t - 0.4) / (end - 0.4)
    return math.sin(TAU * 2 * u) * (1 - u)


def charge_cfg(t):
    """Charge attack .ora (airborne lunge, fist forward): coil, snap out, punch on contact, wings beat him home."""
    c, l, j = coil(t), lunge(t), jolt(t)
    c1, l1, j1, j2 = coil(t - 0.03), lunge(t - 0.03), jolt(t - 0.03), jolt(t - 0.06)
    wb = wingbeat(t - 0.03)
    body = M_tr(-28 * c + 18 * l - 12 * j, 6 * c - 4 * l + 3 * j) @ M_rot(-4 * c + 3 * l - 2 * j, 900, 600)
    m = {n: body for n in ('jacket1', 'jacket2', 'shirt', 'Neck')}
    m['Zipper'] = body @ M_rot(-10 * l1 + 12 * j1, 1062, 613)
    m['arm1'] = body @ M_tr(-40 * c + 34 * l + 10 * j, 2 * c - 3 * l)             # punching arm: pulled in, then thrust
    m['arm2'] = body @ M_rot(8 * c1 - 10 * l1 + 6 * j1, 940, 440)                 # back fist swings with the body
    m['Pants'] = body @ M_rot(5 * c1 - 7 * l1 + 4 * j2, 930, 640)                 # legs trail behind
    m['Wing1'] = body @ M_rot(-10 * c1 + 12 * l1 + 6 * j2 + 9 * wb, 1010, 430)    # wings lift, sweep back, beat
    m['wing2'] = body @ M_rot(-8 * c1 + 9 * l1 + 5 * j2 + 7 * wb, 860, 400)
    head = body @ M_rot(3 * c1 - 2 * l1 - 4 * j1, 1140, 560)
    for n in HEAD: m[n] = head
    hair = {'Hair': (1090, 420, 2.0), 'Hair 2': (1230, 360, 3.5), 'hair 3': (1160, 450, 4.0),
            'hair 4': (1120, 400, 5.0), 'hair 5': (1160, 400, 4.0), 'cowlick': (1260, 370, 8.0)}
    for n, (x, y, a) in hair.items(): m[n] = head @ M_rot(a * (0.5 * l1 - j2), x, y)   # hair streams back, whips on the hit
    return m, set()


_META = os.path.join(os.path.dirname(os.path.abspath(__file__)), "redhawk_layers.json")
LAYERS = json.load(open(_META)) if os.path.exists(_META) else {}
