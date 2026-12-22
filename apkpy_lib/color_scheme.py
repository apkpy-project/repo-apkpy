"""A whole Material 3 palette from one colour.

    scheme("#3B6CF6")                       the light roles, as {"primary": "#..."}
    scheme("#3B6CF6", "vibrant", dark=True) another style, dark

Written in Python so the Previewer and the build get the same colours with
nothing to install. This is a port of Google's material-color-utilities
(Apache License 2.0, Copyright 2021-2023 Google LLC): CAM16, HCT, tonal
palettes and the Material dynamic colour roles. tests/features/test_color_scheme.py
compares it with the library that ships inside com.google.android.material.
"""

import math

SCHEMES = ("tonal_spot", "vibrant", "expressive", "neutral", "fidelity", "monochrome")

# --- small maths ---------------------------------------------------------------

_cbrt = getattr(math, "cbrt", lambda x: x ** (1.0 / 3.0) if x >= 0 else -((-x) ** (1.0 / 3.0)))

_SRGB_TO_XYZ = ((0.41233895, 0.35762064, 0.18051042),
                (0.2126, 0.7152, 0.0722),
                (0.01932141, 0.11916382, 0.95034478))
_WHITE = (95.047, 100.0, 108.883)
_XYZ_TO_CAM16RGB = ((0.401288, 0.650173, -0.051461),
                    (-0.250268, 1.204414, 0.045854),
                    (-0.002079, 0.048952, 0.953127))
_CAM16RGB_TO_XYZ = ((1.8620678, -1.0112547, 0.14918678),
                    (0.38752654, 0.62144744, -0.00897398),
                    (-0.0158415, -0.03412294, 1.0499644))
_SCALED_FROM_LINRGB = ((0.001200833568784504, 0.002389694492170889, 0.0002795742885861124),
                       (0.0005891086651375999, 0.0029785502573438758, 0.0003270666104008398),
                       (0.00010146692491640572, 0.0005364214359186694, 0.0032979401770712076))
_LINRGB_FROM_SCALED = ((1373.2198709594231, -1100.4251190754821, -7.278681089101213),
                       (-271.815969077903, 559.6580465940733, -32.46047482791194),
                       (1.9622899599665666, -57.173814538844006, 308.7233197812385))
_Y_FROM_LINRGB = (0.2126, 0.7152, 0.0722)


def _round(value):
    """Java's Math.round: halves go up, where Python's round goes to even."""
    return int(math.floor(value + 0.5))


def _sign(value):
    return -1.0 if value < 0 else (0.0 if value == 0 else 1.0)


def _lerp(start, stop, amount):
    return (1.0 - amount) * start + amount * stop


def _clamp(low, high, value):
    return low if value < low else (high if value > high else value)


def _degrees(value):
    value = math.fmod(value, 360.0)
    return value + 360.0 if value < 0 else value


def _times(row, matrix):
    return [row[0] * m[0] + row[1] * m[1] + row[2] * m[2] for m in matrix]


def _lab_f(t):
    e = 216.0 / 24389.0
    return _cbrt(t) if t > e else ((24389.0 / 27.0) * t + 16) / 116


def _lab_invf(ft):
    e = 216.0 / 24389.0
    cube = ft * ft * ft
    return cube if cube > e else (116 * ft - 16) / (24389.0 / 27.0)


def _y_from_lstar(lstar):
    return 100.0 * _lab_invf((lstar + 16.0) / 116.0)


def _lstar_from_y(y):
    return _lab_f(y / 100.0) * 116.0 - 16.0


def _linearized(component):
    normalized = component / 255.0
    if normalized <= 0.040449936:
        return normalized / 12.92 * 100.0
    return math.pow((normalized + 0.055) / 1.055, 2.4) * 100.0


def _delinearized(component):
    normalized = component / 100.0
    if normalized <= 0.0031308:
        value = normalized * 12.92
    else:
        value = 1.055 * math.pow(normalized, 1.0 / 2.4) - 0.055
    return int(_clamp(0, 255, _round(value * 255.0)))


def _rgb_of(argb):
    return (argb >> 16) & 255, (argb >> 8) & 255, argb & 255


def _argb(red, green, blue):
    return (255 << 24) | (red << 16) | (green << 8) | blue


def _argb_from_linrgb(linrgb):
    return _argb(_delinearized(linrgb[0]), _delinearized(linrgb[1]), _delinearized(linrgb[2]))


def _argb_from_lstar(lstar):
    component = _delinearized(_y_from_lstar(lstar))
    return _argb(component, component, component)


def _xyz(argb):
    red, green, blue = _rgb_of(argb)
    return _times((_linearized(red), _linearized(green), _linearized(blue)), _SRGB_TO_XYZ)


def _lstar_of(argb):
    return 116.0 * _lab_f(_xyz(argb)[1] / 100.0) - 16.0


def _lab(argb):
    x, y, z = _xyz(argb)
    fx, fy, fz = _lab_f(x / _WHITE[0]), _lab_f(y / _WHITE[1]), _lab_f(z / _WHITE[2])
    return 116.0 * fy - 16, 500.0 * (fx - fy), 200.0 * (fy - fz)


