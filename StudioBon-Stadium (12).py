# ba_meta require api 9
from __future__ import annotations
import inspect
import babase
import random
import math
import bauiv1 as bui
import bascenev1 as bs
from os import listdir
from bascenev1lib import maps
from typing import TYPE_CHECKING
from bascenev1lib.actor import playerspaz
from bascenev1lib.actor.bomb import Bomb
from bascenev1lib.actor.flag import Flag
from bascenev1lib.gameutils import SharedObjects
from bascenev1lib.actor.zoomtext import ZoomText
from bascenev1lib.actor.playerspaz import PlayerSpaz
from bascenev1lib.actor.text import Text
from bascenev1lib.actor.spaz import Spaz
from bascenev1lib.actor.popuptext import PopupText
from bascenev1lib.actor.scoreboard import Scoreboard
from bascenev1lib.game.elimination import Icon
from bascenev1 import get_foreground_host_activity as ga
if TYPE_CHECKING:
    from typing import Any, Sequence, Dict, Type, List, Optional, Union


PITCH_L = 9.0
PITCH_W = 4.9
STRIPES = 11
LINE_T = 0.16
GOAL_W = 3.7
GOAL_H = 1.85
GOAL_D = 1.8
GOAL_GROW_W = 1.1
GOAL_GROW_H = 1.1
NET_CELL = 0.45
PEN_D, PEN_HW = 3.4, 3.9
GA_D, GA_HW = 1.3, 2.5
SPOT_D = 2.5
CIRCLE_R = 1.7
FLOOR_GREEN = (0.24, 0.53, 0.14)
GREEN_LIGHT = (0.28, 0.64, 0.16)
GREEN_DARK = (0.14, 0.45, 0.10)
WHITE = (1.0, 1.0, 1.0)
SOLID_POSTS = True
POST_TEXT_EM = 11.0
POST_GLYPH_LEN = 1.15
BAR_CHAR_ADV = 0.55
BAR_CHARS = 4
BAR_DY_EM = 0.42
SHADOW_Y = 0.02
SHADOW_PLAYER_D = 0.95
SHADOW_PLAYER_OP = 0.42
SHADOW_BALL_D = 0.72
SHADOW_BALL_OP = 0.50
SHADOW_POOL = 24
SHADOW_LAYERS = ((1.45, 0.16), (1.15, 0.20), (0.85, 0.26), (0.55, 0.34), (0.30, 0.40))
BOUND_X = 16.5
BOUND_Z = 5.6
BOUND_CEIL = 18.0
FORCE_PICKUP = True
NO_BOMBS = True
FORCE_DAMAGE = True
TEAM_NAMES = ('FCB', 'RMA')
WALL_DARK = 0.07
WALL_GLOW = (0.0, 0.32, 1.0)
WALL_GLOW_I = 0.38
NET_TH = 0.08
NET_MESH = 0.35
PITCH_LIGHT = 0.8
RUNOFF_X = 11.3


def _tvtext(txt, pos, scale=1.0, color=(1, 1, 1), h='center', flat=1.0,
            shadow=0.0, hatt='left', vatt='top', maxw=0.0):
    attrs = {
        'text': txt, 'position': pos, 'scale': scale, 'color': color,
        'h_align': h, 'v_align': 'center', 'h_attach': hatt,
        'v_attach': vatt, 'flatness': flat, 'shadow': shadow}
    if maxw:
        attrs['maxwidth'] = maxw
    return bs.newnode('text', attrs=attrs)


_ATTACH = {'topLeft': ('left', 'top'), 'center': ('center', 'center')}


class _Rect:

    def __init__(self, cx, cy, w, h, color, opacity=1.0,
                 attach='topLeft', pitch=16.0, gscale=1.1) -> None:
        self.img = None
        self.nodes = []
        self.items = []
        try:
            self.img = bs.newnode('image', attrs={
                'texture': bs.gettexture('white'), 'color': color,
                'attach': attach, 'position': (cx, cy), 'scale': (w, h),
                'opacity': opacity})
            self.items.append((self.img, (cx, cy)))
        except Exception:
            self.img = None
        if self.img is None:
            ha, va = _ATTACH.get(attach, ('left', 'top'))
            cols = max(1, int(round(w / pitch)))
            rows = max(1, int(round(h / pitch)))
            for a in range(cols):
                for b in range(rows):
                    x = cx - w / 2 + (a + 0.5) * w / cols
                    y = cy + h / 2 - (b + 0.5) * h / rows
                    n = _tvtext('\u2588', (x, y), gscale, color, flat=1.0,
                                hatt=ha, vatt=va)
                    self.nodes.append(n)
                    self.items.append((n, (x, y)))

    def set_color(self, color) -> None:
        try:
            if self.img is not None:
                self.img.color = color
            for n in self.nodes:
                n.color = color
        except Exception:
            pass


_GOLD = (1.0, 0.82, 0.2)
_NAVY = (0.03, 0.06, 0.16)


def _img_rect(cx, cy, w, h, color, opacity=1.0, attach='center'):
    try:
        return bs.newnode('image', attrs={
            'texture': bs.gettexture('white'), 'color': color,
            'attach': attach, 'position': (cx, cy), 'scale': (w, h),
            'opacity': opacity})
    except Exception:
        return None


def _img_circle(cx, cy, d, color, opacity=1.0, attach='center'):
    try:
        return bs.newnode('image', attrs={
            'texture': bs.gettexture('circle'), 'color': color,
            'attach': attach, 'position': (cx, cy), 'scale': (d, d),
            'opacity': opacity})
    except Exception:
        return None


def _img_named(tex, cx, cy, w, h, color, opacity=1.0, attach='center'):
    try:
        return bs.newnode('image', attrs={
            'texture': bs.gettexture(tex), 'color': color,
            'attach': attach, 'position': (cx, cy), 'scale': (w, h),
            'opacity': opacity})
    except Exception:
        return None


class Card:

    def __init__(self, attach='center') -> None:
        self.attach = attach
        self.frames = []
        self.pills = []
        self.items = []
        self.fx = []
        self.decor = []
        self._count = 0

    def peek(self) -> int:
        return self._count

    def _take(self, idx):
        if idx is None:
            idx = self._count
            self._count += 1
        return idx

    def frame(self, cx, cy, w, h, color):
        r = _Rect(cx, cy, w, h, color, attach=self.attach, pitch=34.0, gscale=2.3)
        self.frames.append((r, cx, cy, w, h))
        return r

    def pill_frame(self, cx, cy, w, h, color):
        m = w - h
        mid = _img_rect(cx, cy, m, h, color, attach=self.attach)
        cl = _img_circle(cx - m / 2, cy, h, color, attach=self.attach)
        cr = _img_circle(cx + m / 2, cy, h, color, attach=self.attach)
        if mid is None or cl is None or cr is None:
            for n in (mid, cl, cr):
                _kill_node(n)
            return self.frame(cx, cy, w, h, color)
        self.pills.append((mid, cl, cr, cx, cy, w, h))
        return None

    def rect(self, cx, cy, w, h, color, opacity=1.0, idx=None):
        r = _Rect(cx, cy, w, h, color, opacity, attach=self.attach)
        k = self._take(idx)
        for n, p in r.items:
            self.items.append((n, p, 'r', None, k))
        return r

    def text(self, txt, pos, scale, color, h='center', maxw=0.0, idx=None):
        ha, va = _ATTACH.get(self.attach, ('center', 'center'))
        n = _tvtext(txt, pos, scale, color, h=h, shadow=1.0,
                    hatt=ha, vatt=va, maxw=maxw)
        self.items.append((n, pos, 't', scale, self._take(idx)))
        return n

    def text3d(self, txt, pos, scale, color, h='center', maxw=0.0, depth=2):
        ref = self._count
        for k in range(depth, 0, -1):
            self.text(txt, (pos[0] + 1.4 * k, pos[1] - 1.4 * k), scale,
                      (0.0, 0.0, 0.08), h, maxw, idx=ref)
        return self.text(txt, pos, scale, color, h, maxw)

    def icon(self, icon, pos, size, idx=None):
        if not icon:
            return None
        try:
            img = bs.newnode('image', attrs={
                'texture': icon['texture'],
                'tint_texture': icon['tint_texture'],
                'tint_color': icon['tint_color'],
                'tint2_color': icon['tint2_color'],
                'attach': self.attach, 'position': pos,
                'scale': (size, size)})
        except Exception:
            return None
        self.items.append((img, pos, 'i', size, self._take(idx)))
        return img

    def badge(self, cx, cy, d, color, idx, opacity=1.0) -> None:
        n = _img_circle(cx, cy, d, color, opacity, self.attach)
        if n is not None:
            self.items.append((n, (cx, cy), 'i', d, idx))

    def decor_rect(self, cx, cy, w, h, color, op) -> None:
        n = _img_rect(cx, cy, w, h, color, 0.0, self.attach)
        if n is not None:
            self.decor.append((n, op))

    def decor_circle(self, cx, cy, d, color, op, tex='circle') -> None:
        n = _img_named(tex, cx, cy, d, d, color, 0.0, self.attach)
        if n is not None:
            self.decor.append((n, op))

    def flash(self, cx, cy, w, h) -> None:
        n = _img_rect(cx, cy, w + 14, h + 8, (1, 1, 1), 0.0, self.attach)
        if n is not None:
            self.fx.append((n, 'flash', (cx, cy, w, h)))

    def shine(self, cx, cy, w, h) -> None:
        n = _img_rect(cx - w / 2 - 30, cy, 38, h, (1, 1, 1), 0.0, self.attach)
        if n is not None:
            self.fx.append((n, 'shine', (cx, cy, w, h)))

    def shine_in(self, cx, cy, w, h) -> None:
        n = _img_rect(cx - w / 2 + h, cy, 30, h - 10, (1, 1, 1), 0.0, self.attach)
        if n is not None:
            self.fx.append((n, 'shine_in', (cx, cy, w, h)))

    @staticmethod
    def _slide(n, x, y, t0, hold_end, off) -> None:
        bs.animate_array(n, 'position', 2, {
            0.0: (x + off, y), t0: (x + off, y), t0 + 0.30: (x, y),
            hold_end: (x, y), hold_end + 0.22: (x + off, y)})

    def play(self, hold: float = 2.0) -> None:
        t_line, t_open = 0.18, 0.42
        hold_end = t_open + hold
        end = hold_end + 0.5
        doomed = []
        for r, _cx, _cy, _w, _h in self.frames:
            doomed.extend(n for n, _p in r.items)
        for pl in self.pills:
            doomed.extend(pl[:3])
        doomed.extend(it[0] for it in self.items)
        doomed.extend(f[0] for f in self.fx)
        doomed.extend(d[0] for d in self.decor)
        for n in doomed:
            bs.timer(end + 0.15, bs.Call(_kill_node, n))
        try:
            for r, cx, cy, w, h in self.frames:
                if r.img is not None:
                    r.img.scale = (1.0, 3.0)
                    bs.animate_array(r.img, 'scale', 2, {
                        0.0: (1.0, 3.0), t_line: (w, 3.0), t_open: (w, h),
                        hold_end: (w, h), hold_end + 0.22: (w, 3.0),
                        hold_end + 0.44: (1.0, 3.0)})
                else:
                    for n, (x, y) in r.items:
                        n.position = (x - 700, y)
                        self._slide(n, x, y, 0.0, hold_end, -700)
            for mid, cl, cr, cx, cy, w, h in self.pills:
                m = w - h
                mid.scale = (1.0, 3.0)
                for cap in (cl, cr):
                    cap.scale = (3.0, 3.0)
                    cap.position = (cx, cy)
                bs.animate_array(mid, 'scale', 2, {
                    0.0: (1.0, 3.0), t_line: (m, 3.0), t_open: (m, h),
                    hold_end: (m, h), hold_end + 0.22: (m, 3.0),
                    hold_end + 0.44: (1.0, 3.0)})
                for cap, sgn in ((cl, -1), (cr, 1)):
                    bs.animate_array(cap, 'scale', 2, {
                        0.0: (3.0, 3.0), t_line: (3.0, 3.0), t_open: (h, h),
                        hold_end: (h, h), hold_end + 0.22: (3.0, 3.0),
                        hold_end + 0.44: (3.0, 3.0)})
                    bs.animate_array(cap, 'position', 2, {
                        0.0: (cx, cy), t_line: (cx + sgn * m / 2, cy),
                        hold_end + 0.22: (cx + sgn * m / 2, cy),
                        hold_end + 0.44: (cx, cy)})
            for n, op in self.decor:
                bs.animate(n, 'opacity', {
                    0.0: 0.0, t_open - 0.06: 0.0, t_open + 0.14: op,
                    hold_end - 0.02: op, hold_end + 0.12: 0.0})
            for (n, (x, y), kind, info, idx) in self.items:
                t0 = t_line + 0.10 + 0.03 * (idx % 14)
                side = -1 if x < 0 else 1
                if kind == 't':
                    off = side * 90
                    n.scale = 0.0
                    n.position = (x + off, y)
                    bs.animate(n, 'scale', {
                        0: 0.0, t0: 0.0, t0 + 0.20: info * 1.25,
                        t0 + 0.34: info, hold_end + 0.02: info,
                        hold_end + 0.20: 0.0})
                    bs.animate_array(n, 'position', 2, {
                        0: (x + off, y), t0: (x + off, y), t0 + 0.34: (x, y)})
                elif kind == 'i':
                    n.scale = (0.0, 0.0)
                    bs.animate_array(n, 'scale', 2, {
                        0: (0, 0), t0: (0, 0),
                        t0 + 0.22: (info * 1.3, info * 1.3),
                        t0 + 0.38: (info, info), hold_end: (info, info),
                        hold_end + 0.20: (0, 0)})
                else:
                    off = side * 160
                    n.position = (x + off, y)
                    self._slide(n, x, y, t0, hold_end, off)
            for n, kind, (cx, cy, w, h) in self.fx:
                if kind == 'flash':
                    bs.animate(n, 'opacity', {
                        0: 0.0, t_open - 0.04: 0.0, t_open + 0.04: 0.7,
                        t_open + 0.40: 0.0})
                else:
                    if kind == 'shine_in':
                        x0, x1 = cx - w / 2 + h, cx + w / 2 - h
                    else:
                        x0, x1 = cx - w / 2 - 30, cx + w / 2 + 30
                    ts = t_open + 0.30
                    bs.animate_array(n, 'position', 2, {
                        0: (x0, cy), ts: (x0, cy), ts + 0.55: (x1, cy)})
                    bs.animate(n, 'opacity', {
                        0: 0.0, ts: 0.0, ts + 0.15: 0.35, ts + 0.40: 0.35,
                        ts + 0.55: 0.0})
        except Exception:
            babase.print_exception()


