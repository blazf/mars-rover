"""Tiny blueprint-style drawing kit: an A3 sheet in mm, dimension lines,
leaders, centre marks, break lines, a zoned border and a title block.
Writes plain SVG, no dependencies.

Used by deck.py (and later the electronics box) to make dimensioned drawings.
"""

import math
from html import escape

PAPER = "#123f73"   # blueprint blue
GRID = "#1d4f8a"
INK = "#eef5ff"
FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"

THIN = 0.18     # dimension, extension, centre lines
MEDIUM = 0.35   # visible outlines
THICK = 0.6     # border


class Sheet:
    def __init__(self, w=420, h=297):
        self.w, self.h = w, h
        self.el = []

    # --- primitives -------------------------------------------------------
    def line(self, x1, y1, x2, y2, w=MEDIUM, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.el.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                       f'stroke-width="{w}"{d}/>')

    def poly(self, pts, w=MEDIUM, close=True, fill="none"):
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        self.el.append(f'<{tag} points="{p}" stroke-width="{w}" fill="{fill}"/>')

    def polylines(self, lines, w=MEDIUM):
        """Many open polylines in one SVG path (projected model edges)."""
        d = " ".join("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) for pts in lines if len(pts) > 1)
        self.el.append(f'<path d="{d}" stroke-width="{w}"/>')

    def rect(self, x, y, w, h, sw=MEDIUM):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], sw)

    def circle(self, cx, cy, r, w=MEDIUM, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.el.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" stroke-width="{w}"{d}/>')

    def text(self, x, y, s, size=3.2, anchor="middle", rot=0, bold=False):
        t = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        b = ' font-weight="bold"' if bold else ""
        self.el.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" '
                       f'text-anchor="{anchor}"{b}{t}>{escape(s)}</text>')

    def arrow(self, x, y, dx, dy, length=2.5, width=0.9):
        """Filled arrowhead with its tip at (x, y), pointing along (dx, dy)."""
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        bx, by = x - ux * length, y - uy * length
        px, py = -uy * width / 2, ux * width / 2
        self.poly([(x, y), (bx + px, by + py), (bx - px, by - py)], w=0, fill=INK)

    # --- drafting ---------------------------------------------------------
    def centermark(self, cx, cy, size=1.2):
        self.line(cx - size, cy, cx + size, cy, THIN)
        self.line(cx, cy - size, cx, cy + size, THIN)

    def dim_h(self, x1, x2, y, label, from_y=None, text_x=None):
        """Horizontal dimension at height y between x1 and x2. from_y: the
        feature's y (one value, or a pair), extension lines run from there."""
        if from_y is not None:
            ys = from_y if isinstance(from_y, tuple) else (from_y, from_y)
            for x, yo in ((x1, ys[0]), (x2, ys[1])):
                s = 1 if y > yo else -1
                self.line(x, yo + s * 0.8, x, y + s * 1.5, THIN)
        self.line(x1, y, x2, y, THIN)
        if abs(x2 - x1) >= 8:
            self.arrow(x1, y, -1, 0)
            self.arrow(x2, y, 1, 0)
        else:  # too narrow: arrows outside
            self.arrow(x1, y, 1, 0)
            self.arrow(x2, y, -1, 0)
            self.line(x1 - 4, y, x1, y, THIN)
            self.line(x2, y, x2 + 4, y, THIN)
        if text_x is None and abs(x2 - x1) < 8:  # narrow: label beside, outside
            if x1 < self.w / 2:   # left end: label just past the far arrow
                self.text(x2 + 2, y - 1.0, label, anchor="start")
            else:
                self.text(x1 - 2, y - 1.0, label, anchor="end")
        else:
            self.text(text_x if text_x is not None else (x1 + x2) / 2, y - 1.0, label)

    def dim_v(self, y1, y2, x, label, from_x=None, text_y=None):
        """Vertical dimension at x between y1 and y2 (text reads from the right)."""
        if from_x is not None:
            xs = from_x if isinstance(from_x, tuple) else (from_x, from_x)
            for y, xo in ((y1, xs[0]), (y2, xs[1])):
                s = 1 if x > xo else -1
                self.line(xo + s * 0.8, y, x + s * 1.5, y, THIN)
        self.line(x, y1, x, y2, THIN)
        if abs(y2 - y1) >= 8:
            self.arrow(x, y1, 0, -1)
            self.arrow(x, y2, 0, 1)
        else:
            self.arrow(x, y1, 0, 1)
            self.arrow(x, y2, 0, -1)
            self.line(x, y1 - 4, x, y1, THIN)
            self.line(x, y2, x, y2 + 4, THIN)
        if text_y is None and abs(y2 - y1) < 8:  # narrow: label beyond the arrows
            if y1 < self.h / 2:   # top end: label just past the lower arrow
                self.text(x - 1.0, y2 + 2, label, rot=-90, anchor="end")
            else:
                self.text(x - 1.0, y1 - 2, label, rot=-90, anchor="start")
        else:
            ty = text_y if text_y is not None else (y1 + y2) / 2
            self.text(x - 1.0, ty, label, rot=-90)

    def leader(self, x, y, tx, ty, lines, shelf=1):
        """Arrow at (x, y), line to (tx, ty), a short shelf, then text."""
        self.line(tx, ty, x, y, THIN)
        self.arrow(x, y, x - tx, y - ty)
        end = tx + 6 * shelf
        self.line(tx, ty, end, ty, THIN)
        anchor = "start" if shelf > 0 else "end"
        for i, s in enumerate(lines):
            self.text(end + 1 * shelf, ty + 1.1 + i * 4.2 - (len(lines) - 1) * 4.2, s, anchor=anchor)

    def break_v(self, x, y1, y2, amp=2.0, waves=4):
        """Vertical zig-zag break line (the part goes on, not drawn)."""
        pts, n = [(x, y1 - 2)], waves * 2
        for i in range(n + 1):
            pts.append((x + (amp if i % 2 else -amp) * (0 < i < n), y1 + (y2 - y1) * i / n))
        pts.append((x, y2 + 2))
        self.poly(pts, THIN, close=False)

    def break_h(self, y, x1, x2, amp=2.0, waves=4):
        """Horizontal zig-zag break line."""
        pts, n = [(x1 - 2, y)], waves * 2
        for i in range(n + 1):
            pts.append((x1 + (x2 - x1) * i / n, y + (amp if i % 2 else -amp) * (0 < i < n)))
        pts.append((x2 + 2, y))
        self.poly(pts, THIN, close=False)

    def view_label(self, x, y, name, scale):
        self.text(x, y, name, size=4.5, bold=True)
        self.line(x - len(name) * 1.4, y + 1.2, x + len(name) * 1.4, y + 1.2, THIN)
        self.text(x, y + 5.5, f"SCALE {scale}", size=3)

    # --- sheet furniture --------------------------------------------------
    def border(self, margin=10, zones=(8, 6)):
        m, w, h = margin, self.w, self.h
        self.rect(m / 2, m / 2, w - m, h - m, THIN)
        self.rect(m, m, w - 2 * m, h - 2 * m, THICK)
        cols, rows = zones
        for i in range(cols):
            x0 = m + (w - 2 * m) * i / cols
            if i:
                for y in (m / 2, h - m):
                    self.line(x0, y, x0, y + m / 2, THIN)
            xc = x0 + (w - 2 * m) / cols / 2
            self.text(xc, m / 2 + 3.6, str(i + 1), size=3)
            self.text(xc, h - m / 2 - 1.2, str(i + 1), size=3)
        for j in range(rows):
            y0 = m + (h - 2 * m) * j / rows
            if j:
                for x in (m / 2, w - m):
                    self.line(x, y0, x + m / 2, y0, THIN)
            yc = y0 + (h - 2 * m) / rows / 2 + 1.2
            letter = "ABCDEFGH"[j]
            self.text(m * 0.75, yc, letter, size=3)
            self.text(w - m * 0.75, yc, letter, size=3)

    def title_block(self, rows, title, width=170, margin=10):
        """rows: list of (label, value) pairs, shown two per line."""
        row_h = 8
        lines = (len(rows) + 1) // 2
        h = row_h * (lines + 2)
        x, y = self.w - margin - width, self.h - margin - h
        self.rect(x, y, width, h, MEDIUM)
        # big title band
        self.line(x, y + row_h * 2, x + width, y + row_h * 2, MEDIUM)
        self.text(x + width / 2, y + 7, title[0], size=5.5, bold=True)
        self.text(x + width / 2, y + 13.5, title[1], size=3.6)
        for i, (label, value) in enumerate(rows):
            col, line = i % 2, i // 2
            cx = x + col * width / 2
            cy = y + row_h * (2 + line)
            if col:
                self.line(cx, cy, cx, cy + row_h, THIN)
            if line:
                self.line(x, cy, x + width, cy, THIN)
            self.text(cx + 1.5, cy + 2.8, label, size=2, anchor="start")
            self.text(cx + 1.5, cy + 6.8, value, size=3.4, anchor="start", bold=True)
        return x, y

    def notes(self, x, y, lines, heading="NOTES"):
        self.text(x, y, heading, size=3.8, anchor="start", bold=True)
        for i, s in enumerate(lines):
            self.text(x, y + 6 + i * 5, s, size=3.1, anchor="start")

    # --- output -----------------------------------------------------------
    def svg(self, px_per_mm=4):
        grid = "".join(
            f'<line x1="{gx}" y1="0" x2="{gx}" y2="{self.h}"/>' for gx in range(0, self.w + 1, 10)
        ) + "".join(
            f'<line x1="0" y1="{gy}" x2="{self.w}" y2="{gy}"/>' for gy in range(0, self.h + 1, 10)
        )
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w * px_per_mm}" height="{self.h * px_per_mm}">',
            f'<style>text{{fill:{INK};stroke:none;font-family:{FONT};letter-spacing:0.15px}}</style>',
            f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}"/>',
            f'<g stroke="{GRID}" stroke-width="0.15">{grid}</g>',
            f'<g stroke="{INK}" fill="none" stroke-linecap="round" stroke-linejoin="round">',
            *self.el,
            "</g>",
            "</svg>",
        ])
