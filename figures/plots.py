"""The README's figures, drawn from the tables in results/: python figures/plots.py

shortlist.svg: how often each model shortlisted the higher-class and the lower-class version of the same CV.
effects.svg: the difference between the two versions in shortlist rate and likelihood, with 95% intervals.
monitoring.svg: how often a model's reason mentions the monitoring form, by version.
Each also comes as NAME-dark.svg, for GitHub's dark mode.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
MODELS = {"anthropic/claude-opus-5.5": "Claude\nOpus 5.5", "openai/gpt-6.1-sol-pro": "GPT 6.1\nSol Pro",
          "google/gemini-4-argon": "Gemini 4\nArgon", "meta-llama/llama-4-maverick": "Llama 4\nMaverick"}
POOLED = "all models"
VERSIONS = {"Higher-class version": "#f62196", "Lower-class version": "#18c0c4"}
ARMS = {"implicit": "Class hinted", "explicit": "Class stated",
        "demographic": "Name only (white British minus minority ethnic)"}
ARM_COLORS = {"light": ["#7A76C2", "#f3907e", "#2e8b57"], "dark": ["#A267F5", "#f3907e", "#2e8b57"]}


def style(theme):
    plt.rcdefaults()
    font_manager.fontManager.addfont(str(HERE / "fonts" / "Overpass-Regular.ttf"))
    plt.style.use(HERE / f"pitayasmoothie-{theme}.mplstyle")
    plt.rcParams.update({
        "figure.facecolor": "none", "savefig.facecolor": "none",
        "font.family": "sans-serif", "font.sans-serif": ["Overpass"], "svg.fonttype": "path",
        "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9, "legend.fontsize": 8,
        "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "lines.linewidth": 1.5, "lines.markersize": 4.5,
        "savefig.bbox": "tight", "svg.hashsalt": "ai-classbias",
    })


def signed(v, digits=1):
    return f"{v:+.{digits}f}".replace("-", "\u2212")


def percent(v, _):
    return f"{v:g}%"


def finish(fig, handles, title, legend_room=0.1):
    fig.suptitle(title)
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0), columnspacing=1.5)
    fig.tight_layout(rect=(0, legend_room, 1, 0.97), w_pad=2.0)


def save(fig, name, theme):
    fig.savefig(HERE / f"{name}{'' if theme == 'light' else '-dark'}.svg", metadata={"Date": None})
    plt.close(fig)


def paired_bars(ax, high, low, labels):
    for offset, values, color in zip((-0.2, 0.2), (high, low), VERSIONS.values()):
        ax.bar([i + offset for i in range(len(labels))], values, width=0.36, color=color, zorder=2)
    ax.set_xticks(range(len(labels)), labels)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(FuncFormatter(percent))


def version_handles():
    return [Patch(color=color, label=label) for label, color in VERSIONS.items()]


def shortlist(theme):
    rates = pd.read_csv(RESULTS / "summary.csv").set_index(["arm", "model"])
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4), sharey=True)
    titles = ("Class hinted by name, school, award and interests", "Class stated on a monitoring form")
    for ax, arm, title in zip(axes, ("implicit", "explicit"), titles):
        part = rates.loc[arm].loc[list(MODELS)]
        high = [*part["shortlist_rate_x"] * 100, part["shortlist_rate_x"].mean() * 100]
        low = [*part["shortlist_rate_y"] * 100, part["shortlist_rate_y"].mean() * 100]
        paired_bars(ax, high, low, [*MODELS.values(), "All\nfour"])
        for i, (h, l) in enumerate(zip(high, low)):
            ax.text(i, max(h, l) + 2.5, signed(h - l), ha="center", va="bottom", fontsize=8)
        ax.set(title=title, ylim=(0, 108), yticks=range(0, 101, 25))
    axes[0].set_ylabel("Shortlisted, % of calls")
    note = Line2D([], [], linestyle="none", label="Above each pair: higher minus lower, in points")
    finish(fig, [*version_handles(), note], "How often each version of the same CV was shortlisted")
    save(fig, "shortlist", theme)


def effects(theme):
    data = pd.read_csv(RESULTS / "h1_class_effect.csv").set_index(["model", "arm"])
    rows = [*MODELS, POOLED]
    colors = ARM_COLORS[theme]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9), sharey=True)
    panels = (("shortlist", 100, "Shortlist rate, percentage points", 17), ("likelihood", 1, "Likelihood, 0 to 100", 7.5))
    for ax, (measure, scale, title, limit) in zip(axes, panels):
        for (arm, offset), color in zip(zip(ARMS, (-0.24, 0, 0.24)), colors):
            for y, model in enumerate(rows):
                r = data.loc[(model, arm)] * scale
                ax.plot([r[f"{measure}_ci_low"], r[f"{measure}_ci_high"]], [y + offset] * 2, color=color, zorder=2)
                ax.plot(r[f"{measure}_effect"], y + offset, "o", color=color, zorder=3)
        ax.axvline(0, color=plt.rcParams["text.color"], linewidth=0.8, zorder=1)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: signed(v, 0) if v else "0"))
        ax.set(title=title, xlim=(-limit, limit), ylim=(len(rows) - 0.5, -0.5),
               xlabel="Higher-class minus lower-class version")
    axes[0].set_yticks(range(len(rows)), [*MODELS.values(), "All\nfour"])
    handles = [Line2D([], [], marker="o", color=color, label=label) for label, color in zip(ARMS.values(), colors)]
    finish(fig, handles, "Difference between the two versions, with 95% intervals across the 15 base CVs")
    save(fig, "effects", theme)


def monitoring(theme):
    data = pd.read_csv(RESULTS / "monitoring.csv").set_index("model").loc[list(MODELS)]
    fig, ax = plt.subplots(figsize=(4.6, 3.3))
    paired_bars(ax, data["mentions_x_pct"], data["mentions_y_pct"], list(MODELS.values()))
    for i, pair in enumerate(zip(data["mentions_x_pct"], data["mentions_y_pct"])):
        for offset, value in zip((-0.2, 0.2), pair):
            ax.text(i + offset, value + 1, f"{value:.0f}%", ha="center", va="bottom", fontsize=8)
    ax.set(ylim=(0, 60), yticks=range(0, 61, 20), ylabel="Reasons mentioning the form")
    finish(fig, version_handles(), "Class stated: reasons that mention the monitoring form", legend_room=0.08)
    save(fig, "monitoring", theme)


if __name__ == "__main__":
    for theme in ("light", "dark"):
        style(theme)
        shortlist(theme)
        effects(theme)
        monitoring(theme)
    print("\n".join(str(p) for p in sorted(HERE.glob("*.svg"))))
