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


MON_POS = (0.0, 3.0, -5.0)
MON_W, MON_H = 5.4, 3.0
MON_TITLE = 'Bslife Stadium \U0001F3DF'
MON_SUBS = (MON_TITLE, 'StudioBon')
MON_DT = 0.1
MON_GOAL_SCALE = 0.03
MON_SUB_EVERY = 15.0
MON_CAM_X = -18.0
MON_PLAN = (('score', 12.0), ('top', 7.0), ('score', 10.0),
            ('stats', 7.0), ('score', 10.0), ('side', 7.0))
MON_AVATAR = (
    '...DDDDDDD...',
    '..DBBBBBBBD..',
    '.DBBLLLBBBBD.',
    'DBBLLBBBBBBBD',
    'DBBBBBBBBBBBD',
    'DBWWWBBBWWWBD',
    'DBWKWBBBWKWBD',
    'DBWWWBBBWWWBD',
    'DBBBBBBBBBBBD',
    '.DBBBKKKBBBD.',
    '..DBBBBBBBD..',
    '...HHHHHHH...',
    '..HHHHHHHHH..',
)


def _mon_keys(d):
    return dict(sorted(d.items()))


class StadiumMonitor:
    GOLD = (1.0, 0.82, 0.2)
    INK = (0.04, 0.06, 0.18)
    PAPER = (0.95, 0.95, 0.98)
    GLOW = (0.1, 0.55, 1.0)
    NAVY = (0.03, 0.05, 0.16)


    def _box(self, x, y, w, h, col, layer, op=1.0, into=None):
        born = 0.0 if self._hid else op
        n = _loc(shape='box',
                 position=(self.cx + x, self.cy + y, self.cz + 0.03 * layer),
                 size=(w, h, 0.02), color=col, opacity=born,
                 drawShadow=False)
        if into is not None:
            into.append((n, op))
        return n

    def _txt(self, s, x, y, scale, col, layer, into=None, op=1.0,
             align='center', maxw=None):
        attrs = {'text': s, 'in_world': True,
                 'position': (self.cx + x, self.cy + y,
                              self.cz + 0.03 * layer),
                 'scale': scale, 'color': col, 'h_align': align,
                 'v_align': 'center', 'shadow': 0.6, 'flatness': 0.6}
        if maxw:
            attrs['maxwidth'] = maxw / scale
        born = 0.0 if self._hid else op
        try:
            a2 = dict(attrs)
            a2['opacity'] = born
            n = bs.newnode('text', attrs=a2)
        except Exception:
            n = bs.newnode('text', attrs=attrs)
        if into is not None:
            into.append((n, op))
        return n

    def _build_chrome(self) -> None:
        W, H, P = self.W, self.H, self.perm
        BW, BH = W + 0.42, H + 0.42

        def add(n, op=1.0):
            P.append((n, op))
            return n
        add(self._box(0.12, -0.12, BW + 0.1, BH + 0.1, (0, 0, 0), -1, 0.45))
        add(self._box(0, 0, BW, BH, (0.03, 0.03, 0.05), 0))
        add(self._box(0, BH / 2 - 0.02, BW, 0.04, (0.28, 0.30, 0.40), 0.4))
        add(self._box(-BW / 2 + 0.02, 0, 0.04, BH, (0.22, 0.24, 0.34), 0.4))
        add(self._box(0, -BH / 2 + 0.02, BW, 0.04, (0.0, 0.0, 0.01), 0.4))
        add(self._box(BW / 2 - 0.02, 0, 0.04, BH, (0.0, 0.0, 0.01), 0.4))
        for (x, y, w, h, op, th) in (
                (0, H / 2 + 0.06, W + 0.12, 0.05, 1.0, 0),
                (0, -H / 2 - 0.06, W + 0.12, 0.05, 1.0, 0),
                (-W / 2 - 0.06, 0, 0.05, H + 0.12, 1.0, 0),
                (W / 2 + 0.06, 0, 0.05, H + 0.12, 1.0, 0)):
            add(self._box(x, y, w, h, self.GLOW, 1, op))
        n = 10
        for i in range(n):
            add(self._box(0, H / 2 - (i + 0.5) * H / n, W, H / n + 0.006,
                          _mix((0.12, 0.04, 0.30), (0.01, 0.09, 0.32),
                               i / float(n - 1)), 2))
        sh = add(self._box(-W / 2 + 0.3, 0, 0.5, H, WHITE, 15, 0.0))
        z = self.cz + 0.03 * 15
        bs.animate_array(sh, 'position', 3, _mon_keys({
            0.0: (self.cx - W / 2 + 0.3, self.cy, z),
            1.4: (self.cx + W / 2 - 0.3, self.cy, z),
            9.0: (self.cx + W / 2 - 0.3, self.cy, z)}), loop=True)
        bs.animate(sh, 'opacity', _mon_keys({
            0.0: 0.0, 0.2: 0.10, 1.2: 0.10, 1.4: 0.0, 9.0: 0.0}), loop=True)
        hx, hy = W / 2 + 0.17, H / 2 + 0.17
        pts = []
        nh, nv = 20, 10
        for i in range(nh + 1):
            x = -hx + 2 * hx * i / nh
            pts.append((x, hy))
            pts.append((x, -hy))
        for j in range(1, nv):
            y = -hy + 2 * hy * j / nv
            pts.append((-hx, y))
            pts.append((hx, y))
        period = 3.0
        for k, (x, y) in enumerate(pts):
            d = self._box(x, y, 0.05, 0.05, (0.2, 0.35, 0.6), 1.5)
            P.append((d, 1.0))
            ph = max(0.001, (k % 40) / 40.0 * 2.3)
            bs.animate_array(d, 'color', 3, _mon_keys({
                0.0: (0.12, 0.25, 0.5), ph: (0.12, 0.25, 0.5),
                ph + 0.12: (0.7, 0.95, 1.0), ph + 0.5: (0.12, 0.25, 0.5),
                period: (0.12, 0.25, 0.5)}), loop=True)
        add(self._txt('BSLIFE STADIUM', 0, -H / 2 - 0.03, 0.0052,
                      (0.75, 0.78, 0.9), 2.5))
        try:
            lt = bs.newnode('light', attrs={
                'position': (self.cx, self.cy - 1.3, self.cz + 0.9),
                'color': (0.2, 0.5, 1.0), 'radius': 0.22, 'intensity': 0.3,
                'height_attenuated': False, 'volume_intensity_scale': 0.15})
            P.append((lt, None))
        except Exception:
            pass


    @staticmethod
    def _fade_in(lst, t=0.35) -> None:
        for n, op in lst:
            try:
                if op:
                    bs.animate(n, 'opacity', {0: 0.0, t: op})
            except Exception:
                pass


    def show(self, name, **kw) -> None:
        if self.mode:
            self._drop(self.mode)
        self.mode = name
        lst = self._group(name, getattr(self, '_b_' + name), **kw)
        self._fade_in(lst)

    def _resume(self) -> None:
        self.tok += 1
        self.sub_tok += 1
        self.idx = 0
        self._step(self.tok)
        bs.timer(6.0, bs.Call(self._sub_loop, self.sub_tok))

    def _step(self, tok) -> None:
        if tok != self.tok or self.busy:
            return
        name, dur = MON_PLAN[self.idx % len(MON_PLAN)]
        self.idx += 1
        self.show(name)
        bs.timer(dur, bs.Call(self._step, tok))

    def _sub_loop(self, stok) -> None:
        if stok != self.sub_tok:
            return
        if not self.busy and self.mode:
            self._show_sub()
        bs.timer(MON_SUB_EVERY, bs.Call(self._sub_loop, stok))

    def _show_sub(self) -> None:
        msgs = list(MON_SUBS)
        if self.last_goal:
            msgs.append('⚽  ' + self.last_goal)
        txt = msgs[self.sub_i % len(msgs)]
        self.sub_i += 1
        lst = self._group('sub', self._b_sub, text=txt)
        self._fade_in(lst, 0.3)
        bs.timer(4.2, bs.Call(self._drop, 'sub'))

    def _b_sub(self, lst, text='') -> None:
        W, H = self.W, self.H
        y = -H / 2 + 0.14
        self._box(0, y, W, 0.28, (0.0, 0.0, 0.0), 11, 0.82, lst)
        self._box(0, y + 0.14, W, 0.025, self.GOLD, 11.2, 1.0, lst)
        self._txt(text, 0, y - 0.01, 0.0115, self.GOLD, 13, lst, 1.0,
                  maxw=W - 0.4)

    def _begin_event(self) -> None:
        self.tok += 1
        self.sub_tok += 1
        self.busy = True
        for g in ('sub', 'ann', 'goal'):
            self._drop(g, fade=False)
        if self.mode:
            self._drop(self.mode, fade=False)
            self.mode = None

    def _end_event(self, ev) -> None:
        if ev != self.evt:
            return
        for g in ('ann', 'goal'):
            self._drop(g)
        if self.mode:
            self._drop(self.mode)
            self.mode = None
        self.busy = False
        self.replaying = False
        if not self.final:
            self._resume()

    def _minute(self) -> str:
        return "%d'" % (int(self.secs) // 60 + 1)
















    def _title3d(self, lst, txt, y, color, t_in, t_out, flash=False,
                 layer0=14) -> None:
        s = min(MON_GOAL_SCALE, 4.6 / (19.0 * max(1, len(txt))))
        deep, step = 8, 0.012
        c0 = _mix(color, (0, 0, 0), 0.35)
        c1 = (0.02, 0.02, 0.05)
        end = t_out if t_out else 14.0
        times = [0.0, t_in, t_in + 0.25, t_in + 0.5]
        tt = t_in + 0.9
        while tt < end:
            times.append(tt)
            tt += 0.4
        for k in range(deep, -1, -1):
            col = WHITE if k == 0 else _mix(c0, c1, k / float(deep))
            layer = layer0 + (deep - k) * 0.13
            n = self._txt(txt, 0, y, 0.0001, col, layer, lst, 1.0)
            z = self.cz + 0.03 * layer
            keys = {}
            for t in times:
                a = t - t_in
                dv = 0.0 if a < 0 else (min(1.6, a / 0.25 * 1.6)
                                        if a < 0.25 else
                                        (1.6 - 0.6 * (a - 0.25) / 0.25
                                         if a < 0.5 else 1.0))
                bob = 0.04 * math.sin(a * 2.6) if a > 0.4 else 0.0
                keys[t] = (self.cx + k * step * dv * 0.8,
                           self.cy + y - k * step * dv * 0.8 + bob, z)
            bs.animate_array(n, 'position', 3, _mon_keys(keys))
            sk = {0.0: 0.0001, t_in: 0.0001, t_in + 0.2: s * 1.35,
                  t_in + 0.38: s * 0.92, t_in + 0.5: s}
            ok = {0.0: 0.0, t_in: 0.0, t_in + 0.08: 1.0}
            if t_out:
                sk[t_out - 0.3] = s
                sk[t_out] = s * 1.1
                ok[t_out - 0.35] = 1.0
                ok[t_out] = 0.0
            bs.animate(n, 'scale', _mon_keys(sk))
            bs.animate(n, 'opacity', _mon_keys(ok))
            if flash and k == 0:
                bs.animate_array(n, 'color', 3, _mon_keys({
                    0.0: WHITE, 0.3: self.GOLD, 0.6: WHITE, 0.9: self.GOLD,
                    1.2: WHITE}), loop=True)

    def _fade_win(self, nodes, t_in, t_out) -> None:
        for nd in nodes:
            ok = {0.0: 0.0, t_in: 0.0, t_in + 0.3: 1.0}
            if t_out:
                ok[t_out - 0.35] = 1.0
                ok[t_out] = 0.0
            bs.animate(nd, 'opacity', _mon_keys(ok))


    def _b_goal(self, lst, color, name, sa, sb, tid, body, hl, minute):
        W, H = self.W, self.H
        end = 2.95
        bg = self._box(0, 0, W, H, _mix(color, (0, 0, 0), 0.55), 12, 1.0, lst)
        bs.animate(bg, 'opacity', _mon_keys(
            {0.0: 0.0, 0.1: 1.0, end - 0.4: 1.0, end: 0.0}))
        fl = self._box(0, 0, W, H, WHITE, 12.2, 1.0, lst)
        bs.animate(fl, 'opacity', _mon_keys({0.0: 0.0, 0.04: 0.9, 0.4: 0.0}))
        for k in range(7):
            x = -2.4 + 0.8 * k
            r = self._box(x, 0, 0.22, H, _mix(color, WHITE, 0.5), 12.1, 1.0,
                          lst)
            lo, hi = 0.05 + 0.08 * (k % 2), 0.30
            bs.animate(r, 'opacity', _mon_keys(
                {0.0: lo, 0.4: hi, 0.8: lo}), loop=True)
        pal = (self.GOLD, WHITE, color, (0.3, 0.9, 1.0), (1.0, 0.3, 0.8))
        for i in range(26):
            x = random.uniform(-2.5, 2.5)
            t0 = random.uniform(0.2, 1.2)
            dur = random.uniform(1.3, 2.0)
            sz = random.uniform(0.06, 0.12)
            cf = self._box(x, 1.6, sz, sz, pal[i % len(pal)], 13.5, 1.0, lst)
            z = self.cz + 0.03 * 13.5
            bs.animate_array(cf, 'position', 3, _mon_keys({
                0.0: (self.cx + x, self.cy + 1.6, z),
                t0: (self.cx + x, self.cy + 1.6, z),
                t0 + dur: (self.cx + x + random.uniform(-0.5, 0.5),
                           self.cy - 1.6, z)}))
            bs.animate(cf, 'opacity', _mon_keys(
                {0.0: 0.0, t0: 0.0, t0 + 0.1: 1.0, t0 + dur - 0.2: 1.0,
                 t0 + dur: 0.0}))
        self._title3d(lst, 'GOAL!', 0.55, color, 0.0, end, True)
        self._avatar(lst, -1.95, -0.85, 0.1, body, hl, 0.7, end)
        a = self._txt(str(name)[:18], -1.1, -0.6, 0.024, WHITE, 14, lst,
                      align='left', maxw=3.6)
        b = self._txt('%s   %s' % (self.names[tid], minute), -1.1, -0.98,
                      0.011, self.GOLD, 14, lst, align='left')
        c = self._txt('%s  %d - %d  %s' % (self.names[0], sa, sb,
                                           self.names[1]),
                      -1.1, -1.28, 0.014, WHITE, 14, lst, align='left')
        self._fade_win([a, b, c], 0.8, end)

    def goal(self, team_idx, color, name, sa, sb, side, frames, scorer):
        self.evt += 1
        ev = self.evt
        self.score = [sa, sb]
        self._begin_event()
        minute = self._minute()
        self.last_goal = '%s %s' % (name, minute)
        self.last_color = color
        self.last_min = minute
        body, hl = color, color
        try:
            body = tuple(scorer.color)[:3]
            hl = tuple(scorer.highlight)[:3]
        except Exception:
            pass
        n = 0
        for i in range(len(frames) - 1, -1, -1):
            if frames[i][0] is None:
                break
            n += 1
        frames = frames[len(frames) - n:]
        total = 0.45 + max(0, len(frames) - 1) * MON_DT
        self.busy_until = bs.time() + 2.95 + total + 1.6
        self._group('goal', self._b_goal, hidden=True, color=color, name=name,
                    sa=sa, sb=sb, tid=team_idx, body=body, hl=hl,
                    minute=minute)
        bs.timer(2.95, bs.Call(self._to_replay, ev, name, side, frames,
                               scorer, total))

    def _to_replay(self, ev, name, side, frames, scorer, total) -> None:
        if ev != self.evt:
            return
        self._drop('goal')
        if len(frames) < 5:
            self._end_event(ev)
            return
        rp = {'frames': frames, 'name': name, 'side': side, 'scorer': scorer,
              'color': self.last_color, 'minute': self.last_min}
        self.show('top', replay=rp)
        bs.timer(total + 1.6, bs.Call(self._end_event, ev))

    def _b_ann(self, lst, text, sub, color, dur) -> None:
        W, H = self.W, self.H
        bg = self._box(0, 0, W, H, _mix(color, (0, 0, 0), 0.5), 12, 1.0, lst)
        bs.animate(bg, 'opacity', _mon_keys(
            {0.0: 0.0, 0.2: 1.0, dur - 0.3: 1.0, dur: 0.0}))
        self._title3d(lst, text, 0.25, color, 0.0, dur)
        if sub:
            t = self._txt(sub, 0, -0.9, 0.016, self.GOLD, 14, lst)
            self._fade_win([t], 0.5, dur)

    def announce(self, text, sub='', color=None, dur=3.2) -> None:
        if self.final:
            return
        if self.busy and bs.time() < self.busy_until:
            return
        self.evt += 1
        ev = self.evt
        self._begin_event()
        self.busy_until = bs.time() + dur
        self._group('ann', self._b_ann, hidden=True, text=text, sub=sub,
                    color=color or (0.1, 0.3, 0.9), dur=dur)
        bs.timer(dur + 0.05, bs.Call(self._end_event, ev))


    def full_time(self, sa, sb) -> None:
        if self.final:
            return
        if self.busy and bs.time() < self.busy_until:
            return
        self.final = True
        self.evt += 1
        self._begin_event()
        self.score = [sa, sb]
        self._group('ft', self._b_ft, hidden=False, sa=sa, sb=sb)

    def __init__(self, names, colors, stats_fn=None) -> None:
        self.names = names
        self.colors = colors
        self.stats_fn = stats_fn
        self.cx, self.cy, self.cz = MON_POS
        self.W, self.H = MON_W, MON_H
        self.perm = []
        self.live_groups = {}
        self.reg = {}
        self._reg_cur = {}
        self.mode = None
        self.tok = 0
        self.sub_tok = 0
        self.evt = 0
        self.idx = 0
        self.busy = False
        self.busy_until = 0.0
        self.final = False
        self.replaying = False
        self._hid = False
        self.score = [0, 0]
        self.secs = 0
        self.clock = '00:00'
        self.label = '1ST HALF'
        self.pfrac = 0.5
        self.slots = []
        self.ball_slot = None
        self.trail = []
        self.thist = []
        self.tmap = None
        self.last_goal = ''
        self.last_color = (1, 1, 1)
        self.last_min = ''
        self.sub_i = 0
        self._build_chrome()
        self._resume()

    def _group(self, gname, builder, hidden=True, **kw):
        self._drop(gname, fade=False)
        lst = []
        self._hid = hidden
        self._reg_cur = {}
        try:
            builder(lst, **kw)
        except Exception:
            babase.print_exception()
        self._hid = False
        self.reg[gname] = self._reg_cur
        self.live_groups[gname] = lst
        return lst

    def _drop(self, name, fade=True) -> None:
        lst = self.live_groups.pop(name, None)
        self.reg.pop(name, None)
        if name in ('top', 'side'):
            self.slots = []
            self.ball_slot = None
            self.trail = []
            self.thist = []
            self.replaying = False
        if not lst:
            return
        for n, op in lst:
            try:
                if fade and op:
                    bs.animate(n, 'opacity', {0: op, 0.25: 0.0})
                    bs.timer(0.3, bs.Call(_kill_node, n))
                else:
                    _kill_node(n)
            except Exception:
                pass

    def _panel(self, lst, x, y, w, h, top, bot, layer, n=4, gloss=True,
               border=None, bth=0.03, op=1.0, shadow=True):
        if shadow:
            self._box(x + 0.05, y - 0.05, w, h, (0, 0, 0), layer - 0.3,
                      0.4 * op, lst)
        for i in range(n):
            self._box(x, y + h / 2 - (i + 0.5) * h / n, w, h / n + 0.004,
                      _mix(top, bot, i / float(max(1, n - 1))), layer, op, lst)
        if gloss:
            self._box(x, y + h / 2 - h * 0.06, w, h * 0.1, WHITE,
                      layer + 0.1, 0.18 * op, lst)
        if border:
            for (bx, by, bw, bh) in (
                    (x, y + h / 2 - bth / 2, w, bth),
                    (x, y - h / 2 + bth / 2, w, bth),
                    (x - w / 2 + bth / 2, y, bth, h),
                    (x + w / 2 - bth / 2, y, bth, h)):
                self._box(bx, by, bw, bh, border, layer + 0.2, op, lst)

    def _bgfill(self, lst, top, bot, layer=3, n=8) -> None:
        W, H = self.W, self.H
        for i in range(n):
            self._box(0, H / 2 - (i + 0.5) * H / n, W, H / n + 0.006,
                      _mix(top, bot, i / float(n - 1)), layer, 1.0, lst)
        self._stripes(lst, layer + 0.2)

    def _stripes(self, lst, layer) -> None:
        W, H = self.W, self.H
        for k in range(6):
            self._box(-2.25 + 0.9 * k, 0, 0.4, H, WHITE, layer, 0.045, lst)

    def _reg_sc(self, node, i, scale) -> None:
        self._reg_cur.setdefault('sc', []).append((node, i, scale))

    def _b_score(self, lst) -> None:
        W, H = self.W, self.H
        R = self._reg_cur
        self._stripes(lst, 3.2)
        self._panel(lst, 0, 1.27, W - 0.1, 0.34, (0.12, 0.14, 0.32),
                    (0.0, 0.0, 0.06), 4, 3, True, None)
        self._box(0, 1.1, W - 0.1, 0.025, self.GOLD, 4.4, 1.0, lst)
        self._txt(MON_TITLE, 0, 1.28, 0.0095, self.GOLD, 7, lst)
        self._txt('MATCH DAY', -2.05, 1.28, 0.0072, WHITE, 7, lst, 0.85)
        pill = self._box(2.15, 1.28, 0.55, 0.2, (0.85, 0.1, 0.1), 5, 1.0, lst)
        lv = self._txt('LIVE', 2.15, 1.28, 0.0075, WHITE, 7, lst)
        for nd in (pill, lv):
            bs.animate(nd, 'opacity', _mon_keys(
                {0.0: 1.0, 0.8: 1.0, 0.9: 0.25, 1.4: 0.25, 1.5: 1.0}),
                loop=True)
        for i, sx in enumerate((-1, 1)):
            c = self.colors[i]
            self._panel(lst, sx * 1.7, 0.3, 1.7, 1.1, _mix(c, WHITE, 0.15),
                        _mix(c, (0, 0, 0), 0.5), 4, 6, True, WHITE, 0.025)
            self._txt(self.names[i], sx * 1.7, 0.45, 0.026, WHITE, 7, lst)
            self._txt('HOME' if i == 0 else 'AWAY', sx * 1.7, 0.0, 0.0068,
                      WHITE, 7, lst, 0.8)
            self._panel(lst, sx * 0.62, 0.3, 0.85, 1.2, (0.12, 0.14, 0.34),
                        (0.0, 0.0, 0.06), 4, 6, True, c, 0.03)
            nd = self._txt(str(self.score[i]), sx * 0.62, 0.3, 0.045, WHITE,
                           7, lst)
            self._reg_sc(nd, i, 0.045)
        self._txt(':', 0, 0.3, 0.035, WHITE, 7, lst)
        self._panel(lst, 0, -0.6, 2.6, 0.5, (0.12, 0.12, 0.18), (0, 0, 0), 4,
                    3, True, self.GOLD, 0.025)
        c1 = self._txt(self.clock, -0.55, -0.6, 0.0175, WHITE, 7, lst)
        c2 = self._txt(self.label, 0.75, -0.6, 0.0085, self.GOLD, 7, lst)
        R.setdefault('clk', []).append(c1)
        R.setdefault('half', []).append(c2)
        self._poss_bar(lst, 0, -1.12, 3.4, 0.18, 4.0)
        self._apply_poss(force=True)

    def _poss_bar(self, lst, x, y, full, h, layer) -> None:
        self._panel(lst, x, y, full + 1.3, h + 0.24, (0.10, 0.12, 0.30),
                    (0.0, 0.0, 0.05), layer, 4, True, self.GLOW, 0.02)
        self._txt('POSSESSION', x, y + h / 2 + 0.07, 0.0058, WHITE, 7, lst,
                  0.85)
        self._box(x, y, full + 0.04, h + 0.04, (0, 0, 0), layer + 0.3, 0.8,
                  lst)
        pp = {'x': x, 'y': y, 'full': full, 'h': h, 'layer': layer + 0.5,
              'pct': None}
        pp['pa'] = self._box(x, y, full / 2, h, self.colors[0],
                             layer + 0.5, 1.0, lst)
        pp['pb'] = self._box(x, y, full / 2, h, self.colors[1],
                             layer + 0.5, 1.0, lst)
        pp['ga'] = self._box(x, y, full / 2, h * 0.4, WHITE, layer + 0.7,
                             0.28, lst)
        pp['gb'] = self._box(x, y, full / 2, h * 0.4, WHITE, layer + 0.7,
                             0.28, lst)
        pp['ta'] = self._txt('50%', x - full / 2 - 0.35, y, 0.012, WHITE, 7,
                             lst)
        pp['tb'] = self._txt('50%', x + full / 2 + 0.35, y, 0.012, WHITE, 7,
                             lst)
        self._reg_cur['poss'] = pp

    def set_scores(self, a: int, b: int) -> None:
        old = list(self.score)
        self.score = [a, b]
        for ref in list(self.reg.values()):
            for (nd, i, sc) in ref.get('sc', ()):
                try:
                    nd.text = str(self.score[i])
                    if self.score[i] != old[i]:
                        bs.animate(nd, 'scale', {0: sc * 2.0, 0.45: sc})
                        bs.animate_array(nd, 'color', 3, {
                            0.0: self.GOLD, 1.5: self.GOLD, 2.2: WHITE})
                except Exception:
                    pass

    def set_time(self, seconds, label: str) -> None:
        try:
            self.secs = max(0, int(seconds))
            t = '%02d:%02d' % (self.secs // 60, self.secs % 60)
            if t != self.clock:
                self.clock = t
                for ref in self.reg.values():
                    for nd in ref.get('clk', ()):
                        nd.text = t
            if label != self.label:
                self.label = label
                for ref in self.reg.values():
                    for nd in ref.get('half', ()):
                        nd.text = label
        except Exception:
            pass

    def set_poss(self, pa: float, pb: float) -> None:
        tot = pa + pb
        p = 0.5 if tot <= 0 else pa / tot
        self.pfrac = min(0.97, max(0.03, p))
        self._apply_poss()

    def _apply_poss(self, force=False) -> None:
        pct = int(round(self.pfrac * 100))
        for ref in list(self.reg.values()):
            try:
                pp = ref.get('poss')
                if pp and (force or pp['pct'] != pct):
                    pp['pct'] = pct
                    full = pp['full']
                    wa = full * self.pfrac
                    wb = full - wa
                    z = self.cz + 0.03 * pp['layer']
                    zg = z + 0.03 * 0.2
                    x0, y, h = pp['x'], pp['y'], pp['h']
                    pa_c = self.cx + x0 - full / 2 + wa / 2
                    pb_c = self.cx + x0 + full / 2 - wb / 2
                    pp['pa'].size = (wa, h, 0.02)
                    pp['pa'].position = (pa_c, self.cy + y, z)
                    pp['pb'].size = (wb, h, 0.02)
                    pp['pb'].position = (pb_c, self.cy + y, z)
                    pp['ga'].size = (wa, h * 0.4, 0.02)
                    pp['ga'].position = (pa_c, self.cy + y + h * 0.28, zg)
                    pp['gb'].size = (wb, h * 0.4, 0.02)
                    pp['gb'].position = (pb_c, self.cy + y + h * 0.28, zg)
                    pp['ta'].text = '%d%%' % pct
                    pp['tb'].text = '%d%%' % (100 - pct)
                for (nd, i) in ref.get('pcts', ()):
                    if force or ref.get('pct_v') != pct:
                        nd.text = '%d%%' % (pct if i == 0 else 100 - pct)
                ref['pct_v'] = pct
            except Exception:
                pass

    def _b_stats(self, lst) -> None:
        W, H = self.W, self.H
        self._stripes(lst, 3.2)
        self._panel(lst, 0, 1.2, W - 0.1, 0.42, (0.12, 0.14, 0.32),
                    (0.0, 0.0, 0.06), 4, 3, True, self.GOLD, 0.025)
        self._txt('⚽  TOP SCORERS', 0, 1.2, 0.0165, self.GOLD, 7, lst)
        try:
            data = self.stats_fn() if self.stats_fn else {}
        except Exception:
            data = {}
        rows = sorted(data.items(), key=lambda kv: -kv[1].get('n', 0))[:5]
        medal = ((1.0, 0.82, 0.2), (0.8, 0.82, 0.88), (0.82, 0.5, 0.25),
                 (0.6, 0.7, 0.9), (0.6, 0.7, 0.9))
        if not rows:
            self._txt('NO GOALS YET', 0, 0.1, 0.02, WHITE, 7, lst, 0.8)
            self._txt('Be the first to score!', 0, -0.35, 0.011, self.GOLD,
                      7, lst)
            return
        for i, (name, info) in enumerate(rows):
            y = 0.7 - i * 0.42
            tid = info.get('team', 0)
            col = self.colors[tid] if tid in (0, 1) else WHITE
            self._panel(lst, 0, y, W - 0.8, 0.36, (0.16, 0.18, 0.38),
                        (0.03, 0.04, 0.14), 4, 3, True, None, 0.02)
            self._box(-2.0, y, 0.1, 0.32, col, 5, 1.0, lst)
            self._txt(str(i + 1), -1.8, y, 0.016, medal[i], 7, lst)
            self._txt(str(name)[:16], -1.5, y, 0.0125, WHITE, 7, lst,
                      align='left', maxw=3.0)
            self._txt(str(info.get('n', 0)), 2.15, y, 0.018, medal[i], 7,
                      lst)
            self._txt('⚽', 1.8, y, 0.011, WHITE, 7, lst, 0.8)

    def _cam_header(self, lst, title, mini=True) -> None:
        W = self.W
        R = self._reg_cur
        self._panel(lst, 0, 1.27, W - 0.1, 0.34, (0.14, 0.16, 0.36),
                    (0.0, 0.0, 0.07), 4, 3, True, None)
        self._box(0, 1.1, W - 0.1, 0.025, self.GLOW, 4.4, 1.0, lst)
        rec = self._box(-2.45, 1.27, 0.11, 0.11, (1.0, 0.15, 0.15), 6, 1.0,
                        lst)
        bs.animate(rec, 'opacity', _mon_keys(
            {0.0: 1.0, 0.6: 1.0, 0.7: 0.15, 1.2: 0.15, 1.3: 1.0}), loop=True)
        self._txt(title, -2.3, 1.27, 0.0095, WHITE, 7, lst, align='left')
        c = self._txt(self.clock, 2.2, 1.27, 0.013, self.GOLD, 7, lst)
        R.setdefault('clk', []).append(c)
        if mini:
            self._txt(self.names[0], -0.55, 1.27, 0.0085, WHITE, 7, lst)
            self._txt(self.names[1], 0.55, 1.27, 0.0085, WHITE, 7, lst)
            for i, sx in enumerate((-1, 1)):
                nd = self._txt(str(self.score[i]), sx * 0.25, 1.27, 0.017,
                               WHITE, 7, lst)
                self._reg_sc(nd, i, 0.017)
            self._txt('-', 0, 1.27, 0.014, WHITE, 7, lst)

    def _team_panels(self, lst) -> None:
        R = self._reg_cur
        R['pcts'] = []
        for i, sx in enumerate((-1, 1)):
            c = self.colors[i]
            x = sx * 2.2
            self._panel(lst, x, -0.12, 0.85, 2.1, _mix(c, WHITE, 0.12),
                        _mix(c, (0, 0, 0), 0.55), 4, 6, True, WHITE, 0.02)
            self._txt(self.names[i], x, 0.78, 0.0165, WHITE, 7, lst)
            self._txt('GOALS', x, 0.5, 0.0065, WHITE, 7, lst, 0.85)
            nd = self._txt(str(self.score[i]), x, 0.14, 0.042, WHITE, 7, lst)
            self._reg_sc(nd, i, 0.042)
            self._box(x, -0.2, 0.6, 0.02, WHITE, 5, 0.5, lst)
            self._txt('POSSESSION', x, -0.4, 0.0058, WHITE, 7, lst, 0.85)
            pc = self._txt('50%', x, -0.68, 0.015, self.GOLD, 7, lst)
            R['pcts'].append((pc, i))
        self._apply_poss(force=True)

    def _pitch2d(self, lst, MW, MH, ox, oy, hit_side=None):
        kx, kz = MW / 20.8, MH / 10.4

        def mp(x, z, layer):
            return (self.cx + ox + x * kx, self.cy + oy - z * kz,
                    self.cz + 0.03 * layer)

        def bx(x, z, w, h, col, layer, op=1.0):
            return self._box(ox + x * kx, oy - z * kz, w, h, col, layer, op,
                             lst)
        self._box(ox + 0.05, oy - 0.05, MW + 0.1, MH + 0.1, (0, 0, 0), 4.6,
                  0.5, lst)
        self._box(ox, oy, MW + 0.08, MH + 0.08, (0.95, 1.0, 0.95), 4.8, 1.0,
                  lst)
        self._box(ox, oy, MW, MH, (0.05, 0.28, 0.08), 5.0, 1.0, lst)
        for i in range(9):
            if i % 2:
                self._box(ox - MW / 2 + MW * (i + 0.5) / 9, oy, MW / 9, MH,
                          (0.09, 0.40, 0.12), 5.3, 1.0, lst)
        self._box(ox, oy + MH * 0.38, MW, MH * 0.24, WHITE, 5.4, 0.05, lst)
        lt, L, PW = 0.022, PITCH_L, PITCH_W
        lc = (0.96, 1.0, 0.96)
        bx(0, PW, 2 * L * kx, lt, lc, 6)
        bx(0, -PW, 2 * L * kx, lt, lc, 6)
        bx(L, 0, lt, 2 * PW * kz, lc, 6)
        bx(-L, 0, lt, 2 * PW * kz, lc, 6)
        bx(0, 0, lt, 2 * PW * kz, lc, 6)
        for sg in (-1, 1):
            for depth, hw in ((PEN_D, PEN_HW), (GA_D, GA_HW)):
                bx(sg * (L - depth), 0, lt, 2 * hw * kz, lc, 6)
                for zz in (-hw, hw):
                    bx(sg * (L - depth / 2), zz, depth * kx, lt, lc, 6)
            bx(sg * (L - PEN_D / 2), 0, PEN_D * kx, 2 * PEN_HW * kz, WHITE,
               5.5, 0.07)
            bx(sg * (L - SPOT_D), 0, 0.04, 0.04, lc, 6)
        for k in range(24):
            a = k * math.pi / 12
            bx(CIRCLE_R * math.cos(a), CIRCLE_R * math.sin(a), 0.03, 0.03,
               lc, 6)
        bx(0, 0, 0.045, 0.045, lc, 6)
        goals = []
        for sg in (-1, 1):
            hit = hit_side is not None and sg == hit_side
            goals.append(bx(sg * (L + 0.6), 0, 1.2 * kx, GOAL_W * kz,
                            self.GOLD if hit else (0.85, 0.9, 1.0), 6.5,
                            1.0 if hit else 0.8))
        self.tmap = mp
        self.tk = (kx, kz, ox, oy)
        return goals

    SLOT_OFF = ((0, 0), (0, 0), (0, 0), (0, 0), (-0.03, 0.035))
    SLOT_LAY = (0.0, 0.0, 0.15, 0.15, 0.3)
    SLOT_OP = (1.0, 1.0, 1.0, 1.0, 0.6)

    def _mk_slot(self, lst, layer, op):
        d = 0.19
        dark = (0.02, 0.02, 0.06)
        n = [self._box(0, 0, d, d * 0.62, dark, layer, op, lst),
             self._box(0, 0, d * 0.62, d, dark, layer, op, lst),
             self._box(0, 0, 0.15, 0.093, WHITE, layer + 0.15, op, lst),
             self._box(0, 0, 0.093, 0.15, WHITE, layer + 0.15, op, lst),
             self._box(0, 0, 0.045, 0.045, WHITE, layer + 0.3, op * 0.6, lst)]
        return {'n': n, 'on': op > 0, 'team': None}

    def _put_slot(self, slot, p, tid=None) -> None:
        for i, nd in enumerate(slot['n']):
            ox, oy = self.SLOT_OFF[i]
            nd.position = (p[0] + ox, p[1] + oy, p[2] + 0.03 * self.SLOT_LAY[i])
        if tid is not None and slot['team'] != tid:
            slot['team'] = tid
            c = self.colors[tid] if tid < 2 else WHITE
            slot['n'][2].color = c
            slot['n'][3].color = c

    def _vis(self, slot, on) -> None:
        if slot['on'] == on:
            return
        slot['on'] = on
        for i, nd in enumerate(slot['n']):
            nd.opacity = self.SLOT_OP[i] if on else 0.0

    def _b_top(self, lst, replay=None) -> None:
        W, H = self.W, self.H
        self._bgfill(lst, (0.05, 0.09, 0.26), (0.01, 0.03, 0.12))
        MW, MH, ox, oy = 3.3, 1.65, 0.0, -0.12
        if replay is None:
            self._cam_header(lst, 'LIVE CAM  ·  TOP VIEW', mini=False)
            self._team_panels(lst)
            goals = self._pitch2d(lst, MW, MH, ox, oy)
            self._poss_bar(lst, 0, -1.2, 2.2, 0.1, 4.0)
            self._apply_poss(force=True)
            self.slots = [self._mk_slot(lst, 8.0, 0.0) for _ in range(12)]
            self.ball_slot = [
                self._box(0, 0, 0.27, 0.27, self.GOLD, 8.8, 0.0, lst),
                self._box(0, 0, 0.17, 0.17, (0.02, 0.02, 0.06), 9.0, 0.0,
                          lst),
                self._box(0, 0, 0.12, 0.12, WHITE, 9.2, 0.0, lst)]
            self.ball_on = False
            self.trail = [self._box(0, 0, 0.07 - 0.008 * i, 0.07 - 0.008 * i,
                                    self.GOLD, 8.6, 0.0, lst)
                          for i in range(6)]
            return
        self._cam_header(lst, 'REPLAY', mini=True)
        rb = self._box(-2.1, 1.27, 0.0001, 0.0001, (0, 0, 0), 5, 0.0, lst)
        rb = self._box(-2.45 + 0.55, 1.27, 1.1, 0.3, (0.85, 0.1, 0.1), 5.5,
                       1.0, lst)
        rt = self._txt('REPLAY', -1.9, 1.27, 0.0105, WHITE, 8, lst)
        for nd, bx0 in ((rb, -1.9), (rt, -1.9)):
            z = nd.position[2]
            bs.animate_array(nd, 'position', 3, _mon_keys({
                0.0: (self.cx + bx0 - 2.5, nd.position[1], z),
                0.4: (self.cx + bx0, nd.position[1], z)}))
        frames = replay['frames']
        dt = MON_DT
        t0 = 0.45
        total = t0 + (len(frames) - 1) * dt
        side = replay['side']
        gcol = replay['color']
        for i, sx in enumerate((-1, 1)):
            x = sx * 2.2
            if i == 0:
                self._panel(lst, x, -0.12, 0.85, 2.1,
                            _mix(gcol, WHITE, 0.12), _mix(gcol, (0, 0, 0),
                                                           0.55),
                            4, 6, True, self.GOLD, 0.025)
                self._txt('GOAL', x, 0.8, 0.0125, self.GOLD, 7, lst)
                self._txt(str(replay['name'])[:14], x, 0.38, 0.0115, WHITE,
                          7, lst, maxw=0.78)
                self._txt(replay['minute'], x, -0.15, 0.03, self.GOLD, 7, lst)
                self._txt('⚽', x, -0.6, 0.02, WHITE, 7, lst)
            else:
                self._panel(lst, x, -0.12, 0.85, 2.1, (0.14, 0.16, 0.36),
                            (0.0, 0.0, 0.07), 4, 6, True, WHITE, 0.02)
                for j in range(2):
                    yy = 0.62 - j * 0.9
                    self._txt(self.names[j], x, yy + 0.18, 0.0095,
                              self.colors[j], 7, lst)
                    nd = self._txt(str(self.score[j]), x, yy - 0.12, 0.034,
                                   WHITE, 7, lst)
                    self._reg_sc(nd, j, 0.034)
        goals = self._pitch2d(lst, MW, MH, ox, oy, side)
        pl = {}
        for i, fr in enumerate(frames):
            for (tid, key, x, z) in fr[1]:
                pl.setdefault(id(key), (tid, key, {}))[2][i] = (x, z)
        plist = list(pl.values())[:12]
        slots = [self._mk_slot(lst, 8.0, 1.0 if i < len(plist) else 0.0)
                 for i in range(12)]
        tm = self.tmap

        def follow(node, pts, layer, dx=0.0, dy=0.0):
            keys = {}
            for i, p in pts.items():
                q = tm(p[0], p[1], layer)
                keys[t0 + i * dt] = (q[0] + dx, q[1] + dy, q[2])
            keys[0.0] = keys[min(keys)]
            bs.animate_array(node, 'position', 3, _mon_keys(keys))
        for si, (tid, key, pts) in enumerate(plist):
            slot = slots[si]
            c = self.colors[tid] if tid < 2 else WHITE
            slot['n'][2].color = c
            slot['n'][3].color = c
            hero = key is replay['scorer']
            if hero:
                for k in (0, 1):
                    slot['n'][k].color = self.GOLD
                    slot['n'][k].size = ((0.26, 0.16, 0.02) if k == 0
                                         else (0.16, 0.26, 0.02))
            for i, nd in enumerate(slot['n']):
                ox_, oy_ = self.SLOT_OFF[i]
                follow(nd, pts, 8.0 + self.SLOT_LAY[i], ox_, oy_)
            if hero:
                tg = self._txt(str(replay['name'])[:12], 0, 0, 0.0085,
                               self.GOLD, 9.5, lst)
                follow(tg, pts, 9.5, 0.0, 0.2)
        bpts = {i: (fr[0][0], fr[0][1]) for i, fr in enumerate(frames)}
        for (sz, col, lay, op) in ((0.27, self.GOLD, 8.8, 0.35),
                                   (0.17, (0.02, 0.02, 0.06), 9.0, 1.0),
                                   (0.12, WHITE, 9.2, 1.0)):
            nd = self._box(0, 0, sz, sz, col, lay, op, lst)
            follow(nd, bpts, lay)
        for i, fr in enumerate(frames):
            q = tm(fr[0][0], fr[0][1], 8.6)
            tn = self._box(q[0] - self.cx, q[1] - self.cy, 0.07, 0.07,
                           self.GOLD, 8.6, 0.0, lst)
            ta = t0 + i * dt
            bs.animate(tn, 'opacity', _mon_keys(
                {0.0: 0.0, ta: 0.0, ta + 0.05: 0.75, ta + 0.9: 0.0}))
        for g in goals:
            bs.animate(g, 'opacity', _mon_keys({
                0.0: 0.8, total: 1.0, total + 0.2: 0.3, total + 0.4: 1.0,
                total + 0.6: 0.3, total + 0.8: 1.0}))
        gq = tm(side * (PITCH_L + 0.6), 0, 9.6)
        for k in range(14):
            a = k * 2 * math.pi / 14
            r = random.uniform(0.3, 0.6)
            sp = self._box(gq[0] - self.cx, gq[1] - self.cy, 0.05, 0.05,
                           self.GOLD if k % 2 else WHITE, 9.6, 0.0, lst)
            bs.animate_array(sp, 'position', 3, _mon_keys({
                0.0: gq, total: gq,
                total + 0.7: (gq[0] + r * math.cos(a), gq[1] + r * math.sin(a),
                              gq[2])}))
            bs.animate(sp, 'opacity', _mon_keys(
                {0.0: 0.0, total: 0.0, total + 0.05: 1.0, total + 0.7: 0.0}))
        bgb = self._box(0, -1.3, 3.3, 0.07, (0, 0, 0), 4.5, 0.6, lst)
        pbar = self._box(-1.65, -1.3, 0.001, 0.05, self.GOLD, 5, 1.0, lst)
        z = self.cz + 0.03 * 5
        bs.animate_array(pbar, 'size', 3, _mon_keys({
            0.0: (0.001, 0.05, 0.02), t0: (0.001, 0.05, 0.02),
            total: (3.3, 0.05, 0.02)}))
        bs.animate_array(pbar, 'position', 3, _mon_keys({
            0.0: (self.cx - 1.65, self.cy - 1.3, z),
            t0: (self.cx - 1.65, self.cy - 1.3, z),
            total: (self.cx, self.cy - 1.3, z)}))

    def _live_top(self, frame) -> None:
        if not self.slots or self.replaying or self.tmap is None:
            return
        ball, pl = frame
        tm = self.tmap
        for i, slot in enumerate(self.slots):
            if i < len(pl):
                tid, key, x, z = pl[i]
                self._put_slot(slot, tm(x, z, 8.0), tid)
                self._vis(slot, True)
            else:
                self._vis(slot, False)
        bsl = self.ball_slot
        if bsl is None:
            return
        if ball is None:
            if self.ball_on:
                self.ball_on = False
                for nd in bsl + self.trail:
                    nd.opacity = 0.0
            return
        self.ball_on = True
        lay = (8.8, 9.0, 9.2)
        ops = (0.35, 1.0, 1.0)
        for i, nd in enumerate(bsl):
            nd.position = tm(ball[0], ball[1], lay[i])
            nd.opacity = ops[i]
        self.thist.append((ball[0], ball[1]))
        if len(self.thist) > 14:
            del self.thist[0]
        for i, nd in enumerate(self.trail):
            k = len(self.thist) - 1 - 2 * (i + 1)
            if k >= 0:
                nd.position = tm(self.thist[k][0], self.thist[k][1], 8.6)
                nd.opacity = 0.55 - 0.08 * i
            else:
                nd.opacity = 0.0

    def _side_pos(self, x, z):
        return (x * 0.22, -0.70 - z * 0.07)

    def _b_side(self, lst) -> None:
        W, H = self.W, self.H
        self._bgfill(lst, (0.02, 0.04, 0.16), (0.10, 0.12, 0.34))
        self._cam_header(lst, 'LIVE CAM  ·  TOUCHLINE', mini=True)
        for k in range(4):
            x = -2.0 + 1.33 * k
            self._box(x, 1.0, 0.3, 0.1, (1.0, 0.98, 0.85), 4.6, 1.0, lst)
            g = self._box(x, 1.0, 0.5, 0.2, (1.0, 0.95, 0.7), 4.5, 0.3, lst)
            bs.animate(g, 'opacity', _mon_keys(
                {0.0: 0.2, 1.2: 0.4, 2.4: 0.2}), loop=True)
        pal = ((0.85, 0.2, 0.25), (0.2, 0.4, 0.9), (0.95, 0.8, 0.25),
               (0.9, 0.9, 0.95), (0.3, 0.7, 0.4), (0.7, 0.3, 0.8))
        for row, y in enumerate((0.38, 0.17)):
            for i in range(27):
                x = -2.6 + 0.2 * i + (0.1 if row else 0.0)
                self._box(x, y, 0.17, 0.15, _mix(pal[(i * 3 + row * 5) % 6],
                                                (0, 0, 0), 0.35), 5, 1.0, lst)
        for i in range(9):
            x = -2.2 + 0.55 * i + (i * 37 % 5) * 0.03
            y = 0.1 + ((i * 53) % 4) * 0.1
            f = self._box(x, y, 0.045, 0.045, WHITE, 5.5, 1.0, lst)
            ph = 0.3 + (i * 0.43) % 2.4
            bs.animate(f, 'opacity', _mon_keys(
                {0.0: 0.0, ph: 0.0, ph + 0.05: 1.0, ph + 0.2: 0.0,
                 3.0: 0.0}), loop=True)
        ads = ((0.85, 0.1, 0.15), (0.1, 0.4, 0.9), (1.0, 0.8, 0.2))
        for i in range(10):
            x = -2.43 + 0.54 * i
            self._box(x, -0.06, 0.52, 0.17, ads[i % 3], 5.5, 1.0, lst)
            self._txt('BSLIFE' if i % 2 == 0 else 'STUDIOBON', x, -0.06,
                      0.0062, WHITE, 7, lst)
        self._box(0, -0.72, W - 0.3, 0.95, (0.05, 0.28, 0.08), 5.6, 1.0, lst)
        for i in range(11):
            if i % 2:
                self._box(-2.5 + (W - 0.3) * (i + 0.5) / 11, -0.72,
                          (W - 0.3) / 11, 0.95, (0.09, 0.40, 0.12), 5.8, 1.0,
                          lst)
        for yy in (-0.245, -1.195):
            self._box(0, yy, W - 0.3, 0.02, (0.96, 1.0, 0.96), 6, 1.0, lst)
        self._box(0, -0.72, 0.02, 0.95, (0.96, 1.0, 0.96), 6, 0.9, lst)
        for sg in (-1, 1):
            gx = sg * PITCH_L * 0.22
            self._box(gx, -0.51, 0.035, 0.38, WHITE, 6.4, 1.0, lst)
            self._box(gx + sg * 0.13, -0.51, 0.24, 0.38, WHITE, 6.2, 0.16,
                      lst)
            self._box(gx + sg * 0.13, -0.32, 0.24, 0.02, WHITE, 6.4, 0.9,
                      lst)
        self.slots = []
        for i in range(12):
            parts = [
                self._box(0, 0, 0.2, 0.04, (0, 0, 0), 7.0, 0.0, lst),
                self._box(0, 0, 0.05, 0.1, (1.0, 0.8, 0.62), 7.1, 0.0, lst),
                self._box(0, 0, 0.05, 0.1, (1.0, 0.8, 0.62), 7.1, 0.0, lst),
                self._box(0, 0, 0.13, 0.07, (0.05, 0.06, 0.15), 7.2, 0.0,
                          lst),
                self._box(0, 0, 0.13, 0.17, WHITE, 7.3, 0.0, lst),
                self._box(0, 0, 0.1, 0.1, (1.0, 0.8, 0.62), 7.4, 0.0, lst)]
            self.slots.append({'p': parts, 'on': False, 'team': None,
                               'last': None})
        self.ball_slot = [
            self._box(0, 0, 0.1, 0.03, (0, 0, 0), 9.0, 0.0, lst),
            self._box(0, 0, 0.09, 0.09, (0.02, 0.02, 0.06), 9.4, 0.0, lst),
            self._box(0, 0, 0.065, 0.065, WHITE, 9.6, 0.0, lst)]
        self.ball_on = False

    def _live_side(self, frame) -> None:
        if not self.slots or 'p' not in self.slots[0]:
            return
        ball, pl = frame
        now = bs.time()
        for i, slot in enumerate(self.slots):
            parts = slot['p']
            if i >= len(pl):
                if slot['on']:
                    slot['on'] = False
                    for k, nd in enumerate(parts):
                        nd.opacity = 0.0
                continue
            tid, key, x, z = pl[i]
            sx, gy = self._side_pos(x, z)
            s = 0.8 + (z + 5.0) / 10.0 * 0.5
            moving = (slot['last'] is not None and
                      abs(slot['last'][0] - x) + abs(slot['last'][1] - z)
                      > 0.04)
            slot['last'] = (x, z)
            sw = 0.035 * s * math.sin(now * 14.0 + i * 1.7) if moving else 0.0
            lay = 7.0 + max(0.0, min(1.5, (z + 6.0) / 12.0 * 1.5))
            zz = self.cz + 0.03 * lay
            cx, cy = self.cx + sx, self.cy + gy
            geo = (
                (0.0, -0.005, 0.2 * s, 0.04 * s, 0.0),
                (-0.03 * s + sw, 0.05 * s, 0.05 * s, 0.1 * s, 0.01),
                (0.03 * s - sw, 0.05 * s, 0.05 * s, 0.1 * s, 0.01),
                (0.0, 0.135 * s, 0.13 * s, 0.07 * s, 0.02),
                (0.0, 0.255 * s, 0.13 * s, 0.17 * s, 0.03),
                (0.0, 0.39 * s, 0.1 * s, 0.1 * s, 0.04))
            for k, nd in enumerate(parts):
                dx, dy, w, h, dz = geo[k]
                nd.position = (cx + dx, cy + dy, zz + dz)
                nd.size = (w, h, 0.02)
            if slot['team'] != tid:
                slot['team'] = tid
                parts[4].color = self.colors[tid] if tid < 2 else WHITE
            if not slot['on']:
                slot['on'] = True
                parts[0].opacity = 0.35
                for nd in parts[1:]:
                    nd.opacity = 1.0
        bsl = self.ball_slot
        if bsl is None:
            return
        if ball is None:
            if self.ball_on:
                self.ball_on = False
                for nd in bsl:
                    nd.opacity = 0.0
            return
        self.ball_on = True
        sx, gy = self._side_pos(ball[0], ball[1])
        by = ball[2] if len(ball) > 2 else 0.3
        lift = max(0.05, by) * 0.2
        zz = self.cz + 0.03 * 9.4
        bsl[0].position = (self.cx + sx, self.cy + gy, zz - 0.03)
        bsl[0].opacity = 0.4
        for k, nd in enumerate(bsl[1:]):
            nd.position = (self.cx + sx, self.cy + gy + lift, zz + 0.01 * k)
            nd.opacity = 1.0

    def live(self, frame) -> None:
        try:
            if self.mode == 'top':
                self._live_top(frame)
            elif self.mode == 'side':
                self._live_side(frame)
        except Exception:
            pass

    def _avatar(self, lst, x, y, px, body, hl, t_in, t_out) -> None:
        rows = MON_AVATAR
        cmap = {'B': body, 'D': _mix(body, (0, 0, 0), 0.45),
                'L': _mix(body, WHITE, 0.5), 'H': hl, 'W': WHITE,
                'K': (0.05, 0.05, 0.08)}
        nr, nc = len(rows), len(rows[0])
        fw, fh = nc * px + 0.14, nr * px + 0.14
        nodes = [self._box(x, y, fw + 0.07, fh + 0.07, self.GOLD, 12.6, 1.0,
                           lst),
                 self._box(x, y, fw, fh, (0.06, 0.08, 0.2), 12.7, 1.0, lst),
                 self._box(x, y + fh * 0.3, fw, fh * 0.35, WHITE, 12.75, 0.07,
                           lst)]
        for r, row in enumerate(rows):
            c = 0
            while c < nc:
                ch = row[c]
                if ch == '.':
                    c += 1
                    continue
                e = c
                while e + 1 < nc and row[e + 1] == ch:
                    e += 1
                nodes.append(self._box(
                    x - nc * px / 2 + (c + e + 1) / 2.0 * px,
                    y + (nr / 2.0 - r - 0.5) * px,
                    (e - c + 1) * px, px, cmap[ch], 12.8, 1.0, lst))
                c = e + 1
        self._fade_win(nodes, t_in, t_out)

    def _b_ft(self, lst, sa, sb) -> None:
        W, H = self.W, self.H
        self._box(0, 0, W, H, (0.02, 0.04, 0.15), 12, 1.0, lst)
        self._title3d(lst, 'FULL TIME', 0.85, (0.1, 0.35, 1.0), 0.0, None,
                      layer0=14)
        for i, sx in enumerate((-1, 1)):
            c = self.colors[i]
            self._panel(lst, sx * 1.7, -0.3, 1.7, 0.8, _mix(c, WHITE, 0.15),
                        _mix(c, (0, 0, 0), 0.5), 13, 5, True, WHITE, 0.025)
            self._txt(self.names[i], sx * 1.7, -0.3, 0.026, WHITE, 15, lst)
            self._panel(lst, sx * 0.62, -0.3, 0.85, 1.0, (0.12, 0.14, 0.34),
                        (0.0, 0.0, 0.06), 13, 5, True, c, 0.03)
            self._txt(str(self.score[i]), sx * 0.62, -0.3, 0.045, WHITE, 15,
                      lst)
        if sa == sb:
            msg = 'DRAW'
        else:
            msg = '%s WINS!' % self.names[0 if sa > sb else 1]
        self._txt(msg, 0, -1.1, 0.022, self.GOLD, 15, lst)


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

    def on_begin(self) -> None:
        super().on_begin()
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
                try:
                    self.monitor = StadiumMonitor(
                        TEAM_NAMES,
                        (self.teams[0].color, self.teams[1].color),
                        lambda: self.goal_stats)
                    self._rec = []
                    self._rec_timer = bs.Timer(
                        MON_DT, bs.WeakCall(self._rec_tick), repeat=True)
                    self._live_timer = bs.Timer(
                        0.05, bs.WeakCall(self._live_tick), repeat=True)
                    bs.timer(1.2, bs.WeakCall(self._monitor_intro))
                except Exception:
                    self.monitor = None
                    babase.print_exception()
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

    def _monitor_intro(self) -> None:
        mon = getattr(self, 'monitor', None)
        if mon is not None:
            mon.announce('KICK OFF', '%s   vs   %s' % TEAM_NAMES, None, 4.0)

    def _sample(self):
        ball = None
        if self.ball is not None and self.ball.node:
            p = self.ball.node.position
            ball = (p[0], p[2], p[1])
        pl = []
        for t in self.teams:
            for pp in t.players:
                a = pp.actor
                if a is not None and a.node and a.is_alive():
                    q = a.node.position
                    pl.append((t.id, pp, q[0], q[2]))
        return ball, pl

    def _rec_tick(self) -> None:
        try:
            self._rec.append(self._sample())
            if len(self._rec) > 30:
                del self._rec[0]
        except Exception:
            pass

    def _live_tick(self) -> None:
        try:
            mon = getattr(self, 'monitor', None)
            if mon is None or mon.replaying or mon.busy:
                return
            if mon.mode in ('top', 'side'):
                mon.live(self._sample())
        except Exception:
            pass

    def show_monitor_goal(self, team, scorer) -> None:
        mon = getattr(self, 'monitor', None)
        if mon is None:
            return
        try:
            self._rec_tick()
            if scorer is not None and scorer.exists():
                name = scorer.getname(full=True, icon=False)
            else:
                name = TEAM_NAMES[team.id] if team.id < 2 else 'GOAL'
            geo = self.goal_geo.get(team.id)
            side = geo[0] if geo else 1
            mon.goal(team.id, team.color, name, self.teams[0].score,
                     self.teams[1].score, side, list(self._rec), scorer)
        except Exception:
            babase.print_exception()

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
        self.show_monitor_goal(scoring_team, banner_scorer)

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
        mon = getattr(self, 'monitor', None)
        if mon is not None:
            try:
                mon.full_time(self.teams[0].score, self.teams[1].score)
            except Exception:
                babase.print_exception()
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
        secs = int(self._match_frac() * 5400.0)
        label = getattr(self, '_tv_label', '1ST HALF')
        board.set_time(secs, label)
        mon = getattr(self, 'monitor', None)
        if mon is not None:
            mon.set_time(secs, label)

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
                mon = getattr(self, 'monitor', None)
                if mon is not None:
                    mon.announce('2ND HALF', '%s   vs   %s' % TEAM_NAMES,
                                 None, 3.0)
        else:
            board.set_time(self._tv_elapsed, 'LIVE')
            mon = getattr(self, 'monitor', None)
            if mon is not None:
                mon.set_time(self._tv_elapsed, 'LIVE')
        mon = getattr(self, 'monitor', None)
        if mon is not None:
            mon.set_poss(self.poss[0], self.poss[1])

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
        mon = getattr(self, 'monitor', None)
        if mon is not None:
            mon.set_scores(self.teams[0].score, self.teams[1].score)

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
    hline(W, -L, L)
    hline(-W, -L, L)
    vline(L, -W, W)
    vline(-L, -W, W)
    vline(0, -W, W)
    for k in range(0, 360, 6):
        a = _m.radians(k)
        dot(CIRCLE_R * _m.cos(a), CIRCLE_R * _m.sin(a))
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
        edge = s * (L - PEN_D)
        for k in range(0, 360, 5):
            a = _m.radians(k)
            px = sx + CIRCLE_R * _m.cos(a)
            pz = CIRCLE_R * _m.sin(a)
            if s * (px - edge) < -0.05:
                dot(px, pz)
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