# --- how a colour looks --------------------------------------------------------

class _Viewing:

    def __init__(self, background_lstar):
        adapting = 200.0 / math.pi * _y_from_lstar(50.0) / 100.0
        surround = 2.0
        background_lstar = max(0.1, background_lstar)
        m = _XYZ_TO_CAM16RGB
        r_w = _WHITE[0] * m[0][0] + _WHITE[1] * m[0][1] + _WHITE[2] * m[0][2]
        g_w = _WHITE[0] * m[1][0] + _WHITE[1] * m[1][1] + _WHITE[2] * m[1][2]
        b_w = _WHITE[0] * m[2][0] + _WHITE[1] * m[2][1] + _WHITE[2] * m[2][2]
        f = 0.8 + surround / 10.0
        self.c = _lerp(0.59, 0.69, (f - 0.9) * 10.0) if f >= 0.9 else _lerp(0.525, 0.59, (f - 0.8) * 10.0)
        d = _clamp(0.0, 1.0, f * (1.0 - (1.0 / 3.6) * math.exp((-adapting - 42.0) / 92.0)))
        self.nc = f
        self.rgb_d = (d * (100.0 / r_w) + 1.0 - d, d * (100.0 / g_w) + 1.0 - d, d * (100.0 / b_w) + 1.0 - d)
        k = 1.0 / (5.0 * adapting + 1.0)
        k4 = k * k * k * k
        k4f = 1.0 - k4
        self.fl = k4 * adapting + 0.1 * k4f * k4f * _cbrt(5.0 * adapting)
        self.n = _y_from_lstar(background_lstar) / _WHITE[1]
        self.z = 1.48 + math.sqrt(self.n)
        self.nbb = 0.725 / math.pow(self.n, 0.2)
        self.ncb = self.nbb
        factors = (math.pow(self.fl * self.rgb_d[0] * r_w / 100.0, 0.42),
                   math.pow(self.fl * self.rgb_d[1] * g_w / 100.0, 0.42),
                   math.pow(self.fl * self.rgb_d[2] * b_w / 100.0, 0.42))
        rgb_a = [400.0 * v / (v + 27.13) for v in factors]
        self.aw = (2.0 * rgb_a[0] + rgb_a[1] + 0.05 * rgb_a[2]) * self.nbb
        self.fl_root = math.pow(self.fl, 0.25)


_DEFAULT = _Viewing(50.0)


class _Cam16:

    __slots__ = ("hue", "chroma", "j")

    def __init__(self, hue, chroma, j):
        self.hue, self.chroma, self.j = hue, chroma, j

    @classmethod
    def from_xyz(cls, x, y, z, vc=_DEFAULT):
        r_c = 0.401288 * x + 0.650173 * y - 0.051461 * z
        g_c = -0.250268 * x + 1.204414 * y + 0.045854 * z
        b_c = -0.002079 * x + 0.048952 * y + 0.953127 * z
        r_d, g_d, b_d = vc.rgb_d[0] * r_c, vc.rgb_d[1] * g_c, vc.rgb_d[2] * b_c
        r_af = math.pow(vc.fl * abs(r_d) / 100.0, 0.42)
        g_af = math.pow(vc.fl * abs(g_d) / 100.0, 0.42)
        b_af = math.pow(vc.fl * abs(b_d) / 100.0, 0.42)
        r_a = _sign(r_d) * 400.0 * r_af / (r_af + 27.13)
        g_a = _sign(g_d) * 400.0 * g_af / (g_af + 27.13)
        b_a = _sign(b_d) * 400.0 * b_af / (b_af + 27.13)
        a = (11.0 * r_a + -12.0 * g_a + b_a) / 11.0
        b = (r_a + g_a - 2.0 * b_a) / 9.0
        u = (20.0 * r_a + 20.0 * g_a + 21.0 * b_a) / 20.0
        p2 = (40.0 * r_a + 20.0 * g_a + b_a) / 20.0
        degrees = math.degrees(math.atan2(b, a))
        hue = degrees + 360.0 if degrees < 0 else (degrees - 360.0 if degrees >= 360 else degrees)
        ac = p2 * vc.nbb
        j = 100.0 * math.pow(ac / vc.aw, vc.c * vc.z)
        hue_prime = hue + 360 if hue < 20.14 else hue
        e_hue = 0.25 * (math.cos(math.radians(hue_prime) + 2.0) + 3.8)
        p1 = 50000.0 / 13.0 * e_hue * vc.nc * vc.ncb
        t = p1 * math.hypot(a, b) / (u + 0.305)
        alpha = math.pow(1.64 - math.pow(0.29, vc.n), 0.73) * math.pow(t, 0.9)
        return cls(hue, alpha * math.sqrt(j / 100.0), j)

    @classmethod
    def from_argb(cls, argb):
        x, y, z = _xyz(argb)
        return cls.from_xyz(x, y, z)

    def xyz_in(self, vc):
        alpha = 0.0 if self.chroma == 0.0 or self.j == 0.0 else self.chroma / math.sqrt(self.j / 100.0)
        t = math.pow(alpha / math.pow(1.64 - math.pow(0.29, vc.n), 0.73), 1.0 / 0.9)
        radians = math.radians(self.hue)
        e_hue = 0.25 * (math.cos(radians + 2.0) + 3.8)
        ac = vc.aw * math.pow(self.j / 100.0, 1.0 / vc.c / vc.z)
        p1 = e_hue * (50000.0 / 13.0) * vc.nc * vc.ncb
        p2 = ac / vc.nbb
        h_sin, h_cos = math.sin(radians), math.cos(radians)
        gamma = 23.0 * (p2 + 0.305) * t / (23.0 * p1 + 11.0 * t * h_cos + 108.0 * t * h_sin)
        a, b = gamma * h_cos, gamma * h_sin
        r_a = (460.0 * p2 + 451.0 * a + 288.0 * b) / 1403.0
        g_a = (460.0 * p2 - 891.0 * a - 261.0 * b) / 1403.0
        b_a = (460.0 * p2 - 220.0 * a - 6300.0 * b) / 1403.0
        out = []
        for adapted, discount in zip((r_a, g_a, b_a), vc.rgb_d):
            base = max(0.0, 27.13 * abs(adapted) / (400.0 - abs(adapted)))
            out.append(_sign(adapted) * (100.0 / vc.fl) * math.pow(base, 1.0 / 0.42) / discount)
        return _times(out, _CAM16RGB_TO_XYZ)