class GoalBanner:

    def __init__(self, name, team_idx, color, sa, sb, icon=None,
                 clock='') -> None:
        y0 = -235
        GOLD_L, GOLD_D = (1.0, 0.96, 0.66), (0.50, 0.34, 0.03)
        c = Card()
        c.frame(0, y0, 662, 112, _GOLD)
        c.frame(0, y0, 648, 98, _NAVY)
        for k, op in enumerate((0.34, 0.22, 0.12, 0.04)):
            c.decor_rect(0, y0 + 49 - 6.1 - k * 12.25, 648, 12.4,
                         (0.38, 0.52, 1.0), op)
        for k, op in enumerate((0.05, 0.16, 0.30, 0.46)):
            c.decor_rect(0, y0 - 49 + 6.1 + (3 - k) * 12.25, 648, 12.4,
                         (0.0, 0.0, 0.05), op)
        for k in range(9):
            c.decor_rect(-324 + 11 + 22 * k, y0, 22.5, 98, color,
                         0.52 * (1.0 - k / 9.0) ** 1.6)
        for band in range(5):
            xb = -150 + 60 * band
            for k in range(20):
                c.decor_rect(xb + k * 4.9, y0 - 46 + k * 4.9, 6, 6,
                             (1, 1, 1), 0.055)
        c.decor_rect(100, y0, 2, 98, (1, 1, 1), 0.10)
        c.decor_circle(100, y0, 70, (1, 1, 1), 0.17, 'circleOutline')
        c.decor_circle(100, y0, 7, (1, 1, 1), 0.30)
        c.decor_rect(0, y0 + 48, 648, 2, GOLD_L, 0.85)
        c.decor_rect(0, y0 - 48, 648, 2, (0.05, 0.04, 0.0), 0.60)
        c.decor_rect(0, y0 + 52.5, 662, 7, GOLD_L, 0.90)
        c.decor_rect(0, y0 - 52.5, 662, 7, GOLD_D, 0.95)
        c.decor_rect(-327.5, y0, 7, 112, (1.0, 0.88, 0.35), 0.45)
        c.decor_rect(327.5, y0, 7, 112, (0.80, 0.58, 0.08), 0.55)
        c.decor_rect(0, y0 - 61, 640, 8, (0, 0, 0), 0.35)
        c.decor_rect(0, y0 - 67, 590, 6, (0, 0, 0), 0.18)
        c.rect(-319, y0, 10, 98, color)
        ip = c.peek()
        c.rect(240, y0, 156, 80, _GOLD, idx=ip)
        c.rect(240, y0, 150, 74, (0.02, 0.02, 0.07))
        c.rect(240, y0 + 19, 150, 32, (1, 1, 1), 0.13, idx=ip)
        c.rect(240, y0 - 8, 112, 1.5, _GOLD, 0.8, idx=ip)
        if icon:
            ib = c.peek()
            c.badge(-262, y0, 92, _GOLD, ib)
            c.badge(-262, y0, 86, (0.03, 0.06, 0.16), ib)
            c.icon(icon, (-262, y0), 78)
        ig = c.peek()
        c.rect(-181, y0 + 17, 66, 2, _GOLD, 0.9, idx=ig)
        c.text3d('GOAL!', (-215, y0 + 29), 0.85, _GOLD, h='left')
        c.text3d(name, (-215, y0 - 8), 1.7, (1, 1, 1), h='left', maxw=300,
                 depth=3)
        c.text3d('%s  %d - %d  %s' % (TEAM_NAMES[0], sa, sb, TEAM_NAMES[1]),
                 (240, y0 + 8), 0.95, (1, 1, 1), maxw=140, depth=1)
        if clock:
            c.text(clock, (240, y0 - 20), 0.5, _GOLD)
        c.flash(0, y0, 662, 112)
        c.shine(0, y0, 662, 112)
        c.play(hold=2.0)


class HalfCard:

    def __init__(self, text='\u26bd 2nd Half') -> None:
        cx, cy = TVBoard.L + 190, -131
        c = Card(attach='topLeft')
        c.frame(cx, cy - 22, 120, 3, _GOLD)
        c.pill_frame(cx, cy, 198, 30, _GOLD)
        c.pill_frame(cx, cy, 192, 24, _NAVY)
        c.text(text, (cx, cy), 0.95, (1, 1, 1))
        c.shine_in(cx, cy, 192, 24)
        c.play(hold=2.8)


class StatsBars:

    W, H = 640, 30
    Y1, Y2 = -302, -338

    @staticmethod
    def _dress(c, y, W, H, glow=None, shadow=False) -> None:
        m = W - H
        c.decor_rect(0, y + 6.5, m - 20, 12, (1, 1, 1), 0.15)
        c.decor_rect(0, y - 8, m - 20, 10, (0, 0, 0.05), 0.32)
        c.decor_rect(0, y + (H + 6) / 2 - 1.5, m, 2, (1.0, 0.96, 0.66), 0.90)
        c.decor_rect(0, y - (H + 6) / 2 + 1.5, m, 2, (0.50, 0.34, 0.03), 0.90)
        if glow is not None:
            for side, col in ((-1, glow[0]), (1, glow[1])):
                for k, op in enumerate((0.42, 0.30, 0.20, 0.12, 0.06, 0.02)):
                    c.decor_rect(side * (m / 2 - 12 - 20 * k), y, 20.5,
                                 H - 6, col, op)
        if shadow:
            c.decor_rect(0, y - H / 2 - 6, 560, 5, (0, 0, 0), 0.30)

    def __init__(self, colors, scores, poss, tops, clock='') -> None:
        W, H = self.W, self.H
        c = Card()
        c.pill_frame(0, self.Y1, W + 6, H + 6, _GOLD)
        c.pill_frame(0, self.Y1, W, H, _NAVY)
        self._dress(c, self.Y1, W, H, glow=colors)
        total = float(poss[0] + poss[1])
        p0 = int(round(100.0 * poss[0] / total)) if total > 0 else 50
        p1 = 100 - p0
        y = self.Y1
        c.text3d(TEAM_NAMES[0], (-282, y), 0.8, (1, 1, 1), depth=1)
        c.text3d(str(scores[0]), (-244, y), 1.15, _GOLD)
        c.text3d('%d%%' % p0, (-206, y), 0.75, (1, 1, 1), depth=1)
        bw = 340.0
        w0 = bw * p0 / 100.0
        ib = c.peek()
        c.rect(0, y, bw + 8, 17, _GOLD, idx=ib)
        c.rect(0, y, bw + 4, 13, (0.02, 0.03, 0.10))
        if w0 > 2:
            i0 = c.peek()
            c.rect(-bw / 2 + w0 / 2, y, w0, 10, colors[0])
            c.rect(-bw / 2 + w0 / 2, y + 2.6, w0, 3.5, (1, 1, 1), 0.32, idx=i0)
        if bw - w0 > 2:
            i1 = c.peek()
            c.rect(bw / 2 - (bw - w0) / 2, y, bw - w0, 10, colors[1])
            c.rect(bw / 2 - (bw - w0) / 2, y + 2.6, bw - w0, 3.5, (1, 1, 1),
                   0.32, idx=i1)
        c.rect(-bw / 2 + w0, y, 2.5, 17, (1, 1, 1), 0.95, idx=c.peek())
        c.text3d('%d%%' % p1, (206, y), 0.75, (1, 1, 1), depth=1)
        c.text3d(str(scores[1]), (244, y), 1.15, _GOLD)
        c.text3d(TEAM_NAMES[1], (282, y), 0.8, (1, 1, 1), depth=1)
        c.shine_in(0, y, W, H)
        c.play(hold=4.5)
        if tops[0] is None and tops[1] is None:
            return
        bs.timer(0.16, bs.Call(self._bar2, colors, tops))

    def _bar2(self, colors, tops) -> None:
        W, H, y = self.W, self.H, self.Y2
        c = Card()
        c.pill_frame(0, y, W + 6, H + 6, _GOLD)
        c.pill_frame(0, y, W, H, _NAVY)
        glow = [colors[0] if tops[0] is not None else (0.05, 0.08, 0.2),
                colors[1] if tops[1] is not None else (0.05, 0.08, 0.2)]
        self._dress(c, y, W, H, glow=glow, shadow=True)
        c.text3d('TOP SCORER', (0, y), 0.5, _GOLD, depth=1)
        for side, top in ((-1, tops[0]), (1, tops[1])):
            if top is None:
                continue
            name, info = top
            c.rect(side * 312, y, 5, 22, colors[0 if side < 0 else 1])
            if info.get('icon'):
                ib = c.peek()
                c.badge(side * 286, y, 31, _GOLD, ib)
                c.badge(side * 286, y, 28, (0.03, 0.06, 0.16), ib)
                c.icon(info.get('icon'), (side * 286, y), 26)
            c.text3d(name, (side * 266, y), 0.85, (1, 1, 1),
                     h='left' if side < 0 else 'right', maxw=150, depth=1)
            c.text3d('x%d' % info['n'], (side * 92, y), 0.9, _GOLD, depth=1)
        c.shine_in(0, y, W, H)
        c.play(hold=4.3)


