#!/usr/bin/env python3
"""Rebuild the two paired floor plans with Python, librsvg and macOS sips."""

from html import escape
import os
from pathlib import Path
from subprocess import DEVNULL, run
from tempfile import TemporaryDirectory

# Drawing units are feet, with the street at y=0 and north toward the rear.
# Each panel maps this grid into the same position on the printed page.
PANEL_WIDTH = 232
PAGE_WIDTH = 468
PAGE_HEIGHT = 390
SCALE = 6.35
PLAN_LEFT = 46
STREET_Y = 334
SHELL_WIDTH = 22
SHELL_DEPTH = 38
STAIR_WIDTH = 4
STAIR_FOOT = 4
STAIR_HEAD = 16
WET_WALL = 30
AFTER_PAPER = "#d9d9d5"
EXISTING_WALL = "#3f3f3f"
NEW_WALL = "#8a8a85"
WINDOWS = {
    "front": ((7, 10.5), (14, 17.5)),
    "west": ((9, 12), (24, 27)),
    "east": ((6, 9.5), (22, 25.5), (32, 35.5)),
    "rear": ((6, 9.5),),
}


class Panel:
    def __init__(self, after):
        self.after = after
        self.geometry = []
        self.annotations = []

    def line(self, points, *, width=0.118, color="#333", dash=None):
        coords = " ".join(f"{x},{y}" for x, y in points)
        dashed = f' stroke-dasharray="{dash}"' if dash else ""
        self.geometry.append(
            f'<polyline points="{coords}" fill="none" stroke="{color}" '
            f'stroke-width="{width}"{dashed}/>'
        )

    def box(self, x, y, w, h, *, fill="none", edge="#333", width=0.118, radius=0):
        self.geometry.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'rx="{radius:g}" fill="{fill}" stroke="{edge}" stroke-width="{width:g}"/>'
        )

    def wall(self, axis, fixed, start, end, *, openings=(), windows=(),
             thickness=0.48, new=False):
        """Draw solid wall segments and interrupt the poché at real openings."""
        def segment(low, high, fill, edge):
            if high <= low:
                return
            if axis == "h":
                self.box(low, fixed - thickness / 2, high - low, thickness,
                         fill=fill, edge=edge, width=0.072)
            else:
                self.box(fixed - thickness / 2, low, thickness, high - low,
                         fill=fill, edge=edge, width=0.072)

        fill = NEW_WALL if new else EXISTING_WALL if self.after else "#000"
        cursor = start
        for low, high in sorted((*openings, *windows)):
            if not cursor <= low < high <= end:
                raise ValueError(f"Invalid wall opening at {axis}={fixed}: {low}, {high}")
            segment(cursor, low, fill, "#000")
            if (low, high) in windows:
                segment(low, high, "#fff", "#000")
            cursor = high
        segment(cursor, end, fill, "#000")

    def door(self, hinge, closed, swing):
        """Draw a leaf and the quarter circle between its closed and open ends."""
        x, y = hinge
        dx, dy = closed
        sx, sy = swing
        radius = abs(dx or dy)
        arc = int(dx * sy - dy * sx > 0)
        self.geometry.append(
            f'<path d="M {x + dx:g} {y + dy:g} '
            f'A {radius:g} {radius:g} 0 0 {arc} {x + sx:g} {y + sy:g} '
            f'L {x:g} {y:g}" fill="none" stroke="#454545" stroke-width=".118"/>'
        )

    def label(self, text, x, y, *, size=8.5, anchor="middle", weight=400):
        self.annotations.append(
            f'<text x="{PLAN_LEFT + x * SCALE:g}" y="{STREET_Y - y * SCALE:g}" '
            f'text-anchor="{anchor}" font-size="{size:g}" font-weight="{weight}">'
            f'{escape(text)}</text>'
        )

    def leader(self, points):
        coords = " ".join(f"{PLAN_LEFT + x * SCALE:g},{STREET_Y - y * SCALE:g}"
                          for x, y in points)
        self.annotations.append(
            f'<polyline points="{coords}" fill="none" stroke="#333" stroke-width=".5" '
            f'marker-end="url(#arrow)"/>'
        )

    def render(self, x_offset):
        state = "After" if self.after else "Before"
        ground = AFTER_PAPER if self.after else "#fff"
        return "\n".join([
            f'<g id="{state.lower()}" transform="translate({x_offset} 0)">',
            f'<rect width="{PANEL_WIDTH}" height="{PAGE_HEIGHT}" fill="{ground}"/>',
            f'<text x="{PANEL_WIDTH / 2:g}" y="25" text-anchor="middle" '
            f'font-size="13" font-weight="700">{state}</text>',
            f'<g transform="translate({PLAN_LEFT} {STREET_Y}) scale({SCALE} {-SCALE})">',
            *self.geometry,
            '</g>',
            *self.annotations,
            '</g>',
        ])


