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


class Card:

    def __init__(self, attach='center') -> None:
        self.attach = attach
        self.frames = []
        self.pills = []
        self.items = []
        self.fx = []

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

    def rect(self, cx, cy, w, h, color):
        r = _Rect(cx, cy, w, h, color, attach=self.attach)
        for n, p in r.items:
            self.items.append((n, p, 'r', None))
        return r

    def text(self, txt, pos, scale, color, h='center', maxw=0.0):
        ha, va = _ATTACH.get(self.attach, ('center', 'center'))
        n = _tvtext(txt, pos, scale, color, h=h, shadow=1.0,
                    hatt=ha, vatt=va, maxw=maxw)
        self.items.append((n, pos, 't', scale))
        return n

    def icon(self, icon, pos, size):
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
        self.items.append((img, pos, 'i', size))
        return img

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
            for i, (n, (x, y), kind, info) in enumerate(self.items):
                t0 = t_line + 0.10 + 0.03 * (i % 14)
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
        c = Card()
        c.frame(0, y0, 652, 104, _GOLD)
        c.frame(0, y0, 646, 98, _NAVY)
        c.rect(-317, y0, 10, 98, color)
        c.rect(240, y0, 150, 74, (0.0, 0.0, 0.0))
        c.icon(icon, (-262, y0), 78)
        c.text('GOAL!', (-215, y0 + 29), 0.85, _GOLD, h='left')
        c.text(name, (-215, y0 - 8), 1.7, (1, 1, 1), h='left', maxw=300)
        c.text('%s  %d - %d  %s' % (TEAM_NAMES[0], sa, sb, TEAM_NAMES[1]),
               (240, y0 + 8), 0.95, (1, 1, 1), maxw=140)
        if clock:
            c.text(clock, (240, y0 - 20), 0.5, _GOLD)
        c.flash(0, y0, 652, 104)
        c.shine(0, y0, 652, 104)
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

    def __init__(self, colors, scores, poss, tops, clock='') -> None:
        W, H = self.W, self.H
        c = Card()
        c.pill_frame(0, self.Y1, W + 6, H + 6, _GOLD)
        c.pill_frame(0, self.Y1, W, H, _NAVY)
        total = float(poss[0] + poss[1])
        p0 = int(round(100.0 * poss[0] / total)) if total > 0 else 50
        p1 = 100 - p0
        y = self.Y1
        c.text(TEAM_NAMES[0], (-282, y), 0.8, (1, 1, 1))
        c.text(str(scores[0]), (-244, y), 1.15, _GOLD)
        c.text('%d%%' % p0, (-206, y), 0.75, (1, 1, 1))
        bw = 340.0
        w0 = bw * p0 / 100.0
        c.rect(0, y, bw + 4, 14, (0.16, 0.18, 0.26))
        if w0 > 2:
            c.rect(-bw / 2 + w0 / 2, y, w0, 10, colors[0])
        if bw - w0 > 2:
            c.rect(bw / 2 - (bw - w0) / 2, y, bw - w0, 10, colors[1])
        c.text('%d%%' % p1, (206, y), 0.75, (1, 1, 1))
        c.text(str(scores[1]), (244, y), 1.15, _GOLD)
        c.text(TEAM_NAMES[1], (282, y), 0.8, (1, 1, 1))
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
        c.text('TOP SCORER', (0, y), 0.5, _GOLD)
        for side, top in ((-1, tops[0]), (1, tops[1])):
            if top is None:
                continue
            name, info = top
            c.rect(side * 312, y, 5, 22, colors[0 if side < 0 else 1])
            c.icon(info.get('icon'), (side * 286, y), 26)
            c.text(name, (side * 266, y), 0.85, (1, 1, 1),
                   h='left' if side < 0 else 'right', maxw=150)
            c.text('x%d' % info['n'], (side * 92, y), 0.9, _GOLD)
        c.shine_in(0, y, W, H)
        c.play(hold=4.3)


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


