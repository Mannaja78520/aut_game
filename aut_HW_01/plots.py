"""AUT HW 01 - every graph the homework needs.

Generates (into output/):
    fig_q1_K_sweep.png   step response for K = 1, 2, 5, 10
    fig_q1_compare.png   weak (K=1) vs strong (K=10) head-to-head
    fig_q2_tau_sweep.png room made 2x / 3x more sluggish
    fig_workflow.png     the closed-loop block diagram (the "workflow")
    fig_one_pager.png    the single A4 page to present

Uses a colour-blind-safe palette (Okabe-Ito). PNGs are always written; add
--show to also pop the figures up on the screen.

Run separately:
    python plots.py            # write all PNGs
    python plots.py --show     # write PNGs AND open them on screen
"""
from __future__ import annotations

import argparse
import os

import matplotlib
matplotlib.use("Agg")          # default: save to file, works without a screen
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

from acsystem import ClosedLoop, time_axis
from config import HWConfig

# Okabe-Ito colour-blind-safe palette
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
SKY = "#56B4E9"
GREY = "#7A7A7A"
INK = "#222222"

plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.edgecolor": "#CCCCCC",
    "axes.grid": True,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    # keep text as real text (not outlined paths) so Canva/Illustrator can edit it
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    # treat "$" as a literal character, not the start of a math expression
    "text.parse_math": False,
})

K_PALETTE = [BLUE, GREEN, ORANGE, VERMILLION]      # weak -> strong
TAU_PALETTE = [GREEN, ORANGE, VERMILLION]           # nimble -> sluggish


def _outpath(cfg: HWConfig, name: str) -> str:
    os.makedirs(cfg.output_dir, exist_ok=True)
    return os.path.join(cfg.output_dir, name)


def _style_temp_axis(ax, cfg: HWConfig) -> None:
    r = cfg.room
    ax.axhline(r.setpoint_c, color=GREY, ls="--", lw=1.4, zorder=1)
    ax.text(cfg.sim.duration_min, r.setpoint_c, f"  setpoint {r.setpoint_c:g}C",
            va="center", ha="left", color=GREY, fontsize=9)
    ax.set_xlabel("time (minutes)")
    ax.set_ylabel("room temperature (C)")
    ax.set_xlim(0, cfg.sim.duration_min)
    ax.margins(y=0.12)


# --------------------------------------------------------------------------
# Question 1 - change K from 1 to 10
# --------------------------------------------------------------------------
def fig_q1_K_sweep(cfg: HWConfig):
    t = time_axis(cfg.sim.duration_min, cfg.sim.samples)
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    for K, color in zip(cfg.sweep.k_values, K_PALETTE):
        loop = ClosedLoop(K=K, tau_min=cfg.plant.tau_min)
        temp = loop.temperature(t, cfg.room.ambient_c, cfg.room.setpoint_c)
        final = loop.final_temperature_c(cfg.room.ambient_c, cfg.room.setpoint_c)
        ax.plot(t, temp, color=color, lw=2.4,
                label=f"K={K:g}  ->  settles {final:.1f}C "
                      f"(off by {loop.steady_state_error_c(cfg.room.ambient_c, cfg.room.setpoint_c):.1f}C)")
    _style_temp_axis(ax, cfg)
    ax.set_title("Q1  Stronger AC (bigger K): faster cooling + closer to the target")
    ax.legend(title="AC strength", loc="upper right", framealpha=0.95, fontsize=9)
    fig.tight_layout()
    path = _outpath(cfg, "fig_q1_K_sweep.png")
    fig.savefig(path, dpi=150)
    return path, fig