# --- from hue, chroma and tone to a colour --------------------------------------

_CRITICAL = [_linearized(i + 0.5) for i in range(255)]


def _radians(angle):
    return math.fmod(angle + math.pi * 8, math.pi * 2)


def _true_delinearized(component):
    normalized = component / 100.0
    if normalized <= 0.0031308:
        value = normalized * 12.92
    else:
        value = 1.055 * math.pow(normalized, 1.0 / 2.4) - 0.055
    return value * 255.0


def _adapt(component):
    af = math.pow(abs(component), 0.42)
    return _sign(component) * 400.0 * af / (af + 27.13)


def _hue_of(linrgb):
    scaled = _times(linrgb, _SCALED_FROM_LINRGB)
    r_a, g_a, b_a = _adapt(scaled[0]), _adapt(scaled[1]), _adapt(scaled[2])
    return math.atan2((r_a + g_a - 2.0 * b_a) / 9.0, (11.0 * r_a + -12.0 * g_a + b_a) / 11.0)


def _cyclic(a, b, c):
    return _radians(b - a) < _radians(c - a)


def _set_coordinate(source, coordinate, target, axis):
    t = (coordinate - source[axis]) / (target[axis] - source[axis])
    return [source[i] + (target[i] - source[i]) * t for i in range(3)]


def _vertex(y, n):
    k_r, k_g, k_b = _Y_FROM_LINRGB
    coord_a = 0.0 if n % 4 <= 1 else 100.0
    coord_b = 0.0 if n % 2 == 0 else 100.0
    if n < 4:
        g, b = coord_a, coord_b
        r = (y - g * k_g - b * k_b) / k_r
        return [r, g, b] if 0.0 <= r <= 100.0 else None
    if n < 8:
        b, r = coord_a, coord_b
        g = (y - r * k_r - b * k_b) / k_g
        return [r, g, b] if 0.0 <= g <= 100.0 else None
    r, g = coord_a, coord_b
    b = (y - r * k_r - g * k_g) / k_b
    return [r, g, b] if 0.0 <= b <= 100.0 else None


def _segment(y, target):
    left = right = None
    left_hue = right_hue = 0.0
    uncut = True
    for n in range(12):
        mid = _vertex(y, n)
        if mid is None:
            continue
        mid_hue = _hue_of(mid)
        if left is None:
            left, right, left_hue, right_hue = mid, mid, mid_hue, mid_hue
            continue
        if uncut or _cyclic(left_hue, mid_hue, right_hue):
            uncut = False
            if _cyclic(left_hue, target, mid_hue):
                right, right_hue = mid, mid_hue
            else:
                left, left_hue = mid, mid_hue
    return left, right


def _bisect(y, target):
    left, right = _segment(y, target)
    left_hue = _hue_of(left)
    for axis in range(3):
        if left[axis] == right[axis]:
            continue
        if left[axis] < right[axis]:
            l_plane = int(math.floor(_true_delinearized(left[axis]) - 0.5))
            r_plane = int(math.ceil(_true_delinearized(right[axis]) - 0.5))
        else:
            l_plane = int(math.ceil(_true_delinearized(left[axis]) - 0.5))
            r_plane = int(math.floor(_true_delinearized(right[axis]) - 0.5))
        for _ in range(8):
            if abs(r_plane - l_plane) <= 1:
                break
            m_plane = int(math.floor((l_plane + r_plane) / 2.0))
            mid = _set_coordinate(left, _CRITICAL[m_plane], right, axis)
            mid_hue = _hue_of(mid)
            if _cyclic(left_hue, target, mid_hue):
                right, r_plane = mid, m_plane
            else:
                left, left_hue, l_plane = mid, mid_hue, m_plane
    return [(left[i] + right[i]) / 2.0 for i in range(3)]


