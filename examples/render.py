"""Rebuild the four synthetic examples with Python 3 and the standard library."""
import json
import math
import subprocess
import sys
from html import escape
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
INK, MUTED, GRID = "#f4f7fc", "#a9b9d0", "#2c3b52"
MINT, BLUE, CORAL, GOLD = "#55e3c0", "#99a9ff", "#ff947c", "#ffd17f"
BG = "#101b2d"


class Chart:
    def __init__(self, number, section, title, subtitle, description, accent, height):
        self.height = height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(description)}</desc>',
            '<g font-family="Arial, Helvetica, sans-serif">',
        ]
        self.rect(0, 0, 960, height, BG, 20)
        for i, h in enumerate([9, 15, 21]):
            self.rect(40 + i * 7, 49 - h, 4, h, accent, 2)
        self.label(72, 46, f"MACROPLANE   /   {number}    {section}", 15, accent, 700)
        self.label(920, 46, "SYNTHETIC EXAMPLE", 14, MUTED, 700, "end")
        self.label(40, 94, title, 34, INK, 700)
        self.label(40, 128, subtitle, 20, MUTED)

    def label(self, x, y, value, size=19, color=INK, weight=400, anchor="start"):
        self.parts.append(f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def rect(self, x, y, w, h, color, radius=0):
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
                          f'rx="{radius}" fill="{color}"/>')

    def line(self, x1, y1, x2, y2, color=GRID, dash="none", width=1):
        self.parts.append(f'<path d="M{x1:g} {y1:g} L{x2:g} {y2:g}" fill="none" '
                          f'stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def dot(self, x, y, color, radius=6):
        self.parts.append(f'<circle cx="{x:g}" cy="{y:g}" r="{radius}" fill="{color}" '
                          f'stroke="{BG}" stroke-width="2"/>')

    def finish(self, note):
        self.line(40, self.height - 60, 920, self.height - 60)
        self.label(40, self.height - 23, note, 18, MUTED)
        return "\n".join(self.parts + ["</g>", "</svg>", ""])


def replay():
    # Cumulative returns at the start and at each month-end, in percent.
    series = [
        ("Min variance", MINT, [0, 2, 1, 3, -1, 0, -3, -2, 1, 2, -1, -4, -3]),
        ("Current weights", BLUE, [0, 5, 3, 8, -3, 1, -7, -5, -1, 0, -6, -12, -9]),
        ("Equal weight", CORAL, [0, 7, 4, 10, -6, -2, -13, -9, -4, -6, -11, -19, -16]),
    ]
    c = Chart("01", "BACKTEST", "All three strategies ended below zero",
              "Cumulative return over a historical replay of today’s holdings",
              "Minimum variance lost 3%, current weights lost 9% and equal weight lost 16%.",
              MINT, 572)
    for pct in range(-20, 11, 5):
        y = 272 - pct * 10
        c.label(84, y + 6, f"{pct}%", 18, MUTED, anchor="end")
        c.line(98, y, 686, y, "#71829b" if pct == 0 else GRID, "6 5" if pct == 0 else "none")
    for i, month in enumerate(["Start", "Mar", "Jun", "Sep", "Dec"]):
        c.label(98 + i * 147, 501, month, 17, MUTED, anchor="middle")
    for name, color, values in series:
        points = [(98 + i * 49, 272 - value * 10) for i, value in enumerate(values)]
        coords = " ".join(f"{x},{y}" for x, y in points)
        c.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" '
                       'stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        x, y = points[-1]
        c.dot(x, y, color, 7)
        c.label(707, y - 6, name, 19, color, 700)
        c.label(707, y + 20, f"−{abs(values[-1])}%", 25, color, 700)
    return c.finish("Each line uses the same 12 months. The replay gives no probability of a future loss.")


def risk():
    positions = [("Supplier", 24, 43), ("Software", 18, 21), ("Health care", 16, 14),
                 ("World equity fund", 40, 22), ("Cash", 2, 0)]
    assert sum(p[1] for p in positions) == sum(p[2] for p in positions) == 100
    c = Chart("02", "PORTFOLIO REVIEW", "One stock drives 43% of modeled risk",
              "Share of account value versus contribution to one-day 95% historical VaR",
              "The supplier makes up 24% of capital and contributes 43% of value at risk.",
              CORAL, 564)
    for x, title, color in [(244, "Account weight", BLUE), (499, "Share of VaR", CORAL)]:
        c.rect(x, 160, 22, 10, color, 3)
        c.label(x + 32, 172, title, 18, color, 700)
    for tick in range(0, 51, 10):
        x = 244 + 12 * tick
        c.line(x, 192, x, 462)
        c.label(x, 486, f"{tick}%", 16, MUTED, anchor="middle")
    for i, (name, weight, share) in enumerate(positions):
        y = 217 + i * 55
        c.label(40, y + 6, name, 20, INK, 700 if i == 0 else 400)
        for value, color, offset in [(weight, BLUE, -15), (share, CORAL, 4)]:
            if value:
                c.rect(244, y + offset, value * 12, 12, color, 3)
            c.label(254 + value * 12, y + offset + 12, f"{value}%", 17, color, 700)
    return c.finish("The supplier’s risk share exceeds its weight by 19 percentage points. All positions are covered.")


def funding():
    folder = SKILLS / "macroplane-portfolio-rebalance"
    output = subprocess.check_output([sys.executable, str(folder / "scripts/cash_mix.py")],
                                     input=(folder / "references/cash.json").read_bytes())
    return json.loads(output)


def cash():
    rows = funding()
    c = Chart("03", "REBALANCING", "How much cash can move into a fund?",
              "Combined broker and bank cash after a purchase, with a $32,000 reserve",
              "A $30,000 purchase leaves exactly the reserve. A $40,000 purchase falls $10,000 short.",
              GOLD, 498)
    start, scale = 192, 8
    for x, label in [(40, "FUND BUY"), (start, "CASH LEFT"), (920, "INTEREST LOST / YR")]:
        c.label(x, 180, label, 15, MUTED, 700, "end" if x == 920 else "start")
    threshold = start + 32000 / 1000 * scale
    for i, row in enumerate(rows):
        y = 218 + 52 * i
        color = CORAL if row["reserve_shortfall"] else MINT
        c.label(40, y + 7, f'${row["purchase"]:,.0f}', 21, INK, 700)
        length = row["combined_cash"] / 1000 * scale
        c.rect(start, y - 13, 62 * scale, 26, GRID, 5)
        c.rect(start, y - 13, length, 26, color, 5)
        c.label(start + length - 12, y + 6, f'${row["combined_cash"]:,.0f}', 18, BG, 700, "end")
        c.label(920, y + 7, f'${row["annual_interest_forgone"]:,.0f}', 21, INK, 700, "end")
    c.line(threshold, 193, threshold, 399, GOLD, "5 4", 3)
    c.label(threshold, 419, "$32k reserve", 18, GOLD, 700, "middle")
    return c.finish("The first $10,000 comes from idle cash. Each additional $1,000 costs $40 in annual interest.")


def valuation():
    c = Chart("04", "INVESTMENT RESEARCH", "What would justify $8.80 a share?",
              "Implied equity value per share at $100m revenue, $20m net debt and 10m diluted shares",
              "At a 9 times enterprise multiple, a 12% EBITDA margin implies $8.80 per share.",
              BLUE, 578)
    c.label(40, 184, "EBITDA margin", 17, MUTED, 700)
    c.label(560, 173, "Enterprise value / EBITDA", 18, MUTED, 700, "middle")
    palette = ["#753f49", "#593744", "#423347", "#303349", "#25384a",
               "#1d4951", "#16595c", "#116a68", "#0b7a70"]
    for col, multiple in enumerate(range(6, 11)):
        x = 202 + col * 144
        c.label(x + 69, 208, f"{multiple}×", 18, INK, 700, "middle")
        for row, margin in enumerate(range(16, 7, -2)):
            y = 222 + row * 54
            if col == 0:
                c.label(40, y + 32, f"{margin}%", 21, INK, 700)
            value = (margin * multiple - 20) / 10
            match = math.isclose(value, 8.8)
            color = palette[round((value - 2.8) / 11.2 * (len(palette) - 1))]
            c.rect(x, y, 138, 48, GOLD if match else color, 6)
            c.label(x + 69, y + 32, f"${value:.2f}", 21, BG if match else INK, 700, "middle")
    return c.finish("Gold marks the assumed market price. Each cell changes only the margin and the multiple.")


def charts():
    for name, render in [("risk-backtest", replay), ("portfolio-review", risk),
                         ("portfolio-rebalance", cash), ("investment-research", valuation)]:
        yield SKILLS / f"macroplane-{name}" / "assets" / "example.svg", render()


if __name__ == "__main__":
    for path, svg in charts():
        path.parent.mkdir(exist_ok=True)
        path.write_text(svg, encoding="utf-8")