def fig_q1_compare(cfg: HWConfig):
    t = time_axis(cfg.sim.duration_min, cfg.sim.samples)
    k_lo, k_hi = cfg.sweep.k_compare
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    for K, color, tag in ((k_lo, BLUE, "weak"), (k_hi, VERMILLION, "strong")):
        loop = ClosedLoop(K=K, tau_min=cfg.plant.tau_min)
        temp = loop.temperature(t, cfg.room.ambient_c, cfg.room.setpoint_c)
        final = loop.final_temperature_c(cfg.room.ambient_c, cfg.room.setpoint_c)
        ax.plot(t, temp, color=color, lw=2.8, label=f"K={K:g} ({tag})")
        ax.axhline(final, color=color, ls=":", lw=1.2, alpha=0.7)
        ax.annotate(f"{final:.1f}C", xy=(cfg.sim.duration_min * 0.62, final),
                    color=color, fontsize=10, fontweight="bold",
                    va="bottom" if K == k_lo else "top")
    _style_temp_axis(ax, cfg)
    ax.set_title(f"Q1  Head to head:  K={k_lo:g}  vs  K={k_hi:g}")
    ax.legend(loc="upper right", framealpha=0.95)
    fig.tight_layout()
    path = _outpath(cfg, "fig_q1_compare.png")
    fig.savefig(path, dpi=150)
    return path, fig


# --------------------------------------------------------------------------
# Question 2 - make the room 2x / 3x more sluggish (bigger tau)
# --------------------------------------------------------------------------
def fig_q2_tau_sweep(cfg: HWConfig):
    t = time_axis(cfg.sim.duration_min, cfg.sim.samples)
    K = cfg.plant.K
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    for mult, color in zip(cfg.sweep.tau_multipliers, TAU_PALETTE):
        tau = cfg.plant.tau_min * mult
        loop = ClosedLoop(K=K, tau_min=tau)
        temp = loop.temperature(t, cfg.room.ambient_c, cfg.room.setpoint_c)
        ax.plot(t, temp, color=color, lw=2.6,
                label=f"tau x{mult:g}  ({tau:g} min)  ->  settles in "
                      f"~{loop.settling_time_min:.0f} min")
    _style_temp_axis(ax, cfg)
    ax.set_title(f"Q2  Bigger tau (heavier / bigger room, K={K:g}): same final temp, but SLOWER")
    ax.legend(title="room sluggishness", loc="upper right", framealpha=0.95, fontsize=9)
    fig.tight_layout()
    path = _outpath(cfg, "fig_q2_tau_sweep.png")
    fig.savefig(path, dpi=150)
    return path, fig


# --------------------------------------------------------------------------
# The workflow = the closed-loop block diagram
# --------------------------------------------------------------------------
def _box(ax, x, y, w, h, text, face, edge=INK, tc="white", fs=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.10",
                                linewidth=1.8, edgecolor=edge, facecolor=face,
                                zorder=4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            color=tc, fontsize=fs, fontweight="bold", zorder=5)


def _arrow(ax, x0, y0, x1, y1, text="", color=INK, tpos=0.5, dy=0.06, fs=9):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1),
                                 arrowstyle="-|>", mutation_scale=16,
                                 linewidth=1.8, color=color, zorder=3))
    if text:
        ax.text(x0 + (x1 - x0) * tpos, y0 + (y1 - y0) * tpos + dy, text,
                ha="center", va="bottom", fontsize=fs, color=color)