MON_POS = (0.0, 2.7, -5.6)
MON_W, MON_H = 5.0, 2.5
MON_GOAL_SCALE = 0.03
MON_REPLAY_DT = 0.1


class StadiumMonitor:
    GOLD = (1.0, 0.82, 0.2)
    INK = (0.04, 0.06, 0.18)
    BOX = (0.95, 0.95, 0.98)

    def __init__(self, names, colors) -> None:
        self.names = names
        self.colors = colors
        self.cx, self.cy, self.cz = MON_POS
        self.tok = 0
        self.normal = []
        self.temp = []
        self._a = self._b = 0
        self._clock = ''
        self._ppct = -1
        self._build()

    def _box(self, x, y, w, h, col, layer, op=1.0, store=None):
        n = _loc(shape='box',
                 position=(self.cx + x, self.cy + y, self.cz + 0.03 * layer),
                 size=(w, h, 0.02), color=col, opacity=op, drawShadow=False)
        if store is not None:
            store.append((n, op))
        return n

    def _txt(self, s, x, y, scale, col, layer, store=None, op=1.0):
        attrs = {'text': s, 'in_world': True,
                 'position': (self.cx + x, self.cy + y,
                              self.cz + 0.03 * layer),
                 'scale': scale, 'color': col, 'h_align': 'center',
                 'v_align': 'center', 'shadow': 0.0, 'flatness': 1.0}
        try:
            a2 = dict(attrs)
            a2['opacity'] = op
            n = bs.newnode('text', attrs=a2)
        except Exception:
            n = bs.newnode('text', attrs=attrs)
        if store is not None:
            store.append((n, op))
        return n

    def _t(self, n):
        self.temp.append(n)
        return n

    def _build(self) -> None:
        W, H = MON_W, MON_H
        N = self.normal
        self._box(0, 0, W + 0.24, H + 0.24, (0.02, 0.02, 0.04), 0)
        glow = (0.1, 0.55, 1.0)
        for (x, y, w, h) in ((0, H / 2 + 0.1, W + 0.24, 0.05),
                             (0, -H / 2 - 0.1, W + 0.24, 0.05),
                             (-W / 2 - 0.1, 0, 0.05, H + 0.24),
                             (W / 2 + 0.1, 0, 0.05, H + 0.24)):
            self._box(x, y, w, h, glow, 1)
        top, bot, n = (0.16, 0.05, 0.38), (0.02, 0.12, 0.40), 8
        for i in range(n):
            self._box(0, H / 2 - (i + 0.5) * H / n, W, H / n + 0.005,
                      _mix(top, bot, i / float(n - 1)), 2)
        self._box(0, 0.98, W, 0.3, (0, 0, 0), 3, 0.4, N)
        self._txt('BSLIFE STADIUM', 0, 0.98, 0.0085, self.GOLD, 5, N)
        self._txt('LIVE', 2.1, 0.98, 0.0075, (1.0, 0.25, 0.25), 5, N)
        self.boxes = []
        self.sc = []
        for i, sx in enumerate((-1, 1)):
            c = self.colors[i]
            self._box(sx * 1.65, 0.2, 1.4, 0.8, c, 3, 1.0, N)
            self._box(sx * 1.65, -0.05, 1.4, 0.3, _mix(c, (0, 0, 0), 0.35),
                      3.4, 1.0, N)
            self._txt(self.names[i], sx * 1.65, 0.2, 0.016, WHITE, 6, N)
            self.boxes.append(
                self._box(sx * 0.5, 0.2, 0.7, 0.95, self.BOX, 3, 1.0, N))
            self.sc.append(
                self._txt('0', sx * 0.5, 0.2, 0.032, self.INK, 6, N))
        self._txt(':', 0, 0.2, 0.03, WHITE, 6, N)
        self._box(0, -0.62, 2.0, 0.38, (0, 0, 0), 3, 0.85, N)
        self.clk = self._txt('00:00', -0.35, -0.62, 0.013, WHITE, 6, N)
        self.half = self._txt('1ST HALF', 0.5, -0.62, 0.0075, self.GOLD, 6, N)
        self._box(0, -1.0, 3.2, 0.14, (0, 0, 0), 3, 0.6, N)
        self.pa = self._box(-0.8, -1.0, 1.6, 0.1, self.colors[0], 4, 1.0, N)
        self.pb = self._box(0.8, -1.0, 1.6, 0.1, self.colors[1], 4, 1.0, N)
        self.pta = self._txt('50%', -1.95, -1.0, 0.0075, WHITE, 6, N)
        self.ptb = self._txt('50%', 1.95, -1.0, 0.0075, WHITE, 6, N)

    def _set_normal(self, v: float) -> None:
        for n, op in self.normal:
            try:
                n.opacity = op * v
            except Exception:
                pass

    def _clear_temp(self) -> None:
        for n in self.temp:
            _kill_node(n)
        self.temp = []

    def set_scores(self, a: int, b: int) -> None:
        for i, (new, old) in enumerate(((a, self._a), (b, self._b))):
            try:
                self.sc[i].text = str(new)
                if new != old:
                    bs.animate(self.sc[i], 'scale', {0: 0.07, 0.45: 0.032})
                    self.boxes[i].color = self.GOLD
                    bs.timer(3.0, bs.Call(self._reset_box, i))
            except Exception:
                pass
        self._a, self._b = a, b

    def _reset_box(self, i: int) -> None:
        try:
            self.boxes[i].color = self.BOX
        except Exception:
            pass

    def set_time(self, seconds, label: str) -> None:
        try:
            seconds = max(0, int(seconds))
            t = '%02d:%02d' % (seconds // 60, seconds % 60)
            if t != self._clock:
                self._clock = t
                self.clk.text = t
            if self.half.text != label:
                self.half.text = label
        except Exception:
            pass

    def set_poss(self, pa: float, pb: float) -> None:
        try:
            tot = pa + pb
            p = 0.5 if tot <= 0 else pa / tot
            p = min(0.97, max(0.03, p))
            pct = int(round(p * 100))
            if pct == self._ppct:
                return
            self._ppct = pct
            full = 3.2
            wa = full * p
            wb = full - wa
            z = self.cz + 0.03 * 4
            self.pa.size = (wa, 0.1, 0.02)
            self.pa.position = (self.cx - full / 2 + wa / 2, self.cy - 1.0, z)
            self.pb.size = (wb, 0.1, 0.02)
            self.pb.position = (self.cx + full / 2 - wb / 2, self.cy - 1.0, z)
            self.pta.text = '%d%%' % pct
            self.ptb.text = '%d%%' % (100 - pct)
        except Exception:
            pass

    def goal(self, team_idx, color, name, sa, sb, side, frames, scorer):
        self.tok += 1
        tok = self.tok
        self._clear_temp()
        self._set_normal(0.0)
        W, H = MON_W, MON_H
        T = self._t
        bg = T(self._box(0, 0, W, H, _mix(color, (0, 0, 0), 0.55), 8, 0.0))
        bs.animate(bg, 'opacity', {0: 0, 0.12: 1, 1.9: 1, 2.25: 0})
        for k, (w, op) in enumerate(((0.45, 0.30), (0.14, 0.55))):
            t0 = 0.25 + 0.3 * k
            x0, x1 = -W / 2 + w / 2, W / 2 - w / 2
            sh = T(self._box(x0, 0, w, H, WHITE, 9, 0.0))
            z = self.cz + 0.03 * 9
            bs.animate_array(sh, 'position', 3, {
                t0: (self.cx + x0, self.cy, z),
                t0 + 0.9: (self.cx + x1, self.cy, z)})
            bs.animate(sh, 'opacity', {t0: 0, t0 + 0.1: op,
                                       t0 + 0.8: op, t0 + 0.9: 0})
        s = MON_GOAL_SCALE
        deep, step = 8, 0.011
        c0 = _mix(color, (0, 0, 0), 0.35)
        c1 = (0.02, 0.02, 0.05)
        ts = (0.0, 0.25, 0.5, 0.9, 1.3, 1.7, 2.1)
        dv = (0.0, 1.6, 1.0, 1.0, 1.0, 1.0, 1.0)
        for k in range(deep, -1, -1):
            col = (1.0, 1.0, 1.0) if k == 0 else _mix(c0, c1, k / float(deep))
            node = T(self._txt('GOAL!', 0, 0.12, 0.0001, col,
                               10 + (deep - k) * 0.13, None, 0.0))
            z = node.position[2]
            keys = {}
            for t, d in zip(ts, dv):
                bob = 0.04 * math.sin(t * 2.6) if t > 0.4 else 0.0
                keys[t] = (self.cx + k * step * d * 0.8,
                           self.cy + 0.12 - k * step * d * 0.8 + bob, z)
            bs.animate_array(node, 'position', 3, keys)
            bs.animate(node, 'scale', {0: 0.0001, 0.2: s * 1.35,
                                       0.38: s * 0.92, 0.5: s, 2.0: s,
                                       2.3: s * 1.1})
            bs.animate(node, 'opacity', {0: 0, 0.08: 1, 1.95: 1, 2.3: 0})
        n1 = T(self._txt(name, 0, -0.74, 0.0125, WHITE, 12, None, 0.0))
        bs.animate(n1, 'opacity', {0: 0, 0.35: 0, 0.6: 1, 1.95: 1, 2.3: 0})
        line = '%s  %d - %d  %s' % (self.names[0], sa, sb, self.names[1])
        n2 = T(self._txt(line, 0, -1.0, 0.011, self.GOLD, 12, None, 0.0))
        bs.animate(n2, 'opacity', {0: 0, 0.45: 0, 0.7: 1, 1.95: 1, 2.3: 0})
        bs.timer(2.35, bs.Call(self._replay, tok, color, name, side,
                               frames, scorer))

    def _end(self, tok) -> None:
        if tok != self.tok:
            return
        self._clear_temp()
        self._set_normal(1.0)

    def _replay(self, tok, color, name, side, frames, scorer) -> None:
        if tok != self.tok:
            return
        self._clear_temp()
        n = 0
        for i in range(len(frames) - 1, -1, -1):
            if frames[i][0] is None:
                break
            n += 1
        frames = frames[len(frames) - n:]
        if len(frames) < 5:
            self._end(tok)
            return
        W, H = MON_W, MON_H
        T = self._t
        dt = MON_REPLAY_DT
        MAPW, MAPH = 3.9, 1.95
        ox, oy = 0.0, -0.1
        kx, kz = MAPW / 20.8, MAPH / 10.4

        def mp(x, z, layer):
            return (self.cx + ox + x * kx, self.cy + oy - z * kz,
                    self.cz + 0.03 * layer)

        def box(x, z, w, h, col, layer, op=1.0):
            return T(self._box(ox + x * kx, oy - z * kz, w, h, col, layer, op))

        T(self._box(0, 0, W, H, (0.02, 0.06, 0.12), 8))
        T(self._box(ox, oy, MAPW, MAPH, (0.10, 0.40, 0.14), 9))
        for i in range(9):
            if i % 2:
                T(self._box(ox - MAPW / 2 + MAPW * (i + 0.5) / 9, oy,
                            MAPW / 9, MAPH, (0.12, 0.46, 0.16), 9.3))
        lt, L, PW = 0.014, PITCH_L, PITCH_W
        lc = (0.9, 0.95, 0.9)
        box(0, PW, 2 * L * kx, lt, lc, 10)
        box(0, -PW, 2 * L * kx, lt, lc, 10)
        box(L, 0, lt, 2 * PW * kz, lc, 10)
        box(-L, 0, lt, 2 * PW * kz, lc, 10)
        box(0, 0, lt, 2 * PW * kz, lc, 10)
        for sg in (-1, 1):
            for depth, hw in ((PEN_D, PEN_HW), (GA_D, GA_HW)):
                box(sg * (L - depth), 0, lt, 2 * hw * kz, lc, 10)
                for zz in (-hw, hw):
                    box(sg * (L - depth / 2), zz, depth * kx, lt, lc, 10)
        for k in range(20):
            a = k * math.pi / 10
            box(CIRCLE_R * math.cos(a), CIRCLE_R * math.sin(a),
                0.022, 0.022, lc, 10)
        glow = []
        for sg in (-1, 1):
            hit = (sg == side)
            g = box(sg * (L + 0.6), 0, 1.2 * kx, GOAL_W * kz,
                    self.GOLD if hit else (0.55, 0.58, 0.65), 10.5,
                    0.95 if hit else 0.7)
            if hit:
                glow.append(g)
        T(self._box(-1.95, 1.05, 0.95, 0.28, (0.85, 0.1, 0.1), 11))
        T(self._txt('REPLAY', -1.95, 1.05, 0.0095, WHITE, 13))
        T(self._txt(name, 0.35, 1.05, 0.0105, self.GOLD, 13))
        keys_b = {}
        trail = []
        for i, fr in enumerate(frames):
            keys_b[i * dt] = fr[0]
        for i, fr in enumerate(frames):
            nd = T(self._box(ox + fr[0][0] * kx, oy - fr[0][1] * kz,
                             0.04, 0.04, (1, 1, 1), 11, 0.0))
            bs.animate(nd, 'opacity', {i * dt: 0, i * dt + 0.05: 0.65})
        players = {}
        for i, fr in enumerate(frames):
            for (tid, key, x, z) in fr[1]:
                players.setdefault(id(key), (tid, key, {}))[2][i * dt] = (x, z)
        for tid, key, pts in players.values():
            c = self.colors[tid] if tid < 2 else (1, 1, 1)
            hero = key is scorer
            d = 0.12 if hero else 0.1
            parts = [(0.17 if hero else 0.13, (0, 0, 0) if not hero
                      else self.GOLD, 11.2), (d, c, 11.5)]
            for size, col, layer in parts:
                nd = T(self._box(0, 0, size, size, col, layer))
                self._follow(nd, pts, mp, layer)
        for size, col, layer in ((0.125, (0, 0, 0), 12), (0.09, WHITE, 12.3)):
            nd = T(self._box(0, 0, size, size, col, layer))
            self._follow(nd, {t: (p[0], p[1]) for t, p in keys_b.items()},
                         mp, layer)
        total = (len(frames) - 1) * dt
        for g in glow:
            bs.animate(g, 'opacity', {total: 0.95, total + 0.2: 0.3,
                                      total + 0.4: 0.95, total + 0.6: 0.3,
                                      total + 0.8: 0.95})
        bs.timer(total + 1.0, bs.Call(self._end, tok))

    def _follow(self, node, pts, mp, layer) -> None:
        try:
            keys = {t: mp(p[0], p[1], layer) for t, p in pts.items()}
            if len(keys) == 1:
                node.position = list(keys.values())[0]
            else:
                bs.animate_array(node, 'position', 3, keys)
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
                        (self.teams[0].color, self.teams[1].color))
                    self._rec = []
                    self._rec_timer = bs.Timer(
                        MON_REPLAY_DT, bs.WeakCall(self._rec_tick),
                        repeat=True)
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

    def _rec_tick(self) -> None:
        try:
            ball = None
            if self.ball is not None and self.ball.node:
                p = self.ball.node.position
                ball = (p[0], p[2])
            pl = []
            for t in self.teams:
                for pp in t.players:
                    a = pp.actor
                    if a is not None and a.node and a.is_alive():
                        q = a.node.position
                        pl.append((t.id, pp, q[0], q[2]))
            self._rec.append((ball, pl))
            if len(self._rec) > 30:
                del self._rec[0]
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
        return W, H, D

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
        if self.ball is None:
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
        results = bs.GameResults()
        for team in self.teams:
            results.set_team_score(team, team.score)
        self.end(results=results)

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