def draw_shell(panel, upstairs):
    if upstairs:
        panel.line([(0, 0), (0, -4.8), (22, -4.8), (22, 0)],
                   color="#666", dash=".38 .25")
        panel.line([(10, 38), (10, 44), (22, 44), (22, 38)],
                   color="#666", dash=".38 .25")
    else:
        panel.box(0, -4.8, 22, 4.8, edge="#666", width=0.13)
        panel.box(10, 38, 12, 6, fill="#fff", edge="none")
        panel.wall("v", 10, 38, 44, thickness=0.62)
        panel.wall("v", 22, 38, 44, thickness=0.62)
        panel.wall("h", 44, 10, 22, openings=((17, 20),), thickness=0.62)
        panel.door((20, 44), (-3, 0), (0, -3))
        panel.line([(0.55, -5.35), (3.55, -5.35)], color="#666")
        panel.line([(0.55, -5.85), (3.55, -5.85)], color="#666")

    panel.box(0, 0, SHELL_WIDTH, SHELL_DEPTH, fill="#fff", edge="none")
    panel.wall("h", 0, 0, SHELL_WIDTH, windows=WINDOWS["front"],
               openings=() if upstairs else ((0.65, 3.45),), thickness=0.78)
    panel.wall("h", SHELL_DEPTH, 0, SHELL_WIDTH, windows=WINDOWS["rear"],
               openings=() if upstairs else ((12, 15),), thickness=0.78)
    panel.wall("v", 0, 0, SHELL_DEPTH, windows=WINDOWS["west"], thickness=0.78)
    panel.wall("v", SHELL_WIDTH, 0, SHELL_DEPTH, windows=WINDOWS["east"], thickness=0.78)
    if not upstairs:
        panel.door((0.65, 0), (2.8, 0), (0, 2.8))
        panel.door((12, 38), (3, 0), (0, 3))


def draw_stair(panel, upstairs):
    panel.wall("v", STAIR_WIDTH, 0, STAIR_HEAD,
               openings=() if upstairs else ((0.65, 3.5),))
    if upstairs:
        panel.line([(0.42, STAIR_FOOT), (3.72, STAIR_FOOT)], color="#777")
    # Leave the label clear of treads and show the opening past the break line.
    for y in range(8 if upstairs else 4, 16):
        panel.line([(0.43, y), (3.72, y)], width=0.1, color="#8a8a8a")
    if upstairs:
        panel.line([(0.43, 7.5), (1.45, 7.5), (1.85, 7.95), (2.2, 7.05),
                    (2.6, 7.5), (3.72, 7.5)], color="#454545")
        panel.leader([(2, 14.7), (2, 8.4)])
        panel.label("DN", 2, 5.45, size=6.7)
    else:
        panel.leader([(2, 5.2), (2, 14.7)])
        panel.label("UP", 2, 16.55, size=6.7)


def draw_counter(panel, x, y, width, *, kitchenette=False):
    panel.box(x, y, width, 1.8, fill="#a9a9a4")
    sink_x = x + width * 0.38
    panel.box(sink_x, y + 0.28, 1.28, 1.25, fill="#fff", radius=0.15)
    panel.line([(sink_x + 0.64, y + 1.38), (sink_x + 0.64, y + 1.64)])
    range_x = x + width - 2.02
    panel.box(range_x, y, 2.02, 1.8, fill="#fff")
    for offset in (0.48, 1.52):
        panel.box(range_x + offset - 0.13, y + 0.38, 0.26, 0.26, radius=0.13)
        panel.box(range_x + offset - 0.13, y + 1.12, 0.26, 0.26, radius=0.13)
    panel.box(x, y, 1.65 if kitchenette else 2, 1.8, fill="#e7e7e4")
    panel.line([(x + 0.28, y + 0.35), (x + 0.28, y + 1.1)])