def _inverse_adapt(adapted):
    magnitude = abs(adapted)
    base = max(0.0, 27.13 * magnitude / (400.0 - magnitude))
    return _sign(adapted) * math.pow(base, 1.0 / 0.42)


def _by_j(hue, chroma, y):
    j = math.sqrt(y) * 11.0
    vc = _DEFAULT
    t_inner = 1 / math.pow(1.64 - math.pow(0.29, vc.n), 0.73)
    e_hue = 0.25 * (math.cos(hue + 2.0) + 3.8)
    p1 = e_hue * (50000.0 / 13.0) * vc.nc * vc.ncb
    h_sin, h_cos = math.sin(hue), math.cos(hue)
    for round_number in range(5):
        j_normalized = j / 100.0
        alpha = 0.0 if chroma == 0.0 or j == 0.0 else chroma / math.sqrt(j_normalized)
        t = math.pow(alpha * t_inner, 1.0 / 0.9)
        ac = vc.aw * math.pow(j_normalized, 1.0 / vc.c / vc.z)
        p2 = ac / vc.nbb
        gamma = 23.0 * (p2 + 0.305) * t / (23.0 * p1 + 11 * t * h_cos + 108.0 * t * h_sin)
        a, b = gamma * h_cos, gamma * h_sin
        r_a = (460.0 * p2 + 451.0 * a + 288.0 * b) / 1403.0
        g_a = (460.0 * p2 - 891.0 * a - 261.0 * b) / 1403.0
        b_a = (460.0 * p2 - 220.0 * a - 6300.0 * b) / 1403.0
        linrgb = _times((_inverse_adapt(r_a), _inverse_adapt(g_a), _inverse_adapt(b_a)),
                        _LINRGB_FROM_SCALED)
        if linrgb[0] < 0 or linrgb[1] < 0 or linrgb[2] < 0:
            return 0
        fnj = _Y_FROM_LINRGB[0] * linrgb[0] + _Y_FROM_LINRGB[1] * linrgb[1] + _Y_FROM_LINRGB[2] * linrgb[2]
        if fnj <= 0:
            return 0
        if round_number == 4 or abs(fnj - y) < 0.002:
            if linrgb[0] > 100.01 or linrgb[1] > 100.01 or linrgb[2] > 100.01:
                return 0
            return _argb_from_linrgb(linrgb)
        j = j - (fnj - y) * j / (2 * fnj)
    return 0


def _solve(hue, chroma, lstar):
    if chroma < 0.0001 or lstar < 0.0001 or lstar > 99.9999:
        return _argb_from_lstar(lstar)
    radians = _degrees(hue) / 180 * math.pi
    y = _y_from_lstar(lstar)
    exact = _by_j(radians, chroma, y)
    return exact if exact != 0 else _argb_from_linrgb(_bisect(y, radians))


class _Hct:

    __slots__ = ("argb", "hue", "chroma", "tone")

    def __init__(self, argb):
        cam = _Cam16.from_argb(argb)
        self.argb, self.hue, self.chroma, self.tone = argb, cam.hue, cam.chroma, _lstar_of(argb)

    @classmethod
    def of(cls, hue, chroma, tone):
        return cls(_solve(hue, chroma, tone))

    def seen_on(self, vc):
        cam = _Cam16.from_argb(self.argb)
        x, y, z = cam.xyz_in(vc)
        recast = _Cam16.from_xyz(x, y, z)
        return _Hct.of(recast.hue, recast.chroma, _lstar_from_y(y))


class _Palette:

    __slots__ = ("hue", "chroma")

    def __init__(self, hue, chroma):
        self.hue, self.chroma = hue, chroma

    def at(self, tone):
        return _Hct.of(self.hue, self.chroma, tone)


# --- colours people do not like, and the warm opposite of a colour --------------

def _fix_disliked(hct):
    disliked = (90.0 <= _round(hct.hue) <= 111.0 and _round(hct.chroma) > 16.0
                and _round(hct.tone) < 65.0)
    return _Hct.of(hct.hue, hct.chroma, 70.0) if disliked else hct


def _raw_temperature(hct):
    _l, a, b = _lab(hct.argb)
    hue = _degrees(math.degrees(math.atan2(b, a)))
    chroma = math.hypot(a, b)
    return -0.5 + 0.02 * math.pow(chroma, 1.07) * math.cos(math.radians(_degrees(hue - 50.0)))


def _between(angle, a, b):
    return a <= angle <= b if a < b else (a <= angle or angle <= b)