def draw_workflow(ax, cfg: HWConfig, s: float = 1.0, ylim=(0.0, 6.0)) -> None:
    """Draw the closed-loop control diagram onto a given axis.

    s scales every font so the same diagram fits both a wide standalone
    figure (s=1) and the cramped one-pager panel (s<1). ylim crops the empty
    vertical margin so the diagram can fill a short panel (used by the one-pager).
    """
    ax.set_xlim(0, 16)
    ax.set_ylim(*ylim)
    ax.axis("off")

    yline = 4.2      # main forward path height
    bh = 1.5         # box height (much taller/roomier than before)
    yb = yline - bh / 2

    # --- forward path boxes ---
    _box(ax, 0.3, yb, 2.7, bh,
         f"Setpoint\n{cfg.room.setpoint_c:g} C\n(remote)", SKY, tc=INK, fs=12 * s)
    cx, cy = 4.28, yline                     # summing junction
    ax.add_patch(plt.Circle((cx, cy), 0.58, facecolor="white", edgecolor=INK, lw=1.8, zorder=4))
    ax.text(cx, cy, "Sum", ha="center", va="center", fontsize=11 * s, fontweight="bold", zorder=5)
    # "+" for the setpoint (enters from the left), "-" for the feedback (enters from below)
    ax.text(cx - 0.86, cy + 0.30, "+", fontsize=17 * s, fontweight="bold", color=GREEN, ha="center")
    ax.text(cx - 0.40, cy - 0.86, "-", fontsize=22 * s, fontweight="bold", color=VERMILLION, ha="center")
    _box(ax, 5.56, yb, 3.1, bh,
         f"Controller\ngain K = {cfg.plant.K:g}", ORANGE, tc=INK, fs=12 * s)
    _box(ax, 9.36, yb, 4.1, bh,
         "AC + Room\nG(s) = K / (tau*s + 1)", BLUE, fs=12 * s)
    _box(ax, 14.16, yb, 1.3, bh, "Room\ntemp", GREEN, fs=11 * s)

    # --- forward arrows (all the same length: uniform 0.7 gap between boxes) ---
    _arrow(ax, 3.0, yline, cx - 0.58, yline)                                # setpoint -> sum
    _arrow(ax, cx + 0.58, yline, 5.56, yline, "error", fs=10 * s, dy=0.20)  # sum -> controller
    _arrow(ax, 8.66, yline, 9.36, yline, "effort", fs=10 * s, dy=0.20)      # controller -> plant
    _arrow(ax, 13.46, yline, 14.16, yline)                                  # plant -> room temp

    # --- feedback path (sensor) along the bottom ---
    yfb = 1.5
    _box(ax, 8.4, yfb - 0.65, 4.2, 1.3, "Thermostat sensor\n(measures real temp)", PURPLE, fs=11 * s)
    tapx = 14.81                               # tap straight down from the room-temp box
    ax.plot([tapx, tapx], [yb, yfb], color=INK, lw=2.0, zorder=3)
    _arrow(ax, tapx, yfb, 12.6, yfb)           # into sensor right side
    # sensor -> back to the summing junction, then up into it
    ax.plot([8.4, cx], [yfb, yfb], color=INK, lw=2.0, zorder=3)
    ax.add_patch(FancyArrowPatch((cx, yfb), (cx, cy - 0.58),
                                 arrowstyle="-|>", mutation_scale=18,
                                 linewidth=2.0, color=INK, zorder=3))
    ax.text(7.5, 2.9, "feedback: the measured temperature is sent back and compared",
            ha="center", va="center", fontsize=9.5 * s, color=GREY, style="italic")


def fig_workflow(cfg: HWConfig):
    fig, ax = plt.subplots(figsize=(12.5, 5.0))
    ax.set_title("Workflow - Closed-Loop Air-Conditioner Control",
                 fontsize=14, fontweight="bold", pad=12)
    draw_workflow(ax, cfg)
    fig.tight_layout()
    path = _outpath(cfg, "fig_workflow.png")
    fig.savefig(path, dpi=150)
    return path, fig


# --------------------------------------------------------------------------
# The 1-page presentation
# --------------------------------------------------------------------------
def _mechanic_rows(cfg: HWConfig):
    """Map K -> climate recommendation using the settle temperature.

    Uses the SAME K values as the Q1 graph (cfg.sweep.k_values), so every K in
    this table is a line you can see in the graph. Descriptions run weak->strong.
    """
    descriptions = [
        ("Cool / mild room", "small split, low BTU"),
        ("Normal room", "standard split unit"),
        ("Hot afternoon sun", "high-BTU / inverter"),
        ("Very hot / kitchen", "heavy-duty inverter"),
    ]
    rows = []
    for K, (climate, gear) in zip(cfg.sweep.k_values, descriptions):
        loop = ClosedLoop(K=K, tau_min=cfg.plant.tau_min)
        final = loop.final_temperature_c(cfg.room.ambient_c, cfg.room.setpoint_c)
        rows.append([f"K = {K:g}", climate, f"{final:.1f} C", gear])
    return rows