def draw_bath(panel, x, y, *, new):
    # Keep the entry side free for the door swing and cluster fixtures at the wet wall.
    panel.box(x + 3.65, y + 3.55, 2.7 if new else 3.6, 3, fill="#f1f1ef")
    if new:
        panel.line([(x + 3.85, y + 3.8), (x + 6.05, y + 6.25)],
                   width=0.07, color="#999", dash=".22 .18")
        panel.box(x + 4.87, y + 4.9, 0.24, 0.24, edge="#777", radius=0.12)
    else:
        panel.box(x + 3.94, y + 3.8, 3.02, 2.5, edge="#777", radius=0.38)
    panel.box(x + 1.92, y + 5.95, 1.16, 0.52, fill="#fff", radius=0.1)
    panel.box(x + 2.03, y + 4.87, 0.94, 1.1, fill="#fff", radius=0.44)
    panel.box(x + 4.94, y + 0.45, 1.54, 1.05, fill="#fff", radius=0.2)
    panel.box(x + 5.2, y + 0.64, 0.95, 0.63, edge="#777", radius=0.3)


def draw_first_floor(panel):
    draw_shell(panel, upstairs=False)
    draw_stair(panel, upstairs=False)
    panel.door((4, 3.5), (0, -2.85), (2.85, 0))

    # The existing return connects the parlor to the rear passage around the stair.
    panel.wall("h", 15, 8, SHELL_WIDTH)
    panel.wall("v", 8, 15, 20)
    panel.wall("h", 20, 4, 8)
    bath_opening = ((23.65, 26.45),) if panel.after else ()
    panel.wall("v", 4, 20, WET_WALL, openings=((20.5, 23), *bath_opening))
    panel.wall("h", WET_WALL, 4, SHELL_WIDTH, thickness=0.58)
    panel.door((4, 20.5), (0, 2.5), (2.5, 0))
    draw_counter(panel, 4.35, 30.3, 13.3)
    panel.label("Kitchen / Dining" if panel.after else "Kitchen", 11.8, 34.1)
    panel.label("Back entry", 13.9, 41.65, size=7.5)
    panel.label("Living room" if panel.after else "Parlor", 13, 7.4)
    if not panel.after:
        panel.label("Dining room", 14.2, 23.7)
        panel.label("Front entry", 2.6, -7.3, anchor="start", size=7.5)
        return

    panel.wall("h", 23, 4, 11, new=True, thickness=0.39)
    panel.wall("v", 11, 23, WET_WALL, new=True, thickness=0.39)
    panel.door((4, 26.45), (0, -2.8), (2.8, 0))
    draw_bath(panel, 4, 23, new=True)
    panel.label("Bedroom", 15.6, 20.3)
    panel.label("New", -3.15, 31.2, size=7.5)
    panel.label("bath", -3.15, 29.85, size=7.5)
    panel.leader([(-2.85, 29.3), (-0.7, 29.3), (4.9, 27.8)])
    panel.label("New 2×4 wall", 16.9, 26.1, size=7.45)
    panel.leader([(13.0, 25.35), (12.15, 25.35), (11.2, 26.2)])
    panel.label("Walk-up", -3.65, 16.65, size=7.4)
    panel.label("to 2nd", -3.65, 15.3, size=7.4)
    panel.label("floor", -3.65, 13.95, size=7.4)
    panel.leader([(-3.8, 13.35), (-1.15, 13.35), (1.2, 12.85)])
    panel.label("Shared entry", 4.6, -7.3, anchor="start", size=8)
    panel.leader([(4.05, -7.1), (2.85, -7.1), (2.0, -4.95)])