def _complement(source):
    by_hue = [_Hct.of(float(hue), source.chroma, source.tone) for hue in range(361)]
    temperature = {id(hct): _raw_temperature(hct) for hct in by_hue + [source]}
    ordered = sorted(by_hue + [source], key=lambda hct: temperature[id(hct)])
    coldest, warmest = ordered[0], ordered[-1]
    coldest_t, warmest_t = temperature[id(coldest)], temperature[id(warmest)]
    span = warmest_t - coldest_t
    from_cold = _between(source.hue, coldest.hue, warmest.hue)
    start = warmest.hue if from_cold else coldest.hue
    end = coldest.hue if from_cold else warmest.hue
    answer = by_hue[_round(source.hue)]
    relative = 0.5 if span == 0.0 else (temperature[id(source)] - coldest_t) / span
    wanted = 1.0 - relative
    smallest = 1000.0
    # A grey has one temperature all the way round, and no complement to find.
    for addend in (range(361) if span != 0.0 else ()):
        hue = _degrees(start + float(addend))
        if not _between(hue, start, end):
            continue
        possible = by_hue[_round(hue)]
        error = abs(wanted - (temperature[id(possible)] - coldest_t) / span)
        if error < smallest:
            smallest, answer = error, possible
    return answer


# --- contrast ------------------------------------------------------------------

def _ratio_of_ys(y1, y2):
    lighter = max(y1, y2)
    darker = y1 if lighter == y2 else y2
    return (lighter + 5.0) / (darker + 5.0)


def _ratio(t1, t2):
    return _ratio_of_ys(_y_from_lstar(t1), _y_from_lstar(t2))


def _lighter(tone, ratio):
    if tone < 0.0 or tone > 100.0:
        return -1.0
    dark_y = _y_from_lstar(tone)
    light_y = ratio * (dark_y + 5.0) - 5.0
    if light_y < 0.0 or light_y > 100.0:
        return -1.0
    real = _ratio_of_ys(light_y, dark_y)
    if real < ratio and abs(real - ratio) > 0.04:
        return -1.0
    value = _lstar_from_y(light_y) + 0.4
    return -1.0 if value < 0 or value > 100 else value


def _darker(tone, ratio):
    if tone < 0.0 or tone > 100.0:
        return -1.0
    light_y = _y_from_lstar(tone)
    dark_y = (light_y + 5.0) / ratio - 5.0
    if dark_y < 0.0 or dark_y > 100.0:
        return -1.0
    real = _ratio_of_ys(light_y, dark_y)
    if real < ratio and abs(real - ratio) > 0.04:
        return -1.0
    value = _lstar_from_y(dark_y) - 0.4
    return -1.0 if value < 0 or value > 100 else value


def _prefers_light(tone):
    return _round(tone) < 60


def _allows_light(tone):
    return _round(tone) <= 49


def _enable_light(tone):
    return 49.0 if _prefers_light(tone) and not _allows_light(tone) else tone


def _foreground(bg_tone, ratio):
    lighter = _lighter(bg_tone, ratio)
    lighter = 100.0 if lighter < 0.0 else lighter
    darker = max(0.0, _darker(bg_tone, ratio))
    lighter_ratio, darker_ratio = _ratio(lighter, bg_tone), _ratio(darker, bg_tone)
    if _prefers_light(bg_tone):
        negligible = (abs(lighter_ratio - darker_ratio) < 0.1
                      and lighter_ratio < ratio and darker_ratio < ratio)
        return lighter if lighter_ratio >= ratio or lighter_ratio >= darker_ratio or negligible else darker
    return darker if darker_ratio >= ratio or darker_ratio >= lighter_ratio else lighter


# --- one palette per role family, by style ---------------------------------------

_VIBRANT_HUES = (0.0, 41.0, 61.0, 101.0, 131.0, 181.0, 251.0, 301.0, 360.0)
_VIBRANT_SECONDARY = (18.0, 15.0, 10.0, 12.0, 15.0, 18.0, 15.0, 12.0, 12.0)
_VIBRANT_TERTIARY = (35.0, 30.0, 20.0, 25.0, 30.0, 35.0, 30.0, 25.0, 25.0)
_EXPRESSIVE_HUES = (0.0, 21.0, 51.0, 121.0, 151.0, 191.0, 271.0, 321.0, 360.0)
_EXPRESSIVE_SECONDARY = (45.0, 95.0, 45.0, 20.0, 45.0, 90.0, 45.0, 45.0, 45.0)
_EXPRESSIVE_TERTIARY = (120.0, 120.0, 20.0, 45.0, 20.0, 15.0, 20.0, 120.0, 120.0)


def _rotated(hue, hues, rotations):
    for i in range(len(hues) - 1):
        if hues[i] < hue < hues[i + 1]:
            return _degrees(hue + rotations[i])
    return hue