class FinalCard:

    def __init__(self, colors, scores, poss, tops) -> None:
        cy = 15
        GOLD_L, GOLD_D = (1.0, 0.96, 0.66), (0.50, 0.34, 0.03)
        a, b = scores
        win = 0 if a > b else (1 if b > a else None)
        c = Card()
        c.frame(0, cy, 760, 340, _GOLD)
        c.frame(0, cy, 746, 326, _NAVY)
        for k, op in enumerate((0.34, 0.22, 0.12, 0.04)):
            c.decor_rect(0, cy + 163 - 20.4 - k * 40.75, 746, 41,
                         (0.38, 0.52, 1.0), op)
        for k, op in enumerate((0.05, 0.16, 0.30, 0.46)):
            c.decor_rect(0, cy - 163 + 20.4 + (3 - k) * 40.75, 746, 41,
                         (0.0, 0.0, 0.05), op)
        for k in range(12):
            op = 0.50 * (1.0 - k / 12.0) ** 1.6
            c.decor_rect(-373 + 13 + 26 * k, cy, 26.5, 326, colors[0], op)
            c.decor_rect(373 - 13 - 26 * k, cy, 26.5, 326, colors[1], op)
        for d, op in ((300, 0.035), (240, 0.04), (180, 0.045), (120, 0.05)):
            c.decor_circle(0, cy, d, (0.6, 0.75, 1.0), op)
        for band in range(5):
            xb = -360 + 100 * band
            for k in range(40):
                x = xb + k * 8
                if abs(x) < 366:
                    c.decor_rect(x, cy - 160 + k * 8, 10, 10, (1, 1, 1), 0.045)
        c.decor_rect(0, cy, 2, 326, (1, 1, 1), 0.09)
        c.decor_circle(0, cy, 212, (1, 1, 1), 0.12, 'circleOutline')
        c.decor_circle(0, cy, 9, (1, 1, 1), 0.30)
        for sd in (-1, 1):
            c.decor_rect(sd * 248, cy, 2, 190, (1, 1, 1), 0.10)
            c.decor_rect(sd * 310.5, cy + 95, 125, 2, (1, 1, 1), 0.10)
            c.decor_rect(sd * 310.5, cy - 95, 125, 2, (1, 1, 1), 0.10)
            c.decor_rect(sd * 321, cy, 2, 96, (1, 1, 1), 0.10)
            c.decor_rect(sd * 347, cy + 48, 52, 2, (1, 1, 1), 0.10)
            c.decor_rect(sd * 347, cy - 48, 52, 2, (1, 1, 1), 0.10)
        c.decor_rect(0, cy + 143, 746, 38, (0.0, 0.0, 0.05), 0.55)
        c.decor_rect(0, cy + 123.5, 746, 2, GOLD_L, 0.80)
        c.decor_rect(0, cy - 76, 640, 2, GOLD_L, 0.55)
        c.decor_rect(0, cy + 162, 746, 2, GOLD_L, 0.85)
        c.decor_rect(0, cy - 162, 746, 2, (0.05, 0.04, 0.0), 0.60)
        c.decor_rect(0, cy + 166.5, 760, 7, GOLD_L, 0.90)
        c.decor_rect(0, cy - 166.5, 760, 7, GOLD_D, 0.95)
        c.decor_rect(-376.5, cy, 7, 340, (1.0, 0.88, 0.35), 0.45)
        c.decor_rect(376.5, cy, 7, 340, (0.80, 0.58, 0.08), 0.55)
        c.decor_rect(0, cy - 179, 720, 8, (0, 0, 0), 0.35)
        c.decor_rect(0, cy - 185, 650, 6, (0, 0, 0), 0.18)
        c.text3d('FULL TIME', (0, cy + 143), 1.5, _GOLD, depth=3)
        for side, ti in ((-1, 0), (1, 1)):
            x, yb = side * 250, cy + 35
            ib = c.peek()
            if win == ti:
                c.badge(x, yb, 124, _GOLD, ib, 0.35)
            c.badge(x, yb, 104, _GOLD, ib)
            c.badge(x, yb, 96, colors[ti], ib)
            c.badge(x, yb + 14, 62, (1, 1, 1), ib, 0.16)
            c.text3d(TEAM_NAMES[ti], (x, yb), 1.5, (1, 1, 1), depth=2)
        c.text3d('%d - %d' % (a, b), (0, cy + 35), 3.8, (1, 1, 1), depth=5)
        c.text('FINAL SCORE', (0, cy - 34), 0.55, _GOLD)
        if win is None:
            c.text3d('DRAW', (0, cy - 58), 1.2, (0.88, 0.92, 1.0), depth=2)
        else:
            c.text3d('%s WINS' % TEAM_NAMES[win], (0, cy - 58), 1.2, _GOLD,
                     depth=2)
            ir = c.peek()
            c.rect(win * 500 - 250, cy - 32, 134, 24, _GOLD, idx=ir)
            c.rect(win * 500 - 250, cy - 32, 128, 18, (0.03, 0.06, 0.16),
                   idx=ir)
            c.text('WINNER', (win * 500 - 250, cy - 32), 0.62, _GOLD)
        total = float(poss[0] + poss[1])
        p0 = int(round(100.0 * poss[0] / total)) if total > 0 else 50
        p1 = 100 - p0
        c.text('BALL POSSESSION', (0, cy - 88), 0.5, _GOLD)
        yp, bw = cy - 108, 400.0
        w0 = bw * p0 / 100.0
        c.text3d('%d%%' % p0, (-248, yp), 0.9, (1, 1, 1), depth=1)
        ib = c.peek()
        c.rect(0, yp, bw + 8, 17, _GOLD, idx=ib)
        c.rect(0, yp, bw + 4, 13, (0.02, 0.03, 0.10))
        if w0 > 2:
            i0 = c.peek()
            c.rect(-bw / 2 + w0 / 2, yp, w0, 10, colors[0])
            c.rect(-bw / 2 + w0 / 2, yp + 2.6, w0, 3.5, (1, 1, 1), 0.32,
                   idx=i0)
        if bw - w0 > 2:
            i1 = c.peek()
            c.rect(bw / 2 - (bw - w0) / 2, yp, bw - w0, 10, colors[1])
            c.rect(bw / 2 - (bw - w0) / 2, yp + 2.6, bw - w0, 3.5,
                   (1, 1, 1), 0.32, idx=i1)
        c.rect(-bw / 2 + w0, yp, 2.5, 17, (1, 1, 1), 0.95, idx=c.peek())
        c.text3d('%d%%' % p1, (248, yp), 0.9, (1, 1, 1), depth=1)
        if tops[0] is not None or tops[1] is not None:
            ys = cy - 140
            c.text('TOP SCORER', (0, ys), 0.5, _GOLD)
            for side, top in ((-1, tops[0]), (1, tops[1])):
                if top is None:
                    continue
                name, info = top
                c.rect(side * 364, ys, 5, 22, colors[0 if side < 0 else 1])
                if info.get('icon'):
                    ik = c.peek()
                    c.badge(side * 338, ys, 33, _GOLD, ik)
                    c.badge(side * 338, ys, 30, (0.03, 0.06, 0.16), ik)
                    c.icon(info.get('icon'), (side * 338, ys), 28)
                c.text3d(name, (side * 316, ys), 0.9, (1, 1, 1),
                         h='left' if side < 0 else 'right', maxw=190, depth=1)
                c.text3d('x%d' % info['n'], (side * 118, ys), 0.95, _GOLD,
                         depth=1)
        c.flash(0, cy, 760, 340)
        c.shine(0, cy, 760, 340)
        c.play(hold=2.0)


def _kill_node(node) -> None:
    try:
        if node:
            node.delete()
    except Exception:
        pass


def _strip(cx, cy, w, h, color, opacity=1.0):
    try:
        return bs.newnode('image', attrs={
            'texture': bs.gettexture('white'), 'color': color,
            'attach': 'topLeft', 'position': (cx, cy), 'scale': (w, h),
            'opacity': opacity})
    except Exception:
        return None


def _mix(c1, c2, t):
    return (c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t,
            c1[2] + (c2[2] - c1[2]) * t)


class _Grad:

    def __init__(self, cx, cy, w, h, top, bottom, n=4, opacity=1.0) -> None:
        self.nodes = []
        self.items = []
        self.flat = None
        self.n = n
        sh = h / float(n)
        for i in range(n):
            y = cy + h / 2 - sh * (i + 0.5)
            node = _strip(cx, y, w, sh + 0.8,
                          _mix(top, bottom, i / float(max(1, n - 1))), opacity)
            if node is None:
                break
            self.nodes.append(node)
            self.items.append((node, (cx, y)))
        if not self.nodes:
            self.flat = _Rect(cx, cy, w, h, _mix(top, bottom, 0.5), opacity)
            self.items = list(self.flat.items)

    def set_pair(self, top, bottom) -> None:
        try:
            if self.flat is not None:
                self.flat.set_color(_mix(top, bottom, 0.5))
                return
            for i, node in enumerate(self.nodes):
                node.color = _mix(top, bottom, i / float(max(1, self.n - 1)))
        except Exception:
            pass