def draw_second_floor(panel):
    draw_shell(panel, upstairs=True)
    draw_stair(panel, upstairs=True)
    panel.wall("h", 16, 4, SHELL_WIDTH, openings=((8.1, 11.1),))
    panel.door((11.1, 16), (-3, 0), (0, -3))

    # The hall spur gives the two rear rooms and bath independent access.
    panel.wall("h", 20, 0, 11, openings=((7.2, 10.2),))
    panel.door((7.2, 20), (3, 0), (0, 3))
    panel.wall("v", 11, 20, SHELL_DEPTH)
    panel.wall("v", 14, 16, SHELL_DEPTH, openings=((21, 23.8), (31, 33.6)))
    panel.door((14, 23.8), (0, -2.8), (2.8, 0))
    panel.door((14, 33.6), (0, -2.6), (2.6, 0))
    panel.wall("h", WET_WALL, 14, SHELL_WIDTH, thickness=0.58)
    draw_bath(panel, 14, WET_WALL, new=False)

    panel.label("Bedroom" if panel.after else "Bedroom 1", 13.5, 7.3)
    panel.label("Living room" if panel.after else "Bedroom 2", 5.7, 30.3)
    panel.label("Hall", 9.0, 17.55, size=7.4)
    panel.label("Bath", 18.2, 32.05, size=7.5)
    if not panel.after:
        panel.label("Bedroom 3", 17.8, 25.85, size=7.6)
        return

    panel.wall("v", 4, 16, 20, openings=((16.72, 19.5),), new=True, thickness=0.39)
    panel.door((4, 19.5), (0, -2.78), (-2.78, 0))
    draw_counter(panel, 14.38, 27.92, 7.22, kitchenette=True)
    panel.label("Kitchen", 18.05, 19.65, size=8.1)
    panel.label("New", 18.05, 26.0, size=7.1)
    panel.label("kitchenette", 18.05, 24.65, size=7.1)
    panel.leader([(19.6, 26.35), (20.55, 26.35), (20.9, 28.1)])
    panel.label("New door", -3.6, 23.2, size=7.4)
    panel.label("+ 2×4", -3.6, 21.85, size=7.4)
    panel.label("wall", -3.6, 20.5, size=7.4)
    panel.leader([(-3.8, 19.3), (-0.85, 19.3), (2.7, 19.5)])


def write_pair(path, title, draw):
    before = Panel(after=False)
    after = Panel(after=True)
    draw(before)
    draw(after)
    svg = "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="6.5in" '
        f'height="{PAGE_HEIGHT}pt" viewBox="0 0 {PAGE_WIDTH} {PAGE_HEIGHT}" '
        'role="img" aria-labelledby="figure-title" font-family="Verdana, sans-serif" '
        'fill="#242424">',
        f'<title id="figure-title">{escape(title)}</title>',
        '<defs><marker id="arrow" viewBox="0 0 6 5" refX="5.6" refY="2.5" '
        'markerWidth="8" markerHeight="7" orient="auto">'
        '<path d="M 0 0 L 6 2.5 L 0 5 L 1.25 2.5 Z" fill="#333"/>'
        '</marker></defs>',
        '<rect width="100%" height="100%" fill="#fff"/>',
        before.render(0),
        after.render(PAGE_WIDTH - PANEL_WIDTH),
        '</svg>',
    ])
    path.write_text(svg + "\n", encoding="utf-8")


def main():
    output = Path(__file__).resolve().parent / "figures"
    output.mkdir(exist_ok=True)
    figures = (
        ("first-floor-before-after", "First floor — light subdivision", draw_first_floor),
        ("second-floor-before-after", "Second floor — light subdivision", draw_second_floor),
    )
    env = {**os.environ, "SOURCE_DATE_EPOCH": "0"}
    with TemporaryDirectory(prefix="nevin-plans-", dir=output) as temporary:
        staging = Path(temporary)
        for stem, title, draw in figures:
            svg = staging / f"{stem}.svg"
            png = staging / f"{stem}.png"
            pdf = staging / f"{stem}.pdf"
            raster = staging / "untagged.png"
            write_pair(svg, title, draw)
            run(["rsvg-convert", "--dpi-x", "300", "--dpi-y", "300",
                 "--output", raster, svg], check=True, env=env)
            run(["sips", "-s", "dpiWidth", "300", "-s", "dpiHeight", "300",
                 raster, "--out", png], check=True, stdout=DEVNULL)
            run(["rsvg-convert", "--format", "pdf", "--output", pdf, svg],
                check=True, env=env)
        for stem, _, _ in figures:
            for extension in ("svg", "png", "pdf"):
                name = f"{stem}.{extension}"
                (staging / name).replace(output / name)


if __name__ == "__main__":
    main()