def _palettes(style, source):
    hue, chroma = source.hue, source.chroma
    if style == "tonal_spot":
        return (_Palette(hue, 36.0), _Palette(hue, 16.0), _Palette(_degrees(hue + 60.0), 24.0),
                _Palette(hue, 6.0), _Palette(hue, 8.0))
    if style == "vibrant":
        return (_Palette(hue, 200.0),
                _Palette(_rotated(hue, _VIBRANT_HUES, _VIBRANT_SECONDARY), 24.0),
                _Palette(_rotated(hue, _VIBRANT_HUES, _VIBRANT_TERTIARY), 32.0),
                _Palette(hue, 10.0), _Palette(hue, 12.0))
    if style == "expressive":
        return (_Palette(_degrees(hue + 240.0), 40.0),
                _Palette(_rotated(hue, _EXPRESSIVE_HUES, _EXPRESSIVE_SECONDARY), 24.0),
                _Palette(_rotated(hue, _EXPRESSIVE_HUES, _EXPRESSIVE_TERTIARY), 32.0),
                _Palette(_degrees(hue + 15.0), 8.0), _Palette(_degrees(hue + 15.0), 12.0))
    if style == "neutral":
        return (_Palette(hue, 12.0), _Palette(hue, 8.0), _Palette(hue, 16.0),
                _Palette(hue, 2.0), _Palette(hue, 2.0))
    if style == "monochrome":
        return tuple(_Palette(hue, 0.0) for _ in range(5))
    fixed = _fix_disliked(_complement(source))
    return (_Palette(hue, chroma), _Palette(hue, max(chroma - 32.0, chroma * 0.5)),
            _Palette(fixed.hue, fixed.chroma),
            _Palette(hue, chroma / 8.0), _Palette(hue, chroma / 8.0 + 4.0))


# --- the roles -------------------------------------------------------------------

class _Role:

    __slots__ = ("name", "family", "tone", "is_background", "behind", "second", "needs", "pair")

    def __init__(self, name, family, tone, is_background=False, behind=None, second=None,
                 needs=None, pair=None):
        self.name, self.family, self.tone = name, family, tone
        self.is_background, self.behind, self.second = is_background, behind, second
        self.needs, self.pair = needs, pair     # needs = contrast at level 0


class _Scheme:
    """One seed in one style, light or dark: every role's tone, worked out once."""

    def __init__(self, seed, style, dark):
        self.style, self.dark = style, dark
        self.source = _Hct(seed)
        primary, secondary, tertiary, neutral, variant = _palettes(style, self.source)
        self.palettes = {"primary": primary, "secondary": secondary, "tertiary": tertiary,
                         "neutral": neutral, "variant": variant, "error": _Palette(25.0, 84.0)}
        self.mono = style == "monochrome"
        self.fidelity = style == "fidelity"
        self.albers = _Viewing(30.0 if dark else 80.0)
        self.roles = _roles(self)
        self._tones = {}

    def pick(self, night, day):
        return night if self.dark else day

    def surface_for_contrast(self):
        return "surface_bright" if self.dark else "surface_dim"

    def perform_albers(self, before):
        seen = before.seen_on(self.albers)
        if _prefers_light(before.tone) and not _allows_light(seen.tone):
            return _enable_light(before.tone)
        return _enable_light(seen.tone)

    def tone(self, name):
        if name not in self._tones:
            self._tones[name] = self._solve(self.roles[name])
        return self._tones[name]

    def _solve(self, role):
        if role.pair is not None:
            return self._solve_pair(role)
        answer = role.tone()
        if role.behind is None:
            return answer
        bg_tone = self.tone(role.behind)
        wanted = role.needs
        if _ratio(bg_tone, answer) < wanted:
            answer = _foreground(bg_tone, wanted)
        if role.is_background and 50 <= answer < 60:
            answer = 49.0 if _ratio(49.0, bg_tone) >= wanted else 60.0
        if role.second is None:
            return answer
        # On two backgrounds: it has to read on both.
        other = self.tone(role.second)
        upper, lower = max(bg_tone, other), min(bg_tone, other)
        if _ratio(upper, answer) >= wanted and _ratio(lower, answer) >= wanted:
            return answer
        light = _lighter(upper, wanted)
        dark = _darker(lower, wanted)
        options = [value for value in (light, dark) if value != -1]
        if _prefers_light(bg_tone) or _prefers_light(other):
            return 100.0 if light == -1 else light
        if len(options) == 1:
            return options[0]
        return 0.0 if dark == -1 else dark

    def _solve_pair(self, role):
        first, second, delta, lighter_first, stay = (tuple(role.pair) + (False, False))[:5]
        # NEARER puts the first one by the surface; LIGHTER, on the light side.
        first_nearer = not lighter_first or not self.dark
        near = self.roles[first if first_nearer else second]
        far = self.roles[second if first_nearer else first]
        bg_tone = self.tone(role.behind)
        direction = 1 if self.dark else -1
        n_initial, f_initial = near.tone(), far.tone()
        n_tone = n_initial if _ratio(bg_tone, n_initial) >= near.needs else _foreground(bg_tone, near.needs)
        f_tone = f_initial if _ratio(bg_tone, f_initial) >= far.needs else _foreground(bg_tone, far.needs)
        if (f_tone - n_tone) * direction < delta:
            f_tone = _clamp(0.0, 100.0, n_tone + delta * direction)
            if (f_tone - n_tone) * direction < delta:
                n_tone = _clamp(0.0, 100.0, f_tone - delta * direction)
        if 50 <= n_tone < 60:
            if direction > 0:
                n_tone = 60.0
                f_tone = max(f_tone, n_tone + delta * direction)
            else:
                n_tone = 49.0
                f_tone = min(f_tone, n_tone + delta * direction)
        elif 50 <= f_tone < 60:
            if stay:
                if direction > 0:
                    n_tone = 60.0
                    f_tone = max(f_tone, n_tone + delta * direction)
                else:
                    n_tone = 49.0
                    f_tone = min(f_tone, n_tone + delta * direction)
            else:
                f_tone = 60.0 if direction > 0 else 49.0
        return n_tone if role.name == near.name else f_tone

    def colour(self, name):
        role = self.roles[name]
        palette = self.palettes[role.family]
        return _Hct.of(palette.hue, palette.chroma, self.tone(name)).argb