class TVBoard:

    L, YC = 14, -72
    GOLD_T, GOLD_B = (1.0, 0.94, 0.58), (0.74, 0.50, 0.06)
    BODY_T, BODY_B = (0.16, 0.22, 0.52), (0.02, 0.03, 0.14)
    BOX_T, BOX_B = (1.0, 1.0, 1.0), (0.70, 0.74, 0.86)
    HI_T, HI_B = (1.0, 0.92, 0.45), (0.95, 0.70, 0.08)
    LIVE = (0.30, 1.0, 0.42)

    def __init__(self, names, colors, timed: bool) -> None:
        L, yc = self.L, self.YC
        self.items = []

        def G(cx, cy, w, h, top, bottom, n=4, op=1.0):
            g = _Grad(cx, cy, w, h, top, bottom, n, op)
            self.items.extend(g.items)
            return g

        def T(txt, pos, scale, col, shadow=0.0):
            n = _tvtext(txt, pos, scale, col, shadow=shadow)
            self.items.append((n, pos))
            return n

        def T3(txt, pos, scale, col, depth=3):
            layers = []
            for k in range(depth, 0, -1):
                layers.append(T(txt, (pos[0] + k * 1.3, pos[1] - k * 1.3),
                                scale, (0.0, 0.0, 0.06)))
            layers.append(T(txt, pos, scale, col))
            return layers

        for off, op in ((3, 0.40), (6, 0.22), (9, 0.10)):
            sh = _strip(L + 190 + off, yc - off - 1, 380, 70, (0, 0, 0), op)
            if sh is not None:
                self.items.append((sh, (L + 190 + off, yc - off - 1)))
        G(L + 190, yc, 380, 70, self.GOLD_T, self.GOLD_B, 5)
        G(L + 190, yc, 374, 62, self.BODY_T, self.BODY_B, 7)
        gloss = _strip(L + 190, yc + 17, 374, 26, (1, 1, 1), 0.10)
        if gloss is not None:
            self.items.append((gloss, (L + 190, yc + 17)))
        G(L + 50, yc, 92, 56, (0.20, 0.20, 0.26), (0.0, 0.0, 0.0), 4)
        G(L + 103, yc, 8, 56, colors[0], _mix(colors[0], (0, 0, 0), 0.5), 3)
        G(L + 371, yc, 8, 56, colors[1], _mix(colors[1], (0, 0, 0), 0.5), 3)
        for cx in (205, 268):
            sh = _strip(L + cx + 2, yc - 3, 42, 48, (0, 0, 0), 0.45)
            if sh is not None:
                self.items.append((sh, (L + cx + 2, yc - 3)))
        self.box_a = G(L + 205, yc, 40, 46, self.BOX_T, self.BOX_B, 4)
        self.box_b = G(L + 268, yc, 40, 46, self.BOX_T, self.BOX_B, 4)
        clk = T3('00:00', (L + 50, yc + 9), 1.15, (1, 1, 1), 2)
        self.clock = clk[-1]
        self._clock_layers = clk
        self.half = T('1ST HALF' if timed else 'LIVE',
                      (L + 50, yc - 17), 0.42, (1.0, 0.82, 0.2), 1.0)
        T3(names[0], (L + 150, yc), 1.4, (1, 1, 1))
        T3(names[1], (L + 330, yc), 1.4, (1, 1, 1))
        T('-', (L + 236, yc), 1.5, (1.0, 0.82, 0.2), 0.0)
        ink = (0.04, 0.06, 0.20)
        sa = [T('0', (L + 205 + 1.6, yc - 1.6), 1.95, (0.55, 0.60, 0.78)),
              T('0', (L + 205, yc), 1.95, ink)]
        sb = [T('0', (L + 268 + 1.6, yc - 1.6), 1.95, (0.55, 0.60, 0.78)),
              T('0', (L + 268, yc), 1.95, ink)]
        self._sa, self._sb = sa, sb
        self.sa, self.sb = sa[-1], sb[-1]
        self._a = self._b = 0
        self._live_tag()
        self._intro()
        self._shine_timer = bs.Timer(8.0, bs.WeakCall(self._shine), repeat=True)
        bs.timer(2.4, bs.WeakCall(self._shine))

    def _live_tag(self) -> None:
        L = self.L
        DOT = '\u25cf'
        halo = (0.1, 0.9, 0.25, 0.30)
        offs = ((-1.6, 0), (1.6, 0), (0, -1.6), (0, 1.6),
                (-1.2, -1.2), (1.2, 1.2), (-1.2, 1.2), (1.2, -1.2))
        try:
            live_pos, dot_pos = (L + 22, -15), (L + 10, -15)
            for dx, dy in offs:
                p = (live_pos[0] + dx, live_pos[1] + dy)
                n = _tvtext('Live', p, 0.95, halo, h='left', flat=1.0)
                self.items.append((n, p))
            live = _tvtext('Live', live_pos, 0.95, self.LIVE, h='left',
                           flat=1.0, shadow=0.0)
            self.items.append((live, live_pos))
            bs.animate_array(live, 'color', 3, {
                0.0: self.LIVE, 0.7: (0.80, 1.0, 0.85), 1.4: self.LIVE},
                loop=True)
            blink = []
            for dx, dy in offs:
                p = (dot_pos[0] + dx, dot_pos[1] + dy)
                n = _tvtext(DOT, p, 0.95, halo, h='center', flat=1.0)
                self.items.append((n, p))
                blink.append(n)
            dot = _tvtext(DOT, dot_pos, 0.95, self.LIVE, h='center',
                          flat=1.0, shadow=0.0)
            self.items.append((dot, dot_pos))
            blink.append(dot)
            for n in blink:
                bs.animate(n, 'scale', {
                    0.0: 0.95, 0.55: 0.95, 0.65: 0.0001, 1.05: 0.0001,
                    1.15: 0.95}, loop=True)
        except Exception:
            babase.print_exception()

    def _intro(self) -> None:
        try:
            for n, (x, y) in self.items:
                delay = max(0.0, (x - self.L) / 380.0) * 0.40
                n.position = (x - 480, y)
                bs.animate_array(n, 'position', 2, {
                    0.0: (x - 480, y), delay: (x - 480, y),
                    delay + 0.42: (x + 12, y), delay + 0.56: (x, y)})
        except Exception:
            babase.print_exception()

    def _shine(self) -> None:
        try:
            L, yc = self.L, self.YC
            n = _strip(L - 30, yc, 28, 62, (1, 1, 1), 0.0)
            if n is None:
                return
            bs.animate_array(n, 'position', 2, {
                0.0: (L - 30, yc), 0.9: (L + 410, yc)})
            bs.animate(n, 'opacity', {0.0: 0.0, 0.15: 0.38, 0.75: 0.38,
                                      0.9: 0.0})
            bs.timer(1.0, bs.Call(_kill_node, n))
        except Exception:
            pass

    def set_scores(self, a: int, b: int) -> None:
        for layers, box, new, old in ((self._sa, self.box_a, a, self._a),
                                      (self._sb, self.box_b, b, self._b)):
            try:
                for node in layers:
                    node.text = str(new)
                if new != old:
                    for node in layers:
                        bs.animate(node, 'scale', {0: 3.4, 0.45: 1.95})
                    box.set_pair(self.HI_T, self.HI_B)
                    bs.timer(3.0, bs.Call(box.set_pair, self.BOX_T,
                                          self.BOX_B))
            except Exception:
                pass
        self._a, self._b = a, b

    def set_time(self, seconds, label: str) -> None:
        seconds = max(0, int(seconds))
        try:
            t = '%02d:%02d' % (seconds // 60, seconds % 60)
            for n in self._clock_layers:
                n.text = t
            self.half.text = label
        except Exception:
            pass


def _loc(**attrs):
    try:
        return bs.newnode('locator', attrs=attrs)
    except Exception:
        attrs.pop('drawShadow', None)
        return bs.newnode('locator', attrs=attrs)


class BallDiedMessage:
    def __init__(self, ball: Ball):
        self.ball = ball

class Ball(bs.Actor):
    def __init__(self, position: Sequence[float] = (0.0, 0.0, 0.0), is_area_of_interest: Bool = True):
        super().__init__()
        activity = self.getactivity()
        assert activity is not None
        assert isinstance(activity, SoccerGame)
        self.scale = 1
        self.mesh_scale = self.scale*0.25
        self.gravity = 1.0
        shared = SharedObjects.get()
        ball_material = [shared.footing_material]
        ball_material = [shared.object_material, activity.ball_material]
        self.all_players_hitted: List[Player] = []
        self.all_players_touched: Dict[int, Player] = {}
        self.spawn_pos = (position[0], position[1]+0.5, position[2])
        self.node = bs.newnode('prop',delegate=self,attrs={
            'mesh': activity.ball_model,
            'color_texture': activity.ball_tex,
            'body': 'sphere',
            'body_scale': self.scale,
            'mesh_scale': self.mesh_scale,
            'reflection': 'soft',
            'reflection_scale': [0.2],
            'shadow_size': 1.3,
            'is_area_of_interest': is_area_of_interest,
            'position': self.spawn_pos,
            'materials': ball_material,
            'gravity_scale': 0
            })
        bs.animate(self.node, 'mesh_scale', {0:0, 0.2:0.33, 0.26:self.mesh_scale})

    def handlemessage(self, msg: Any) -> Any:
        if isinstance(msg, bs.DieMessage):
            assert self.node
            self.node.delete()
            activity = self.getactivity(doraise=False)
            if activity and not msg.immediate:
                activity.handlemessage(BallDiedMessage(self))
        elif isinstance(msg, bs.OutOfBoundsMessage):
            activity = self.getactivity(doraise=False)
            if activity and activity.gk_mode:
                activity.handle_ball_wall_collide()
            assert self.node
            self.node.position = self.spawn_pos
        elif isinstance(msg, bs.HitMessage):
            assert self.node
            assert msg.force_direction is not None
            s_player = msg.get_source_player(Player)
            x = 1
            if s_player is not None:
                activity = self.getactivity(doraise=False)
                if activity:
                    if s_player in activity.players:
                        self.all_players_touched[s_player.team.id] = s_player
                        activity.last_touch_team = s_player.team.id
                        self.all_players_hitted.append(s_player)
                        if activity.assistant_mode:
                            if activity.activated:
                                activity.left_right = 0
                                activity.up_down = 0
                                x = 1.2
                            else:
                                activity.left_right = 1
                                activity.up_down = 1
                                activity.assistant_setup()
            self.node.handlemessage(
                'impulse',
                msg.pos[0],
                msg.pos[1],
                msg.pos[2],
                msg.velocity[0],
                msg.velocity[1],
                msg.velocity[2],
                1.0 * msg.magnitude,
                1.0 * msg.velocity_magnitude,
                msg.radius,
                0,
                msg.force_direction[0],
                msg.force_direction[1],
                msg.force_direction[2],
            )

        else:
            super().handlemessage(msg)

class Wall(bs.Actor):
    def __init__(self, position: Tuple[float, float, float]=(0,0,0), scale: Tuple[int, int, int]=(10,10,10)):
        super().__init__()
        activity = self.getactivity()
        self.node = bs.newnode('region',attrs={
            'position': position,
            'scale': scale,
            'type': 'box',
            'materials': [activity.wall_material]
            })

class Dot(bs.Actor):
    def __init__(self, position: Tuple[float, float, float]=(0,0,0), size: List[int]=[0.3], color: Tuple[float, float, float]=(1,0,0)):
        super().__init__()
        activity = bs.getactivity()
        self.node = _loc(shape='circle', color=color, opacity=1,
                         position=position, size=size, drawShadow=False)

class Text(bs.Actor):
    def __init__(self, text: Str='' , scale: Float=1.0, position: Tuple(Float, Float, Float)=(0,0,0), color: Tuple(Float, Float, Float)=(1,0,0), shadow: float=1.0, h_align=None, v_attach=None, in_world=True, big=False, trail=True):
        super().__init__()
        activity = bs.getactivity()
        _attrs = {
            'text': text,
            'color': color,
            'position': position,
            'scale': scale,
            'in_world': in_world,
            'shadow': shadow,
            'big': big,
            }
        try:
            _attrs['opacity'] = 1
            self.node = bs.newnode('text', attrs=dict(_attrs))
        except Exception:
            _attrs.pop('opacity', None)
            self.node = bs.newnode('text', attrs=_attrs)
        if h_align is not None:
            self.node.h_align = h_align
        if v_attach is not None:
            self.node.v_attach = v_attach

    def delete(self) -> None:
        self.node.delete()

class Player(bs.Player['Team']):
    pass

class Team(bs.Team[Player]):
    def __init__(self) -> None:
        self.score = 0

# ba_meta export bascenev1.GameActivity
class SoccerGame(bs.TeamGameActivity[Player, Team]):

    creator = "StudioBon"
    name = 'Bslife Stadium'
    description = "Score some goals.\nCreated by StudioBon."
    gk_easy, gk_medium, gk_hard = 300, 350, 380
    available_settings = [
    bs.IntSetting('Target Score',
        min_value=1,
        default=10,
        increment=1
        ),
    bs.IntChoiceSetting('Game Time',choices=[
        ('None', 0),
        ('1 Minute', 60),
        ('2 Minutes', 120),
        ('5 Minutes', 300),
        ('10 Minutes', 600),
        ('20 Minutes', 1200)
        ],
       default=300
        ),
    bs.FloatChoiceSetting('Respawn Times',choices=[
        ('Shorter', 0.1),
        ('Short', 0.5),
        ('Normal', 1.0),
        ('Long', 2.0),
        ('Longer', 4.0)
        ],
        default=0.1
        ),
    bs.IntChoiceSetting('GK Practice Mode',choices=[
        ('Disabled', 0),
        ('Beginner', gk_easy),
        ('Amatuer', gk_medium),
        ('Intermediate', gk_hard),
        ],
        default=0
        ),
    bs.IntChoiceSetting('Ball Texture',choices=[
        ('Blue Stripes', 1),
        ('Orange Stripes', 2),
        ('Yellow Stripes', 3),
        ('Black&White Stripes', 4),
        ('touchArrowsActions Texture', 5),
        ('Green Stripes', 6),
        ('Red Stripes', 7),
        ],
        default=1
        ),
    bs.BoolSetting('Epic SlowMotion', True),
    bs.BoolSetting('Map Limits (Invisible Walls)', False),
    bs.BoolSetting('Map Posters', False),
    bs.BoolSetting('Night Mode', False),
    bs.BoolSetting('Invincible Players', True),
    bs.BoolSetting('Enable Pickup', False),
    bs.BoolSetting('Icy Ground', False),
    bs.BoolSetting('Assisted Ball', False)]
    default_music = bs.MusicType.HOCKEY


    @classmethod
    def supports_session_type(cls, sessiontype: Type[bs.Session]) -> bool:
        return issubclass(sessiontype, bs.DualTeamSession)

    @classmethod
    def get_supported_maps(cls, sessiontype: Type[bs.Session]) -> List[str]:
        wanted = ['Soccer Stadium', 'Football Stadium', 'Football Stadium V2',
                  'Soccer Stadium V2', 'Soccer Stadium V2 Special',
                  'Soccer Stadium V2 Copa Libertadores']
        try:
            have = babase.app.classic.maps
            found = [m for m in wanted if m in have]
            if found:
                return found
        except Exception:
            pass
        return ['Football Stadium']

    def __init__(self, settings: dict):
        super().__init__(settings)
        shared = SharedObjects.get()

        self.gk_mode = int(settings['GK Practice Mode'])
        self.gk_level = {0:None, self.gk_easy:'Easy ★', self.gk_medium:'Medium ★★', self.gk_hard:'Hard ★★★'}[self.gk_mode]
        self.assistant_mode = bool(settings['Assisted Ball'])

        self.map_posters = bool(settings['Map Posters'])
        self.limited_map = bool(settings['Map Limits (Invisible Walls)'])
        self.invincible_mode = bool(settings['Invincible Players']) and not FORCE_DAMAGE
        self.enable_pickup = bool(settings['Enable Pickup']) or FORCE_PICKUP
        self.icy_ground = bool(settings['Icy Ground'])
        self.slow_motion = bool(settings['Epic SlowMotion'])
        self.night_mode = bool(settings['Night Mode'])
        self.score_to_win = int(settings['Target Score'])
        self.time_limit = float(settings['Game Time'])
        self.cheer_sound = bui.getsound('cheer')
        self.chant_sound = bui.getsound('crowdChant')
        self.foghorn_sound = bui.getsound('foghorn')
        self.swipsound = bui.getsound('swip')
        self.whistle_sound = bui.getsound('refWhistle')
        self.ball_textures = {
            1 : bs.gettexture('ouyaUButton'),
            2 : bs.gettexture('ouyaIcon'),
            3 : bs.gettexture('ouyaYButton'),
            4 : bs.gettexture('smoke'),
            5 : bs.gettexture('touchArrowsActions'),
            6 : bs.gettexture('ouyaOButton'),
            7 : bs.gettexture('ouyaAButton'),
            }
        self.ball_tex = self.ball_textures[int(settings['Ball Texture'])]
        self.ball_model = bs.getmesh('shield')
        self.ball_sound = bs.getsound('footImpact01')
        self.emojis = ["\ue043","\ue04f",'\ue046','\ue048']
        self.expressions = ['SUUIIII!','CALMA CALMA','BOOOM!','GOOOOAAL!']
        self.ball_material = bs.Material()
        self.ball_material.add_actions(
            actions=(('modify_part_collision','friction', 0.5)))
        self.ball_material.add_actions(
            conditions=('they_have_material',shared.pickup_material),
            actions=('modify_part_collision','collide', True))
        self.ball_material.add_actions(
            conditions=(('we_are_younger_than', 100),'and',('they_have_material', shared.object_material)),
            actions=('modify_node_collision', 'collide', True))
        self.ball_material.add_actions(
            conditions=('they_have_material',shared.footing_material),
            actions=('impact_sound',self.ball_sound, 0.2, 5))
        self.ball_material.add_actions(
            conditions=('they_have_material',shared.footing_material),
            actions=('roll_sound',bs.getsound('gravelSkid'), 0.2, 0.25))
        self.ball_material.add_actions(
            conditions=('they_have_material', shared.player_material),
            actions=(('call', 'at_connect', self.handle_ball_player_collide)))
        self.score_region_material = bs.Material()
        self.score_region_material.add_actions(
            conditions=('they_have_material', self.ball_material),
            actions=(('modify_part_collision', 'collide',True),
            ('modify_part_collision', 'physical', False),
            ('call', 'at_connect', self.handle_score_gk_mode if self.gk_mode else self.handle_score)))
        self.wall_material = bs.Material()
        self.wall_material.add_actions(
            conditions=('they_have_material', self.ball_material),
            actions=(('modify_part_collision', 'collide',True),
            ('call', 'at_connect', self.handle_ball_wall_collide)))
        self.ball_wall_material = bs.Material()
        self.ball_wall_material.add_actions(
            conditions=('they_have_material', self.ball_material),
            actions=(('modify_part_collision', 'collide', True),
                     ('modify_part_collision', 'physical', True)))
        self.ball_wall_material.add_actions(
            conditions=('they_have_material', shared.player_material),
            actions=(('modify_part_collision', 'collide', True),
                     ('modify_part_collision', 'physical', True)))
        self.ball_wall_material.add_actions(
            conditions=(('they_dont_have_material', self.ball_material),
                        'and',
                        ('they_dont_have_material', shared.player_material)),
            actions=('modify_part_collision', 'collide', False))
        self.solid_material = bs.Material()
        self.solid_material.add_actions(
            actions=(
            ('modify_part_collision', 'collide', True),
            ('modify_part_collision', 'physical', True)))
        self.item_material = bs.Material()
        self.item_material.add_actions(
            actions=(
            ('modify_part_collision', 'collide', True),
            ('modify_part_collision', 'physical', True)))

        self.score_regions: Optional[List[bs.NodeActor]] = []
        self.ball_spawn_pos: Optional[Sequence[float]] = None
        self.ball: Optional[Ball] = None

        self.red_dot_y = 9/1000
        self.rainbow_animate = {0:(1,0,0), 0.5:(1,1,0), 1:(0,1,0), 1.5:(0,1,1), 2:(0,0,1), 2.5:(1,0,1), 3:(1,0,0)}
        self.bsd = 3.7
        self.ctt = 0.03
        self.att = self.ctt
        self.glt = 0.1
        self.gtt = self.ctt
        self.sgt = 0.2
        self.gd = ""
        self.hdag = 'Score a Goal'
        self.hd = f"Score {self.score_to_win} Goals."
        self.gmgd = f"Save Your Goal « LEVEL : {self.gk_level} »"
        self.gmhd = f"Goal Keeper Mode « LEVEL : {self.gk_level} »"
        self.gmbsd = 0.5
        self.activated = False
        self.left_right, self.up_down = 1, 1
        if self.gk_mode:
            self.tips = [bs.GameTip(
                'Shoot The Ball Towards Purple Lines So You Score.',
                icon=bs.gettexture('neoSpazIcon'),
                sound=bs.getsound('ding')
                )]
        else:
            self.tv_board = None

    def _shrink_title(self) -> None:
        try:
            for n in bs.getnodes():
                try:
                    if (n.getnodetype() == 'text'
                            and n.text == self.name
                            and n not in self._shrunk):
                        n.scale = n.scale * 0.85
                        self._shrunk.append(n)
                except Exception:
                    pass
        except Exception:
            pass

    def _show_scoreboard_info(self) -> None:
        return

    def _hide_game_info(self) -> None:
        try:
            for node in bs.getnodes():
                if node.getnodetype() != 'text':
                    continue
                t = str(node.text).lower()
                if (t in (self.name.lower(), 'soccer') or
                        ('score' in t and 'goal' in t)):
                    node.scale = 0.0
        except Exception:
            pass

    def _soft_shadow(self):
        return [_loc(shape='circle', color=(0.0, 0.0, 0.0), opacity=0.0,
                     position=(0.0, SHADOW_Y + 0.001 * k, 0.0),
                     size=(1.0, 10, 1.0), drawShadow=False)
                for k in range(len(SHADOW_LAYERS))]

    def _init_shadows(self) -> None:
        self._sh_base = {}
        self._sh_pool = [self._soft_shadow() for _ in range(SHADOW_POOL)]
        self._sh_on = [False] * SHADOW_POOL
        self._ball_sh = self._soft_shadow()
        self._ball_on = False
        self._shadow_tick()

    def _shade(self, layers, key, pos, diam, op0, dead) -> None:
        base = min(self._sh_base.get(key, pos[1]), pos[1])
        self._sh_base[key] = base
        h = max(0.0, pos[1] - base - dead)
        k = max(0.0, 1.0 - 0.3 * h)
        d = diam * (0.32 + 0.68 * k)
        op = op0 * (0.08 + 0.92 * k)
        px, pz = pos[0] + 0.16 * h, pos[2] + 0.10 * h
        for node, (sc, wt) in zip(layers, SHADOW_LAYERS):
            node.position = (px, SHADOW_Y, pz)
            dd = d * sc
            node.size = (dd, 10, dd)
            node.opacity = op * wt

    @staticmethod
    def _shade_off(layers) -> None:
        for node in layers:
            node.opacity = 0.0

    def _shadow_tick(self) -> None:
        try:
            pool = self._sh_pool
            on = self._sh_on
            i = 0
            for p in self.players:
                if i >= len(pool):
                    break
                try:
                    actor = p.actor
                    if actor is None or not actor.node or not actor.is_alive():
                        continue
                    pos = actor.node.position
                except Exception:
                    continue
                self._shade(pool[i], id(p), pos, SHADOW_PLAYER_D,
                            SHADOW_PLAYER_OP, 0.25)
                on[i] = True
                i += 1
            for k in range(i, len(pool)):
                if on[k]:
                    self._shade_off(pool[k])
                    on[k] = False
            ball = self.ball
            if ball is not None and ball.node:
                self._shade(self._ball_sh, id(ball), ball.node.position,
                            SHADOW_BALL_D, SHADOW_BALL_OP, 0.08)
                self._ball_on = True
            elif self._ball_on:
                self._shade_off(self._ball_sh)
                self._ball_on = False
        except Exception:
            pass
        bs.timer(0, self._shadow_tick)

    def on_begin(self) -> None:
        super().on_begin()
        try:
            self._init_shadows()
        except Exception:
            babase.print_exception()
        bs.timer(0.2, self._hide_game_info)
        bs.timer(1.5, self._hide_game_info)
        self._shrunk = []
        self._shrink_title()
        bs.timer(0.3, self._shrink_title)
        bs.timer(1.0, self._shrink_title)
        shared = SharedObjects.get()
        self.team1 = self.teams[0]
        self.team2 = self.teams[1]
        vs_text = bs.newnode('text',
                 attrs={
                    'position': (0,325),
                    'text': 'VS',
                    'color': (1,1,1),
                    'h_align': 'center','v_align': 'center', 'vr_depth': 410, 'maxwidth': 600, 'shadow': 0.9, 'flatness': 1.0, 'scale':3, 'h_attach': 'center', 'v_attach': 'bottom', 'opacity': 0.9})
        team1 = bs.newnode('text',
                attrs={
                    'position': (-1500,350),
                    'text': TEAM_NAMES[0],
                    'color': self.team1.color,
                    'h_align': 'center','v_align': 'center', 'vr_depth': 410, 'maxwidth': 600, 'shadow': 1.0, 'flatness': 1.0, 'scale':1.5, 'h_attach': 'center', 'v_attach': 'bottom', 'big': True})
        team2 = bs.newnode('text',
                attrs={
                    'position': (1500,70),
                    'text': TEAM_NAMES[1],
                    'color': self.team2.color,
                    'h_align': 'center','v_align': 'center', 'vr_depth': 410, 'maxwidth': 600, 'shadow': 1.0, 'flatness': 1.0, 'scale':1.5, 'h_attach': 'center', 'v_attach': 'bottom', 'big': True})
        bs.animate_array(team1, 'position', 2, {0:(-1500,350), 1:(-1500,350), 2:(-250,350), 3:(300,350), 4:(1500,350)}, loop=False)
        bs.animate_array(team2, 'position', 2, {0:(1500,70), 1:(1500,70), 2:(250,70), 3:(-300,70), 4:(-1500,70)}, loop=False)
        bs.animate(vs_text, 'opacity', {0:0, 1:0, 2:0.9, 2.1:1, 2.15:0.9, 2.20:1, 2.25:0.9, 2.30:1, 2.35:0.9, 2.40:1, 2.45:0.9, 2.50:1, 2.55:0.9, 4:0}, loop=False)
        bs.timer(5, team1.delete)
        bs.timer(5, team2.delete)
        bs.timer(5, vs_text.delete)
        self.build_scene()
        bs.timer(0.5, self.darken_walls)
        if not self.gk_mode:
            try:
                self.build_boundary()
            except Exception:
                babase.print_exception()
        bs.getsound('crowdChant').play()
        self.map_highlights()
        self.setup_standard_time_limit(self.time_limit)
        if not self.gk_mode:
            try:
                self.tv_board = TVBoard(
                    TEAM_NAMES, (self.teams[0].color, self.teams[1].color),
                    self.time_limit > 0)
                self._tv_elapsed = 0.0
                self.poss = [0.0, 0.0]
                self._half_shown = False
                self._tv_t0 = bs.time()
                self._tv_label = '1ST HALF'
                self._clock_timer = bs.Timer(
                    0.033, bs.WeakCall(self._clock_tick), repeat=True)
                self.goal_stats = {}
                self._card_until = 0.0
                self._tv_timer = bs.Timer(0.25, bs.WeakCall(self._tv_tick),
                                          repeat=True)
                self._stats_timer = bs.Timer(
                    60.0, bs.WeakCall(self._show_stats), repeat=True)
            except Exception:
                babase.print_exception()
        self.ball_spawn_pos = self.map.get_flag_position(None)
        if self.gk_mode:
            self.gk_setup()
        else:
            self.update_scoreboard()
            self.spawn_ball()

    def build_scene(self) -> None:
        if getattr(self, '_scene_built', False):
            return
        try:
            if self.map is None:
                return
        except Exception:
            return
        self._scene_built = True
        try:
            self.build_goals()
        except Exception:
            babase.print_exception()
        _safe_draw_pitch()
        try:
            self.darken_walls()
        except Exception:
            babase.print_exception()
        try:
            self.build_wall_glow()
        except Exception:
            babase.print_exception()

    def darken_walls(self) -> None:
        floor = getattr(self.map, 'floor', None)
        for node in bs.getnodes():
            try:
                if node.getnodetype() != 'terrain':
                    continue
                if floor is not None and node == floor:
                    continue
                node.color = (WALL_DARK, WALL_DARK * 1.1, WALL_DARK * 1.6)
                try:
                    node.reflection_scale = [0.0]
                except Exception:
                    pass
            except Exception:
                pass

    def build_wall_glow(self) -> None:
        pts = []
        zs = PITCH_W + 0.55
        n = 0
        x = -11.0
        while x <= 11.01:
            pts.append((x, 1.0, -zs))
            pts.append((x, 1.0, zs))
            x += 2.2
        xs = RUNOFF_X + 0.2
        z = -3.6
        while z <= 3.61:
            pts.append((-xs, 1.0, z))
            pts.append((xs, 1.0, z))
            z += 1.8
        for p in pts:
            light = bs.newnode('light', attrs={
                'position': p, 'color': WALL_GLOW, 'radius': 0.42,
                'intensity': 0.0, 'height_attenuated': False})
            bs.animate(light, 'intensity', {
                0.0: WALL_GLOW_I * 0.8, 3.5: WALL_GLOW_I,
                7.0: WALL_GLOW_I * 0.8}, loop=True)
            n += 1

    def build_boundary(self) -> None:
        H, T = 40.0, 1.0
        X, Z = BOUND_X, BOUND_Z
        mat = [self.ball_wall_material]

        def box(pos, scale):
            bs.newnode('region', attrs={'position': pos, 'scale': scale,
                                        'type': 'box', 'materials': mat})

        box((0, H / 2, -(Z + T / 2)), (2 * X + 2 * T, H, T))
        box((0, H / 2, Z + T / 2), (2 * X + 2 * T, H, T))
        box((-(X + T / 2), H / 2, 0), (T, H, 2 * Z + 2 * T))
        box((X + T / 2, H / 2, 0), (T, H, 2 * Z + 2 * T))
        box((0, BOUND_CEIL + T / 2, 0), (2 * X + 2 * T, T, 2 * Z + 2 * T))

    def _run_card(self, fn, dur: float) -> None:
        fn()

    def show_goal_banner(self, team, scorer) -> None:
        try:
            if scorer is not None and scorer.exists():
                name = scorer.getname(full=True, icon=False)
            else:
                name = TEAM_NAMES[team.id] if team.id < 2 else 'GOAL'
            icon = None
            try:
                if scorer is not None and scorer.exists():
                    icon = scorer.sessionplayer.get_icon()
            except Exception:
                icon = None
            board = getattr(self, 'tv_board', None)
            clock = board.clock.text if board is not None else ''
            if scorer is not None and board is not None:
                stats = self.goal_stats.setdefault(
                    name, {'n': 0, 'icon': icon, 'team': team.id})
                stats['n'] += 1
                if icon:
                    stats['icon'] = icon
            args = (name, team.id, team.color, self.teams[0].score,
                    self.teams[1].score, icon, clock)

            def go():
                try:
                    GoalBanner(*args)
                except Exception:
                    babase.print_exception()
            self._run_card(go, 3.1)
        except Exception:
            babase.print_exception()

    def _show_stats(self) -> None:
        try:
            board = getattr(self, 'tv_board', None)
            if board is None or self.has_ended():
                return

            def go():
                try:
                    if self.has_ended():
                        return
                    tops = [None, None]
                    for name, info in self.goal_stats.items():
                        t = info.get('team')
                        if t in (0, 1) and (tops[t] is None
                                            or info['n'] > tops[t][1]['n']):
                            tops[t] = (name, info)
                    StatsBars((self.teams[0].color, self.teams[1].color),
                              (self.teams[0].score, self.teams[1].score),
                              self.poss, tops, board.clock.text)
                except Exception:
                    babase.print_exception()
            self._run_card(go, 5.6)
        except Exception:
            babase.print_exception()

    def build_goals(self) -> None:
        side0 = -1
        try:
            side0 = 1 if self.map.defs.boxes['goal1'][0] > 0 else -1
        except Exception:
            pass
        for index in (0, 1):
            s = side0 if index == 0 else -side0
            self._make_goal(s, index)

    def _solid(self, pos, scale) -> None:
        bs.newnode('region', attrs={
            'position': pos, 'scale': scale, 'type': 'box',
            'materials': [self.solid_material]})

    def _goal_dims(self):
        W, H, D = GOAL_W, GOAL_H, GOAL_D
        try:
            b = self.map.defs.boxes['goal1']
            sx, sy, sz = float(b[6]), float(b[7]), float(b[8])
            if 2.0 <= sz <= 4.6:
                W = sz
            if 0.9 <= sy <= 2.4:
                H = sy
            D = sx if 0.9 <= sx <= 2.4 else 1.2
        except Exception:
            pass
        return W * GOAL_GROW_W, H * GOAL_GROW_H, D

    def _make_goal(self, s: int, index: int) -> None:
        L = PITCH_L
        W, H, D = self._goal_dims()
        hw = W / 2
        Hb = H * 0.62
        if not hasattr(self, 'score_region_team'):
            self.score_region_team = []
            self.goal_geo = {}
        self.goal_geo[index] = (s, hw, H, Hb, D)
        d_start, n_reg = 0.4, 4
        for k in range(n_reg):
            d0 = d_start + (D - d_start) * k / n_reg
            d1 = d_start + (D - d_start) * (k + 1) / n_reg
            top = H - (H - Hb) * d1 / D - 0.1 - 0.06
            region = bs.newnode('region', attrs={
                'position': (s * (L + (d0 + d1) / 2), top / 2, 0),
                'scale': (d1 - d0, top, W - 0.3),
                'type': 'box',
                'materials': [self.score_region_material]})
            self.score_regions.append(bs.NodeActor(region))
            self.score_region_team.append(index)
        for z in (-hw, hw):
            self._solid((s * L, H / 2, z), (0.25, H, 0.25))
        self._solid((s * L, H, 0), (0.25, 0.25, W + 0.25))
        cx = s * (L + D / 2)
        self._solid((s * (L + D), Hb / 2 + 0.1, 0), (0.2, Hb + 0.2, W + 0.4))
        n_steps = 12
        for i in range(n_steps):
            d0, d1 = D * i / n_steps, D * (i + 1) / n_steps
            dm = (d0 + d1) / 2
            top = H - (H - Hb) * dm / D
            x = s * (L + dm)
            dx = (d1 - d0) + 0.02
            self._solid((x, top, 0), (dx, 0.2, W + 0.4))
            for z in (-hw, hw):
                self._solid((x, (top + 0.1) / 2, z), (dx, top + 0.1, 0.2))

        WHITE_F = (1.0, 0.50, 0.50)
        RED = (0.86, 0.16, 0.16)
        TAN = (0.78, 0.62, 0.30)
        NET = (0.95, 0.96, 0.98)

        def P(d, y, z):
            return (s * (L + d), y, z)

        def rod(p0, p1, th, color):
            _loc(shape='box',
                 position=tuple((p0[i] + p1[i]) / 2 for i in range(3)),
                 size=tuple(abs(p1[i] - p0[i]) + th for i in range(3)),
                 color=color, opacity=1.0, drawShadow=False)

        def slope(p0, p1, th, color):
            n = max(2, int(math.sqrt(sum((p1[i] - p0[i]) ** 2
                                         for i in range(3))) / (th * 0.7)))
            for i in range(n + 1):
                t = i / n
                _loc(shape='box',
                     position=tuple(p0[k] + (p1[k] - p0[k]) * t
                                    for k in range(3)),
                     size=(th, th, th), color=color, opacity=1.0,
                     drawShadow=False)

        def ytop(d):
            return H - (H - Hb) * d / D

        T = 0.2
        if SOLID_POSTS:
            def glyph(txt, pos, scale):
                bs.newnode('text', attrs={
                    'text': txt, 'in_world': True, 'position': pos,
                    'scale': scale, 'color': WHITE_F, 'h_align': 'center',
                    'v_align': 'center', 'flatness': 1.0, 'shadow': 0.0})
            em_post = H / POST_GLYPH_LEN
            for z in (-hw, hw):
                glyph('|', (s * L, H / 2, z), em_post / POST_TEXT_EM)
            bar_len = W + T
            em_bar = bar_len / (BAR_CHARS * BAR_CHAR_ADV)
            glyph('_' * BAR_CHARS, (s * L, H + BAR_DY_EM * em_bar, 0),
                  em_bar / POST_TEXT_EM)
        else:
            for z in (-hw, hw):
                rod(P(0, 0.0, z), P(0, H, z), T, WHITE_F)
            rod(P(0, H, -hw), P(0, H, hw), T, WHITE_F)
        R = 0.14
        for z in (-hw, hw):
            slope(P(0, H, z), P(D, Hb, z), R, RED)
            rod(P(D, 0.0, z), P(D, Hb, z), R, RED)
        rod(P(D, Hb, -hw), P(D, Hb, hw), R, RED)
        B = 0.12
        for z in (-hw, hw):
            rod(P(0, 0.05, z), P(D, 0.05, z), B, TAN)
        rod(P(D, 0.05, -hw), P(D, 0.05, hw), B, TAN)
        rod(P(0, 0.05, -hw), P(0, 0.05, hw), B, TAN)

        C = NET_TH
        nzc = max(3, int(round(W / NET_MESH)))
        nyc = max(2, int(round(H / NET_MESH)))
        ndc = max(2, int(round(D / NET_MESH)))
        for i in range(1, nzc):
            z = -hw + W * i / nzc
            rod(P(D, 0.0, z), P(D, Hb, z), C, NET)
        for j in range(1, nyc):
            y = Hb * j / nyc
            rod(P(D, y, -hw), P(D, y, hw), C, NET)
        for z in (-hw, hw):
            for i in range(1, ndc):
                d = D * i / ndc
                rod(P(d, 0.0, z), P(d, ytop(d), z), C, NET)
            for j in range(1, nyc + 1):
                y = H * j / (nyc + 1)
                d_end = D if y <= Hb else D * (H - y) / (H - Hb)
                rod(P(0, y, z), P(d_end, y, z), C, NET)
        for i in range(1, ndc):
            d = D * i / ndc
            rod(P(d, ytop(d), -hw), P(d, ytop(d), hw), C, NET)

    def on_transition_in(self) -> None:
        super().on_transition_in()
        activity = bs.getactivity()
        gnode = bs.getactivity().globalsnode
        try:
            self.build_scene()
        except Exception:
            babase.print_exception()
        if self.night_mode:
            gnode.tint = (0.62, 0.68, 0.85)
        if self.icy_ground:
            activity.map.is_hockey = True
        else:
            activity.map.is_hockey = False

    def spawn_player(self, player: Player) -> bs.Actor:
        if self.invincible_mode:
            player.has_been_hurt = False
            spaz = self.spawn_player_spaz(player)
            spaz.impact_scale = 0
            spaz.equip_boxing_gloves()
        else:
            player.has_been_hurt = True
            spaz = self.spawn_player_spaz(player)
        try:
            spaz.connect_controls_to_player(
                enable_jump=True, enable_punch=True, enable_pickup=True,
                enable_bomb=not NO_BOMBS, enable_run=True, enable_fly=True)
        except TypeError:
            spaz.connect_controls_to_player(enable_pickup=True,
                                            enable_bomb=not NO_BOMBS)
        for _attr in ('_punch_cooldown', '_pickup_cooldown', '_jump_cooldown'):
            try:
                setattr(spaz, _attr, 0)
            except Exception:
                pass
        if NO_BOMBS:
            try:
                spaz.bomb_count = 0
            except Exception:
                pass
        return spaz

    def handle_ball_player_collide(self) -> None:
        collision = bs.getcollision()
        try:
            ball = collision.sourcenode.getdelegate(Ball, True)
            player = collision.opposingnode.getdelegate(PlayerSpaz, True).getplayer(Player, True)
            ball.all_players_touched[player.team.id] = player
            self.last_touch_team = player.team.id
        except:
            return

    def handle_ball_wall_collide(self) -> None:
        collision = bs.getcollision()
        if not self.gk_mode:
            return
        self.gk_saves_num_txt.node.text = str(int(self.gk_saves_num_txt.node.text)+1)
        self.update_score_gk_mode()
        self.kill_ball()
        bs.timer(self.gmbsd, self.gk_setup)

    def handle_score(self) -> None:
        if self.ball is None or getattr(self, '_ending', False):
            return
        gnode = bs.getactivity().globalsnode
        region = bs.getcollision().sourcenode
        index = 0
        banner_scorer = None
        scorer_celebration_txt = random.choice(self.expressions) + ' ' + random.choice(self.emojis)
        for _ri in range(len(self.score_regions)):
            if region == self.score_regions[_ri].node:
                index = self.score_region_team[_ri]
                break
        try:
            geo = self.goal_geo.get(index)
            if geo is not None and self.ball is not None and self.ball.node:
                gs, ghw, gH, gHb, gD = geo
                bx, by, bz = self.ball.node.position
                d = gs * bx - PITCH_L
                if d < -0.2 or abs(bz) > ghw + 0.1:
                    return
                roof = gH - (gH - gHb) * min(max(d, 0.0), gD) / gD
                if by > roof - 0.1:
                    return
        except Exception:
            pass
        for team in self.teams:
            if team.id == index:
                team.score += 1
                scoring_team = team
                team_color = team.color
                for player in scoring_team.players:
                    if player.actor:
                        player.actor.handlemessage(bs.CelebrateMessage(self.bsd))
                if (scoring_team.id in self.ball.all_players_touched and self.ball.all_players_touched[scoring_team.id]):
                    self.scorer = self.ball.all_players_touched[scoring_team.id]
                    banner_scorer = self.scorer
                    self.stats.player_scored(self.scorer,100,color=team_color)
                    glow_color = (10, 10, 10)
                    prev_color = self.scorer.actor.node.color
                    bs.animate_array(self.scorer.actor.node, 'color', 3, {0:prev_color, 0.10:glow_color, 1.5:prev_color})
                    try:
                        self.assister = self.ball.all_players_hitted[-2]
                        if self.scorer != self.assister and self.assister in scoring_team.players:
                            self.stats.player_scored(self.assister, 70, color=team_color)
                            bs.animate_array(self.assister.actor.node, 'color', 3, {0:prev_color, 0.10:(0, 0, 1.5), 1.5:prev_color})
                            self.show_zoom_message(
                                    'That\'s so tuff bro',
                                    color=team_color,
                            )
                        else:
                            pass
                    except:
                        pass
        goal_txt = Text('GOLAZOO!!!',0.05, (-3.5, 0, -3.5), team_color,1.5)
        PopupText(
                    position=(-0.0, -2.5, -3.5),
                    text='GOAALLL!!!',
                    random_offset=0.0,
                    scale=5.0,
                    color=team_color,
                ).autoretain()
        explosion = bs.newnode('explosion',attrs={
            'position': bs.getcollision().position,
            'color': team_color,
            'radius':4
            })
        bs.animate(goal_txt.node, 'opacity', {0:0, self.gtt:0.00, self.bsd-self.gtt:0.00, self.bsd:0})
        bs.timer(self.bsd, goal_txt.delete)
        bs.animate_array(gnode, 'tint', 3, {0:gnode.tint, 0.07:(0, 0, 0) , 0.30:gnode.tint})
        bs.cameraflash(duration=1 if int(self.bsd) < 1 else int(self.bsd))
        bs.getsound('foghorn').play()
        bs.getsound('crowdChant').play()
        bs.getsound('cheer').play()
        bs.getsound('refWhistle').play()
        bs.getsound('laserReverse').play()
        bs.timer(0.0, self.kill_ball)
        if scoring_team.score < self.score_to_win:
            bs.timer(self.bsd, self.spawn_ball)

        light = bs.newnode('light',
                           attrs={
                               'position': bs.getcollision().position,
                               'height_attenuated': False,
                               'color': (0, 0.8, 1)
                           })
        bs.animate(light, 'intensity', {0: 0, 0.5: 1, 1.0: 0}, loop=True)
        bs.timer(1.0, light.delete)
        for _k in range(19):
            _t = _k * 0.08
            _i = 0.15 + 0.85 * (1.0 if _t < 0.9 else max(0.0, (1.5 - _t) / 0.6))
            bs.timer(_t, bs.Call(bs.camerashake, _i))
        if scoring_team.score >= self.score_to_win:
            self.end_game()
        self.update_scoreboard()
        self.show_goal_banner(scoring_team, banner_scorer)

    def backflip_player(self, player) -> None:
        pp = player.actor.node.position
        pv = player.actor.node.velocity
        pr = player.actor.node.run
        player.actor.node.handlemessage('impulse',pp[0],pp[1]-3,pp[2],pv[0],pv[1],pv[2],50*pr,10*pr,0,0,pv[0],pv[1],pv[2])
        player.actor.node.handlemessage('impulse',pp[0],pp[1]-4,pp[2],pv[0],pv[1],pv[2],50*pr,20*pr,0,0,pv[0],pv[1],pv[2])
        player.actor.node.handlemessage('impulse',pp[0],pp[1]-5,pp[2],0,10,0,50,20,0,0,0,10,0)
        bs.emitfx(chunk_type='sweat',position=pp,count=12,scale=3.0,spread=0.6)
        bs.emitfx(chunk_type='sweat',position=pp,velocity=(pv[0]*5,pv[1]*2,pv[2]), count=random.randrange(12,20), scale=2.4, spread=0.40)
        bs.emitfx(chunk_type='spark',position=pp,count=12,scale=1.0,spread=0.4)

    def follow_scorer(self) -> None:
        if not self.scorer_txt.node:
            return
        pos = self.scorer.actor.node.position
        self.scorer_txt.node.position = (pos[0], pos[1] + 1.5, pos[2])
        bs.timer(0, self.follow_scorer)

    def follow_assister(self) -> None:
        if not self.assister_txt.node:
            return
        pos = self.assister.actor.node.position
        self.assister_txt.node.position = (pos[0], pos[1] + 1.5, pos[2])
        bs.timer(0, self.follow_assister)

    def follow_ball(self) -> None:
        ball = self.ball
        if ball is None or not ball.node:
            return
        pos = ball.node.position
        self.red_dot.node.position = (pos[0], self.red_dot_y, pos[2])
        if ball.node.gravity_scale == 0:
            if str(pos[0])[:5] != str(ball.spawn_pos[0])[:5]:
                ball.node.gravity_scale = ball.gravity
        bs.timer(0, self.follow_ball)

    def map_highlights(self) -> None:
        if self.gk_mode:
            gk_saves_txt = Text('Saves',0.03,(0.35, 2, -6),(0, 1, 0),1.5)
            gk_goals_txt = Text('Goals',0.03,(-2.2, 2, -6),(1, 0, 0),1.5)
            gk_total_txt = Text('Total',0.03,(3.9, 2, -6),(0.3, 1, 1),1.5)
            self.gk_saves_num_txt = Text('0',0.03,(1.1,1,-6),(0,1,0),1.5)
            self.gk_goals_num_txt = Text('0',0.03,(-1.5,1,-6),(1,0,0),1.5)
            self.gk_total_num_txt = Text('0.0%',0.03,(4, 1, -6),(1, 0, 0.1),1.5)
            front_wall = Wall((0, 5, -3), (50, 36, 0.5))
            near_wall = Wall((0, 5, 3), (50, 36, 0.5))
            mid_map_wall = Wall((-1, 5, 0), (0.5, 36, 20))
            dots_color = (1, 0, 1)
            y, z, x_start, x_end = 0.009, 2.45, -0.45, 8
            diameter = 0.1
            dots_len1 = int((-x_start+x_end)/diameter)
            dots_len2 = int(z/diameter)
            for i in range(0, dots_len1+1):
                Dot((x_start+i/(1/diameter), y, -z), [diameter], dots_color)
                Dot((x_start+i/(1/diameter), y, z), [diameter], dots_color)
            for i in range(0, dots_len2+1):
                Dot((x_start, y, z-i/(1/diameter)), [diameter], dots_color)
                Dot((x_start, y, -z+i/(1/diameter)), [diameter], dots_color)
        elif self.map_posters:
            team1_txt = Text(TEAM_NAMES[0],0.03,(-3.5, 2, -6),self.team1.color,1.5)
            team2_txt = Text(TEAM_NAMES[1],0.03,(1.3, 2, -6),self.team2.color,1.5)
            self.team1_score_txt = Text(str(self.team1.score),0.035,(-1.3, 1, -6),self.team1.color,1.5)
            self.team2_score_txt = Text(str(self.team2.score),0.035,(0.7, 1, -6),self.team2.color,1.5)
            versis_txt = Text('VS',0.03,(-0.5, 2, -6),(1,1,1,0.7),1.5)
            colon_txt = Text(':',0.03,(-0.15, 1.1, -6),(1,1,1,0.7),1.5)
        if self.limited_map:
            x, y, z, v = PITCH_L + 0.15, 0, 7, 20
            wall_scale = (0.5, 36, 10)
            right_goal_R = Wall((x, y, -z), wall_scale)
            right_goal_L = Wall((x, y, z), wall_scale)
            right_goal_T = Wall((x, y+v, z-z), wall_scale)
            left_goal_R = Wall((-x, y, z), wall_scale)
            left_goal_L = Wall((-x, y, -z), wall_scale)
            left_goal_T = Wall((-x, y+v, z-z), wall_scale)
        pos1, pos2, pos3, pos4 = (-11.05, 0.3, -5.3), (11.9, 0.3, -4.04), (10.99, 0.3, 5.08), (-12, 0.3, 3.78)
        up_wall = [(pos1[0]+i, pos1[1], pos1[2]) if i < 22 else (pos1[0]+i-0.2, pos1[1], pos1[2]+0.1) for i in range(0, 23, 2)]
        right_wall = [(pos2[0], pos2[1], pos2[2]+i) for i in range(0, 9, 2)]
        down_wall = [(pos3[0]-i, pos3[1], pos3[2]) for i in range(0, 23, 2)]
        left_wall = [(pos4[0], pos4[1], pos4[2]-i) for i in range(0, 9, 2)]
        light_positions = [i for i in up_wall+right_wall+down_wall+left_wall]
        for light_pos in light_positions:
            cannon_lights = bs.newnode('light', attrs={
                'position': light_pos,
                'intensity': 1.1,
                'color': (0, 0.8, 1),
                'radius': 0.16,
                'height_attenuated': True
                })
            bs.animate(cannon_lights, 'intensity', {0: 0, 1.2: 1.1}, loop=False)
            bs.animate_array(cannon_lights, 'color', 3, {0:(0,0.8,1), 2:(1,0,0), 4:(1,1,0), 6:(0,1,0), 8:(0,1,1), 10:(0,0,1), 12:(1,0,1), 14:(1,0,0), 16:(0,0.8,1), 16.1:(0,0.8,1)}, loop=True)
            bs.timer(self.time_limit, cannon_lights.delete)
        sun = bs.newnode('light', attrs={
            'position': (0,6,0),
            'color': (1, 1, 1),
            'intensity': 0.19,
            'radius': 3,
            'height_attenuated': False
            })

    def on_team_join(self, team: Team) -> None:
        pass

    def get_instance_description(self) -> Union[str, Sequence]:
        if self.gk_mode:
            return self.gmgd
        if self.score_to_win == 1:
            return self.gd
        return self.gd

    def get_instance_description_short(self) -> Union[str, Sequence]:
        if self.gk_mode:
            return self.gmhd
        if self.score_to_win == 1:
            return self.hdag
        return self.hd

    def end_game(self) -> None:
        if getattr(self, '_ending', False):
            return
        self._ending = True
        results = bs.GameResults()
        for team in self.teams:
            results.set_team_score(team, team.score)
        delay = 0.0
        if getattr(self, 'tv_board', None) is not None:
            try:
                self._show_final()
                delay = 3.4
            except Exception:
                babase.print_exception()
        if delay > 0:
            bs.timer(delay, bs.Call(self._finish_game, results))
        else:
            self.end(results=results)

    def _finish_game(self, results) -> None:
        self.end(results=results)

    def _show_final(self) -> None:
        tops = [None, None]
        for name, info in self.goal_stats.items():
            t = info.get('team')
            if t in (0, 1) and (tops[t] is None or info['n'] > tops[t][1]['n']):
                tops[t] = (name, info)
        for snd in ('refWhistle', 'cheer'):
            try:
                bs.getsound(snd).play()
            except Exception:
                pass
        FinalCard((self.teams[0].color, self.teams[1].color),
                  (self.teams[0].score, self.teams[1].score),
                  self.poss, tops)

    def _match_frac(self) -> float:
        t0 = getattr(self, '_tv_t0', None)
        if t0 is None or self.time_limit <= 0:
            return 0.0
        frac = min(1.0, max(0.0, (bs.time() - t0) / float(self.time_limit)))
        left = getattr(self, '_standard_time_limit_time', None)
        if (left is not None and left <= 0) or self.has_ended():
            frac = 1.0
        return frac

    def _clock_tick(self) -> None:
        board = getattr(self, 'tv_board', None)
        if board is None or self.time_limit <= 0:
            return
        board.set_time(int(self._match_frac() * 5400.0),
                       getattr(self, '_tv_label', '1ST HALF'))

    def _tv_tick(self) -> None:
        board = getattr(self, 'tv_board', None)
        if board is None:
            return
        try:
            t = self._standard_time_limit_text.node
            t.color = (1, 1, 1, 0)
            t.scale = 0.0001
        except Exception:
            pass
        self._tv_elapsed += 0.25
        lt = getattr(self, 'last_touch_team', None)
        if lt in (0, 1) and self.ball is not None and not self.has_ended():
            self.poss[lt] += 0.25
        if self.time_limit > 0:
            frac = self._match_frac()
            if frac >= 1.0:
                label = 'FULL TIME'
            elif frac >= 0.5:
                label = '2ND HALF'
            else:
                label = '1ST HALF'
            self._tv_label = label
            if frac >= 0.5 and not self._half_shown and frac < 1.0:
                self._half_shown = True
                try:
                    HalfCard()
                except Exception:
                    babase.print_exception()
        else:
            board.set_time(self._tv_elapsed, 'LIVE')

    def update_scoreboard(self) -> None:
        if self.map_posters:
            try:
                self.team1 = self.teams[0]
                self.team1_score_txt.node.text = str(self.team1.score)
                self.team1 = self.teams[1]
                self.team2_score_txt.node.text = str(self.team2.score)
            except:
                pass
        board = getattr(self, 'tv_board', None)
        if board is not None:
            board.set_scores(self.teams[0].score, self.teams[1].score)

    def create_red_dot(self) -> None:
        self.red_dot = Dot((0, self.red_dot_y, 0), [0.2])

    def kill_ball(self) -> None:
        ball = self.ball
        self.ball = None
        try:
            self.red_dot.node.delete()
        except Exception:
            pass
        try:
            if ball is not None and ball.node:
                ball.handlemessage(bs.DieMessage(immediate=True))
        except Exception:
            pass

    def spawn_ball(self) -> None:
        if self.gk_mode:
            try:
                if not self.red_dot.node:
                    self.create_red_dot()
            except:
                self.create_red_dot()
            self.ball = Ball(position=(0, 0, 0), is_area_of_interest=False)
            self.follow_ball()
            return
        bs.getsound('swip').play()
        bs.getsound('refWhistle').play()
        assert self.ball_spawn_pos is not None
        self.ball = Ball(position=self.ball_spawn_pos,is_area_of_interest=True)
        self.create_red_dot()
        self.follow_ball()
        light = bs.newnode(
            'light',
            attrs={
                'position': self.ball_spawn_pos,
                'height_attenuated': False,
                'color': (1, 0, 0),
            },
        )
        bs.animate(light, 'intensity', {0.0: 0, 0.25: 1, 0.5: 0}, loop=False)
        bs.timer(1.0, light.delete)

    def handlemessage(self, msg: Any) -> Any:
        if isinstance(msg, bs.PlayerDiedMessage):
            super().handlemessage(msg)
            self.respawn_player(msg.getplayer(Player))
        elif isinstance(msg, BallDiedMessage):
            if self.gk_mode:
                return
            if not self.has_ended() and self.ball is not None:
                self.ball = None
                bs.timer(self.bsd, self.spawn_ball)
        else:
            super().handlemessage(msg)

    def assistant_setup(self) -> None:
        if self.gk_mode:
            return
        ball = self.ball
        if not ball:
            return
        last_player = ball.all_players_hitted[0]
        pos = last_player.actor.node.position
        if not self.left_right or not self.up_down:
            self.activated = False
            return
        self.left_right = last_player.actor.node.move_left_right/1.75
        self.up_down = last_player.actor.node.move_up_down/1.75
        if not self.left_right or not self.up_down:
            self.activated = False
            return
        pos = (pos[0]+self.left_right, pos[1]+0.8, pos[2]-self.up_down)
        ball.node.position = pos
        self.activated = True
        bs.timer(0, self.assistant_setup)


    def gk_setup(self) -> None:
        if self.ball:
            self.kill_ball()
        self.spawn_ball()
        magnitude = random.randint(self.gk_mode, self.gk_mode+10)
        velocity_magnitude = self.gk_mode/6
        force_x = 15
        force_y = 3
        force_z = random.uniform(-2.7, 2.7)
        self.ball.node.handlemessage('impulse',
            0,0,0,3,3,3,
            magnitude,
            velocity_magnitude,
            0,0,
            force_x, force_y, force_z)

    def update_score_gk_mode(self) -> None:
        goals = int(self.gk_goals_num_txt.node.text)
        saves = int(self.gk_saves_num_txt.node.text)
        total = goals+saves
        percentage = saves/total
        new_txt = str(percentage*100)[:4]+'%'
        self.gk_total_num_txt.node.text = new_txt
        self.gk_total_num_txt.node.color = (1-percentage, percentage, 0.2)

    def handle_score_gk_mode(self) -> None:
        self.kill_ball()
        self.gk_goals_num_txt.node.text = str(int(self.gk_goals_num_txt.node.text)+1)
        self.update_score_gk_mode()
        explosion_color = (random.random(), random.random(), random.random())
        explosion_radius = {self.gk_easy: 2, self.gk_medium: 3, self.gk_hard: 4}[self.gk_mode]
        explosion = bs.newnode('explosion',attrs={
            'position': bs.getcollision().position,
            'color': explosion_color,
            'radius': explosion_radius
            })
        bs.timer(self.gmbsd, self.gk_setup)


class SoccerMap(maps.HockeyStadium):

    name = 'Soccer Stadium'
    @classmethod
    def get_preview_texture_name(cls) -> str:
        return 'hockeyStadiumPreview'

    @classmethod
    def is_flat_ground(cls) -> bool:
        return True

    @classmethod
    def on_preload(cls) -> Any:
        data: dict[int, Any] = {'meshes': (
            bs.getmesh('hockeyStadiumOuter'),
            bs.getmesh('hockeyStadiumInner'),
            bs.getmesh('hockeyStadiumStands')
            ),
            'vr_fill_mesh': bs.getmesh('footballStadiumVRFill'),
            'collision_mesh': bs.getcollisionmesh('hockeyStadiumCollide'),
            'tex': bs.gettexture('menuBG'),
            'stands_tex': bs.gettexture('rampageBGColor2')
            }

        material = bs.Material()
        data['ice_material'] = material
        return data

    def __init__(self, vr_overlay_offset=None) -> None:
        super().__init__(vr_overlay_offset=vr_overlay_offset)
        shared = SharedObjects.get()
        gnode = bs.getactivity().globalsnode
        self.use_fixed_vr_overlay = False
        self.node.materials = [shared.footing_material]
        gnode.floor_reflection = False
        self.floor.color = tuple(c * PITCH_LIGHT for c in (0.36, 0.80, 0.24))
        for _name in ('node', 'stands'):
            try:
                getattr(self, _name).color = (WALL_DARK, WALL_DARK, WALL_DARK)
            except Exception:
                pass

def draw_pitch() -> None:
    import math as _m
    L, W = PITCH_L, PITCH_W

    def disc(x, y, z, size, color):
        color = tuple(c * PITCH_LIGHT for c in color)
        _loc(shape='circle', position=(x, y, z), size=size,
             color=color, opacity=1, drawShadow=False)

    def dot(x, z, d=0.2):
        disc(x, 0.07, z, [d], WHITE)

    def lens(x, z, sx, sz):
        disc(x, 0.06, z, (sx, 10, sz), WHITE)

    def _lens_run(a, b):
        length = b - a
        ell = 1.6
        if length <= ell:
            return [(a + b) / 2], max(length, 0.05)
        n = max(2, int(_m.ceil((length - ell) / (ell * 0.55))) + 1)
        return [a + ell / 2 + (length - ell) * i / (n - 1)
                for i in range(n)], ell

    def vline(x, z1, z2):
        lo = min(z1, z2) - LINE_T / 2
        hi = max(z1, z2) + LINE_T / 2
        centres, ell = _lens_run(lo, hi)
        for c in centres:
            lens(x, c, LINE_T, ell)
        dot(x, lo + LINE_T / 2, LINE_T)
        dot(x, hi - LINE_T / 2, LINE_T)

    def hline(z, x1, x2):
        lo = min(x1, x2) - LINE_T / 2
        hi = max(x1, x2) + LINE_T / 2
        centres, ell = _lens_run(lo, hi)
        for c in centres:
            lens(c, z, ell, LINE_T)
        dot(lo + LINE_T / 2, z, LINE_T)
        dot(hi - LINE_T / 2, z, LINE_T)

    disc(0, 0.03, 0, (RUNOFF_X * 2, 10, 44.0), GREEN_LIGHT)
    sw = 2 * L / STRIPES
    for i in range(STRIPES):
        col = GREEN_DARK if i % 2 == 1 else GREEN_LIGHT
        disc(-L + sw * (i + 0.5), 0.04, 0, (sw + 0.03, 10, 44.0), col)
    for sd in (-1, 1):
        disc(sd * (L + sw / 2), 0.04, 0, (sw + 0.03, 10, 44.0), GREEN_DARK)
    wcol = tuple(c * PITCH_LIGHT for c in WHITE)
    for s_ in (-1, 1):
        _loc(shape='circleOutline', position=(s_ * (L - SPOT_D), 0.05, 0),
             size=[2 * CIRCLE_R], color=wcol, opacity=1, drawShadow=False)
    for s_ in (-1, 1):
        lo, hi = ((L - PEN_D, L) if s_ > 0 else (-L, -(L - PEN_D)))
        for i in range(STRIPES):
            x0 = -L + sw * i
            l, r = max(x0, lo), min(x0 + sw, hi)
            if r - l > 0.01:
                disc((l + r) / 2, 0.055, 0, (r - l + 0.03, 10, 44.0),
                     GREEN_DARK if i % 2 == 1 else GREEN_LIGHT)
    _loc(shape='circleOutline', position=(0, 0.07, 0), size=[2 * CIRCLE_R],
         color=wcol, opacity=1, drawShadow=False)
    hline(W, -L, L)
    hline(-W, -L, L)
    vline(L, -W, W)
    vline(-L, -W, W)
    vline(0, -W, W)
    dot(0, 0, 0.32)
    for s in (-1, 1):
        vline(s * (L - PEN_D), -PEN_HW, PEN_HW)
        hline(PEN_HW, s * (L - PEN_D), s * L)
        hline(-PEN_HW, s * (L - PEN_D), s * L)
        vline(s * (L - GA_D), -GA_HW, GA_HW)
        hline(GA_HW, s * (L - GA_D), s * L)
        hline(-GA_HW, s * (L - GA_D), s * L)
        sx = s * (L - SPOT_D)
        dot(sx, 0, 0.32)
        for cz in (-W, W):
            cs = -1 if cz > 0 else 1
            for k in range(0, 91, 15):
                a = _m.radians(k)
                dot(s * L - s * 0.5 * _m.cos(a), cz + cs * 0.5 * _m.sin(a))


def _safe_draw_pitch() -> None:
    try:
        draw_pitch()
    except Exception:
        babase.print_exception()


try:
    if 'Soccer Stadium' not in babase.app.classic.maps:
        bs.register_map(SoccerMap)
except Exception:
    try:
        bs._map.register_map(SoccerMap)
    except Exception:
        babase.print_exception()