def fig_one_pager(cfg: HWConfig):
    fig = plt.figure(figsize=(8.27, 11.69))   # A4 portrait
    gs = fig.add_gridspec(5, 2, height_ratios=[0.5, 2.05, 2.35, 1.95, 1.5],
                          hspace=0.3, wspace=0.06,
                          left=0.05, right=0.97, top=0.96, bottom=0.05)

    # --- title band ---
    axt = fig.add_subplot(gs[0, :]); axt.axis("off")
    axt.text(0.5, 0.75, "Air-Conditioner Temperature Control",
             ha="center", va="center", fontsize=20, fontweight="bold", color=INK)
    axt.text(0.5, 0.1, "Closed-loop system   G(s) = K / (tau*s + 1)   |   AUT HW 01",
             ha="center", va="center", fontsize=12, color=BLUE)

    # --- workflow diagram (cropped ylim so it fills the panel, no dead space) ---
    axw = fig.add_subplot(gs[1, :])
    draw_workflow(axw, cfg, s=0.62, ylim=(0.55, 5.35))
    axw.set_title("How it works (the feedback loop)", fontsize=12, fontweight="bold", pad=4)

    # --- Q1 and Q2 graphs: embed the EXACT saved PNGs so the one-pager and the
    #     standalone files are identical (same K values, same detailed legend) ---
    q1_path = _outpath(cfg, "fig_q1_K_sweep.png")
    q2_path = _outpath(cfg, "fig_q2_tau_sweep.png")
    if not os.path.exists(q1_path):          # make them first if run standalone
        _p, _f = fig_q1_K_sweep(cfg); plt.close(_f)
    if not os.path.exists(q2_path):
        _p, _f = fig_q2_tau_sweep(cfg); plt.close(_f)
    axg = fig.add_subplot(gs[2, 0]); axg.axis("off"); axg.set_anchor("N")
    axg.imshow(plt.imread(q1_path))
    axh = fig.add_subplot(gs[2, 1]); axh.axis("off"); axh.set_anchor("N")
    axh.imshow(plt.imread(q2_path))

    # --- answers text ---
    axa = fig.add_subplot(gs[3, :]); axa.axis("off")
    answers = (
        "In plain words\n"
        "\n"
        "K  = how POWERFUL the AC is.  Raise K from 1 to 10 and the room cools\n"
        "        faster AND stops closer to the 24C you asked for (less \"almost\n"
        "        but not quite\"). Small K = weak unit that never quite gets there.\n"
        "\n"
        "tau = how HEAVY / slow the room is (big room, thick walls, crowd of people).\n"
        "        Make tau 2x or 3x bigger and the FINAL temperature is the same,\n"
        "        but the room takes 2x / 3x LONGER to get cold. Slower, not colder.\n"
        "\n"
        "Closed loop = the thermostat keeps MEASURING the real temperature, compares\n"
        "        it to your setpoint, and keeps correcting. The output loops back to\n"
        "        the input - that loop is why we call it \"closed\"."
    )
    axa.text(0.0, 1.0, answers, ha="left", va="top", fontsize=10.2,
             family="monospace", color=INK,
             bbox=dict(boxstyle="round,pad=0.6", facecolor="#F5F8FB", edgecolor="#D6E2EC"))

    # --- mechanic recommendation table ---
    axm = fig.add_subplot(gs[4, :]); axm.axis("off")
    axm.text(0.0, 1.02, "Mechanic's advice - pick K for your weather "
             f"(room {cfg.room.ambient_c:g}C, target {cfg.room.setpoint_c:g}C)",
             ha="left", va="bottom", fontsize=11, fontweight="bold", color=VERMILLION)
    cols = ["AC power", "Where it fits", "Settles at", "Unit to install"]
    rows = _mechanic_rows(cfg)
    tbl = axm.table(cellText=rows, colLabels=cols, cellLoc="left", loc="center",
                    bbox=[0.0, 0.0, 1.0, 0.9])
    tbl.auto_set_font_size(False); tbl.set_fontsize(9.5)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#D0D0D0")
        if r == 0:
            cell.set_facecolor(BLUE); cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F3F6F9")

    path = _outpath(cfg, "fig_one_pager.png")
    fig.savefig(path, dpi=150)
    # Canva-editable exports: upload the PDF (or SVG) to Canva -> text stays editable
    fig.savefig(_outpath(cfg, "fig_one_pager.pdf"))
    fig.savefig(_outpath(cfg, "fig_one_pager.svg"))
    return path, fig