def _by_chroma(hue, chroma, tone, decreasing):
    answer = tone
    closest = _Hct.of(hue, chroma, tone)
    if closest.chroma < chroma:
        peak = closest.chroma
        while closest.chroma < chroma:
            answer += -1.0 if decreasing else 1.0
            possible = _Hct.of(hue, chroma, answer)
            if peak > possible.chroma:
                break
            if abs(possible.chroma - chroma) < 0.4:
                break
            if abs(possible.chroma - chroma) < abs(closest.chroma - chroma):
                closest = possible
            peak = max(peak, possible.chroma)
    return answer


def _roles(s):
    day_night = s.pick
    top = s.surface_for_contrast()
    found = {}

    def add(name, family, tone, **more):
        found[name] = _Role(name, family, tone if callable(tone) else (lambda value=tone: value), **more)

    # Surfaces.
    for name, night, day in (("background", 6.0, 98.0), ("surface", 6.0, 98.0),
                             ("surface_dim", 6.0, 87.0), ("surface_bright", 24.0, 98.0),
                             ("surface_container_lowest", 4.0, 100.0),
                             ("surface_container_low", 10.0, 96.0),
                             ("surface_container", 12.0, 94.0),
                             ("surface_container_high", 17.0, 92.0),
                             ("surface_container_highest", 22.0, 90.0)):
        add(name, "neutral", day_night(night, day), is_background=True)
    add("surface_variant", "variant", day_night(30.0, 90.0), is_background=True)
    add("inverse_surface", "neutral", day_night(90.0, 20.0))
    add("surface_tint", "primary", day_night(80.0, 40.0), is_background=True)
    add("shadow", "neutral", 0.0)
    add("scrim", "neutral", 0.0)

    # On surfaces.
    add("on_background", "neutral", day_night(90.0, 10.0), behind="background", needs=3.0)
    add("on_surface", "neutral", day_night(90.0, 10.0), behind=top, needs=7.0)
    add("on_surface_variant", "variant", day_night(80.0, 30.0), behind=top, needs=4.5)
    add("inverse_on_surface", "neutral", day_night(20.0, 95.0), behind="inverse_surface", needs=7.0)
    add("outline", "variant", day_night(60.0, 50.0), behind=top, needs=3.0)
    add("outline_variant", "variant", day_night(30.0, 80.0), behind=top, needs=1.0)

    # Primary.
    def primary_container():
        if s.fidelity:
            return s.perform_albers(s.source)
        if s.mono:
            return day_night(85.0, 25.0)
        return day_night(30.0, 90.0)

    def on_primary_container():
        if s.fidelity:
            return _foreground(s.roles["primary_container"].tone(), 4.5)
        if s.mono:
            return day_night(0.0, 100.0)
        return day_night(90.0, 10.0)

    primary_pair = ("primary_container", "primary", 15.0)
    add("primary", "primary", day_night(100.0, 0.0) if s.mono else day_night(80.0, 40.0),
        is_background=True, behind=top, needs=4.5, pair=primary_pair)
    add("on_primary", "primary", day_night(10.0, 90.0) if s.mono else day_night(20.0, 100.0),
        behind="primary", needs=7.0)
    add("primary_container", "primary", primary_container, is_background=True, behind=top,
        needs=1.0, pair=primary_pair)
    add("on_primary_container", "primary", on_primary_container, behind="primary_container", needs=7.0)
    add("inverse_primary", "primary", day_night(40.0, 80.0), behind="inverse_surface", needs=4.5)

    # Secondary.
    def secondary_container():
        initial = day_night(30.0, 90.0)
        if s.mono:
            return day_night(30.0, 85.0)
        if not s.fidelity:
            return initial
        palette = s.palettes["secondary"]
        answer = _by_chroma(palette.hue, palette.chroma, initial, not s.dark)
        return s.perform_albers(palette.at(answer))

    def on_secondary_container():
        if not s.fidelity:
            return day_night(90.0, 10.0)
        return _foreground(s.roles["secondary_container"].tone(), 4.5)

    secondary_pair = ("secondary_container", "secondary", 15.0)
    add("secondary", "secondary", day_night(80.0, 40.0), is_background=True, behind=top, needs=4.5,
        pair=secondary_pair)
    add("on_secondary", "secondary", day_night(10.0, 100.0) if s.mono else day_night(20.0, 100.0),
        behind="secondary", needs=7.0)
    add("secondary_container", "secondary", secondary_container, is_background=True, behind=top,
        needs=1.0, pair=secondary_pair)
    add("on_secondary_container", "secondary", on_secondary_container, behind="secondary_container",
        needs=7.0)

    # Tertiary.
    def tertiary_container():
        if s.mono:
            return day_night(60.0, 49.0)
        if not s.fidelity:
            return day_night(30.0, 90.0)
        palette = s.palettes["tertiary"]
        albers = s.perform_albers(palette.at(s.source.tone))
        return _fix_disliked(palette.at(albers)).tone

    def on_tertiary_container():
        if s.mono:
            return day_night(0.0, 100.0)
        if not s.fidelity:
            return day_night(90.0, 10.0)
        return _foreground(s.roles["tertiary_container"].tone(), 4.5)

    tertiary_pair = ("tertiary_container", "tertiary", 15.0)
    add("tertiary", "tertiary", day_night(90.0, 25.0) if s.mono else day_night(80.0, 40.0),
        is_background=True, behind=top, needs=4.5, pair=tertiary_pair)
    add("on_tertiary", "tertiary", day_night(10.0, 90.0) if s.mono else day_night(20.0, 100.0),
        behind="tertiary", needs=7.0)
    add("tertiary_container", "tertiary", tertiary_container, is_background=True, behind=top,
        needs=1.0, pair=tertiary_pair)
    add("on_tertiary_container", "tertiary", on_tertiary_container, behind="tertiary_container",
        needs=7.0)

    # Error.
    error_pair = ("error_container", "error", 15.0)
    add("error", "error", day_night(80.0, 40.0), is_background=True, behind=top, needs=4.5,
        pair=error_pair)
    add("on_error", "error", day_night(20.0, 100.0), behind="error", needs=7.0)
    add("error_container", "error", day_night(30.0, 90.0), is_background=True, behind=top,
        needs=1.0, pair=error_pair)
    add("on_error_container", "error", day_night(90.0, 10.0), behind="error_container", needs=7.0)

    # The same colour in light and dark.
    for family, fixed, dim, on, on_variant in (
            ("primary", (40.0, 90.0), (30.0, 80.0), (100.0, 10.0), (90.0, 30.0)),
            ("secondary", (80.0, 90.0), (70.0, 80.0), (10.0, 10.0), (25.0, 30.0)),
            ("tertiary", (40.0, 90.0), (30.0, 80.0), (100.0, 10.0), (90.0, 30.0))):
        pick = 0 if s.mono else 1
        names = family + "_fixed", family + "_fixed_dim"
        pair = (names[0], names[1], 10.0, True, True)
        add(names[0], family, fixed[pick], is_background=True, behind=top, needs=1.0, pair=pair)
        add(names[1], family, dim[pick], is_background=True, behind=top, needs=1.0, pair=pair)
        add("on_%s_fixed" % family, family, on[pick], behind=names[1], second=names[0], needs=7.0)
        add("on_%s_fixed_variant" % family, family, on_variant[pick], behind=names[1],
            second=names[0], needs=4.5)
    return found