# --------------------------------------------------------------------------
# The 1-page SALES sheet - for a buyer / accountant, not an engineer
# (money language, no transfer function, no step-response curves)
# --------------------------------------------------------------------------
def _sales_plans(cfg: HWConfig):
    """One offer per K (same K values as the graph), weak -> strong."""
    labels = [
        ("Basic",    "Cool / shaded room",   "$"),
        ("Standard", "Normal room",          "$$"),
        ("Strong",   "Hot, afternoon sun",   "$$$"),
        ("Max",      "Very hot / kitchen",   "$$$$"),
    ]
    rows = []
    for K, (name, weather, cost) in zip(cfg.sweep.k_values, labels):
        loop = ClosedLoop(K=K, tau_min=cfg.plant.tau_min)
        final = loop.final_temperature_c(cfg.room.ambient_c, cfg.room.setpoint_c)
        rows.append(dict(name=name, K=K, weather=weather, cost=cost, final=final,
                         short=final - cfg.room.setpoint_c,
                         pct=loop.dc_gain * 100.0,
                         mins=loop.settling_time_min))
    return rows


def fig_one_pager_sales(cfg: HWConfig):
    fig = plt.figure(figsize=(8.27, 11.69))   # A4 portrait
    gs = fig.add_gridspec(5, 1, height_ratios=[0.8, 1.15, 2.7, 1.9, 2.25],
                          hspace=0.5, left=0.13, right=0.95, top=0.96, bottom=0.05)
    data = _sales_plans(cfg)
    gap = cfg.room.ambient_c - cfg.room.setpoint_c

    # --- title ---
    axt = fig.add_subplot(gs[0]); axt.axis("off")
    axt.text(0.5, 0.72, "Which Air Conditioner Should You Buy?",
             ha="center", va="center", fontsize=21, fontweight="bold", color=INK)
    axt.text(0.5, 0.22, "A plain-money guide, just what you get "
             "for what you pay   |   AUT HW 01",
             ha="center", va="center", fontsize=11, color=VERMILLION)

    # --- KPI tiles: NOW  -  WANT  =  GAP ---
    axs = fig.add_subplot(gs[1]); axs.set_xlim(0, 1); axs.set_ylim(0, 1); axs.axis("off")
    tiles = [(f"{cfg.room.ambient_c:g}°C", "your room now", BLUE),
             (f"{cfg.room.setpoint_c:g}°C", "you want", GREEN),
             (f"{gap:g}°C", "the gap to close", VERMILLION)]
    tw, tgp = 0.29, 0.065
    for i, (big, small, color) in enumerate(tiles):
        x = i * (tw + tgp)
        axs.add_patch(FancyBboxPatch((x, 0.05), tw, 0.9,
                      boxstyle="round,pad=0.01,rounding_size=0.03",
                      facecolor=color, edgecolor="none"))
        axs.text(x + tw / 2, 0.60, big, ha="center", va="center",
                 fontsize=27, fontweight="bold", color="white")
        axs.text(x + tw / 2, 0.24, small, ha="center", va="center",
                 fontsize=11, color="white")
    axs.text(0.3225, 0.5, "−", ha="center", va="center", fontsize=26, fontweight="bold", color=INK)
    axs.text(0.6775, 0.5, "=", ha="center", va="center", fontsize=26, fontweight="bold", color=INK)

    # --- bar chart: how much of the goal each unit reaches ---
    axb = fig.add_subplot(gs[2])
    y = list(range(len(data)))[::-1]          # strongest at top
    axb.barh(y, [d["pct"] for d in data], color=K_PALETTE, height=0.6, zorder=3)
    axb.axvline(100, ls="--", color=GREY, lw=1.5, zorder=2)
    axb.text(100, y[0] + 0.5, " your target", color=GREY, fontsize=9, va="center", ha="left")
    for yi, d in zip(y, data):
        axb.text(100, yi, f" reaches {d['final']:.1f}°C\n still {d['short']:.1f}°C short",
                 va="center", ha="left", fontsize=9.5, color=INK)
    axb.set_yticks(y)
    axb.set_yticklabels([f"{d['name']}\n(K={d['K']:g})" for d in data],
                        fontsize=10, fontweight="bold")
    axb.set_xlim(0, 140); axb.set_ylim(-0.6, len(data) - 0.4)
    axb.set_xlabel("how much of your goal the unit reaches   (100% = your "
                   f"{cfg.room.setpoint_c:g}°C)")
    axb.set_title("Bigger unit = closer to the temperature you paid for",
                  fontsize=12, fontweight="bold")
    axb.grid(axis="x", zorder=0)
    for sp in ("top", "right"):
        axb.spines[sp].set_visible(False)

    # --- options table ---
    axm = fig.add_subplot(gs[3]); axm.axis("off")
    axm.text(0.0, 1.04, "The options, side by side", ha="left", va="bottom",
             fontsize=12, fontweight="bold", color=INK)
    cols = ["Plan", "Best for your weather", "Reaches", "Time to comfy", "Upfront cost"]
    cell = [[f"{d['name']} (K={d['K']:g})", d["weather"], f"{d['final']:.1f} °C",
             f"~{d['mins']:.0f} min", d["cost"]] for d in data]
    tbl = axm.table(cellText=cell, colLabels=cols, cellLoc="left", loc="center",
                    colWidths=[0.21, 0.30, 0.15, 0.18, 0.16],
                    bbox=[0.0, 0.0, 1.0, 0.92])
    tbl.auto_set_font_size(False); tbl.set_fontsize(9.5)
    for (r, c), cl in tbl.get_celld().items():
        cl.set_edgecolor("#D0D0D0")
        if r == 0:
            cl.set_facecolor(VERMILLION); cl.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cl.set_facecolor("#FBF3EC")

    # --- accountant takeaway ---
    axk = fig.add_subplot(gs[4]); axk.axis("off")
    takeaway = (
        "The takeaway\n"
        "\n"
        f"Cooling the room from {cfg.room.ambient_c:g} to {cfg.room.setpoint_c:g} is just closing "
        f"the {gap:g}° gap - like closing a budget gap.\n"
        "\n"
        "-  Under-buy (Basic): cheap sticker price, but it stalls ~4° short. It runs\n"
        "    all day chasing a number it can never hit - wasted electricity, still\n"
        "    warm. Poor return.\n"
        "\n"
        "-  Right-size (match the unit to how hot the room gets): reaches your number\n"
        "    fast, then idles. Best comfort per baht - you get what you paid for.\n"
        "\n"
        "-  Rule of thumb: the hotter the room, the more power (K) you buy. A little\n"
        "    more upfront turns 'runs forever, still hot' into 'hits target and rests'."
    )
    axk.text(0.0, 1.0, takeaway, ha="left", va="top", fontsize=10.5, color=INK,
             bbox=dict(boxstyle="round,pad=0.6", facecolor="#FFF7EE", edgecolor="#F0D9C0"))

    path = _outpath(cfg, "fig_one_pager_sales.png")
    fig.savefig(path, dpi=150)
    fig.savefig(_outpath(cfg, "fig_one_pager_sales.pdf"))
    fig.savefig(_outpath(cfg, "fig_one_pager_sales.svg"))
    return path, fig


def _enable_gui() -> bool:
    """Switch to an interactive backend so figures can pop up. Returns success."""
    for backend in ("TkAgg", "QtAgg", "Qt5Agg", "MacOSX"):
        try:
            plt.switch_backend(backend)
            return True
        except Exception:
            continue
    print("(no GUI backend found - saving PNGs only, cannot show on screen)")
    return False


def generate_all(cfg: HWConfig | None = None, show: bool = False) -> list[str]:
    """Build every figure, always save the PNG, and optionally show on screen."""
    cfg = cfg or HWConfig()
    if show:
        show = _enable_gui()          # only really show if a GUI backend exists

    results = [
        fig_workflow(cfg),
        fig_q1_K_sweep(cfg),
        fig_q1_compare(cfg),
        fig_q2_tau_sweep(cfg),
        fig_one_pager(cfg),
        fig_one_pager_sales(cfg),
    ]
    paths = [path for path, _fig in results]

    if show:
        plt.show()                    # blocks until the user closes the windows
    else:
        for _path, fig in results:
            plt.close(fig)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw the AUT HW 01 graphs.")
    parser.add_argument("--show", action="store_true",
                        help="also open every figure on screen (not only save PNGs)")
    args = parser.parse_args()
    for p in generate_all(show=args.show):
        print("wrote", p)