ROLES = ("background", "on_background", "surface", "surface_dim", "surface_bright",
         "surface_container_lowest", "surface_container_low", "surface_container",
         "surface_container_high", "surface_container_highest", "on_surface",
         "surface_variant", "on_surface_variant", "inverse_surface", "inverse_on_surface",
         "outline", "outline_variant", "shadow", "scrim", "surface_tint",
         "primary", "on_primary", "primary_container", "on_primary_container", "inverse_primary",
         "secondary", "on_secondary", "secondary_container", "on_secondary_container",
         "tertiary", "on_tertiary", "tertiary_container", "on_tertiary_container",
         "error", "on_error", "error_container", "on_error_container",
         "primary_fixed", "primary_fixed_dim", "on_primary_fixed", "on_primary_fixed_variant",
         "secondary_fixed", "secondary_fixed_dim", "on_secondary_fixed", "on_secondary_fixed_variant",
         "tertiary_fixed", "tertiary_fixed_dim", "on_tertiary_fixed", "on_tertiary_fixed_variant")


def seed_int(colour):
    """#RRGGBB (or #RGB) as the number the colour maths work on."""
    text = str(colour).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(c + c for c in text)
    if len(text) != 6:
        raise ValueError("seed= is a colour like \"#3B6CF6\", not %r." % (colour,))
    try:
        return (255 << 24) | int(text, 16)
    except ValueError:
        raise ValueError("seed= is a colour like \"#3B6CF6\", not %r." % (colour,))


_MADE = {}


def scheme(seed, style="tonal_spot", dark=False):
    """{role: "#RRGGBB"} for this seed, style and side."""
    if style not in SCHEMES:
        raise ValueError("scheme=%r is not one of: %s." % (style, ", ".join(SCHEMES)))
    key = (seed_int(seed), style, bool(dark))
    if key not in _MADE:
        made = _Scheme(key[0], style, bool(dark))
        _MADE[key] = {name: "#%06X" % (made.colour(name) & 0xFFFFFF) for name in ROLES}
    return dict(_MADE[key])
