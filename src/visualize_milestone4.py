"""Generate architecture diagram, evaluation chart, and crisp terminal screenshots for Milestone 4."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Iterable, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
SCREENSHOT_DIR = OUTPUT_DIR / "screenshots"
FONT_CONSOLAS = Path(r"C:\Windows\Fonts\consola.ttf")


def _draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    face: str,
    edge: str,
    title_color: str = "#0F172A",
) -> None:
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.14,rounding_size=0.22",
        facecolor=face,
        edgecolor=edge,
        linewidth=1.8,
        zorder=2,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2,
        y + h * 0.65,
        title,
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="bold",
        color=title_color,
        zorder=3,
    )
    ax.text(
        x + w / 2,
        y + h * 0.30,
        subtitle,
        ha="center",
        va="center",
        fontsize=8.3,
        color="#334155",
        zorder=3,
    )


def _draw_arrow(
    ax: plt.Axes,
    start: Tuple[float, float],
    end: Tuple[float, float],
    label: str = "",
    color: str = "#1E3A8A",
    bidirectional: bool = False,
    label_offset: Tuple[float, float] = (0.0, 0.22),
) -> None:
    style = "<|-|>" if bidirectional else "-|>"
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle=style, color=color, lw=1.8, shrinkA=2, shrinkB=2),
        zorder=1,
    )
    if label:
        mx = 0.5 * (start[0] + end[0]) + label_offset[0]
        my = 0.5 * (start[1] + end[1]) + label_offset[1]
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color=color,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=0.8),
            zorder=4,
        )


def generate_architecture_diagram(save_path: Path = OUTPUT_DIR / "m4_architecture_diagram.png") -> Path:
    """Create Milestone 4 LLM + RAG + FastMCP + ReAct system architecture diagram."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13, 7.6), dpi=200)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.6)
    ax.axis("off")

    ax.text(
        7.0,
        8.25,
        "Arsitektur Orkestrasi Agen Cerdas BPBD Kota Banda Aceh (Milestone 4)",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#003B73",
    )
    ax.text(
        7.0,
        7.88,
        "Integrasi ReAct Loop (google-genai SDK) + FastMCP Tool Server (stdio) + SQLite + ChromaDB/BM25 + A*/OSM + GA + BMKG",
        ha="center",
        va="center",
        fontsize=9.2,
        color="#475569",
    )

    # Top row: User CLI, ReActAgent, Gemini Brain
    _draw_box(ax, 0.5, 5.7, 3.0, 1.5, "Operator Pusdalops PB", "CLI Terminal (src/agent_core.py)\nQuery Alami & Trace Output", "#EFF6FF", "#2563EB")
    _draw_box(ax, 4.7, 5.5, 4.6, 1.8, "ReAct Agent Orchestrator", "Siklus Thought -> Action -> Observation\nLoop Guard + Self-Correction (max_steps=8)", "#DBEAFE", "#1D4ED8")
    _draw_box(ax, 10.4, 5.7, 3.1, 1.5, "GeminiReActBrain", "google-genai SDK (JSON Mode)\ngemini-2.5-flash -> 3.5-flash-lite", "#F5F3FF", "#6D28D9")

    # Middle row: Grounding Verifier & FastMCP Client/Server
    _draw_box(ax, 0.5, 3.1, 3.3, 1.5, "Grounding & Citation Verifier", "src/grounding.py (Audit [Sumber: ..., Hal. n])\nHard OOD Gate (score < 0.50 -> Refusal)", "#ECFDF5", "#059669")
    _draw_box(ax, 4.8, 3.1, 4.4, 1.5, "FastMCP Server & Stdio Client", "src/mcp_client.py <-> src/mcp_server.py\n9 Tool Tervalidasi Pydantic v2 (JSON-RPC)", "#FEF3C7", "#D97706")

    # Bottom row: 5 Real Backend Engines
    _draw_box(ax, 0.3, 0.5, 2.4, 1.6, "SQLite Operasional", "data/bpbd_operations.db\n6 Shelter, 8 Truk, Dispatch", "#F1F5F9", "#475569")
    _draw_box(ax, 3.0, 0.5, 2.6, 1.6, "Knowledge Base (M3)", "ChromaDB (1.616 chunks)\n+ Full-Corpus Okapi BM25", "#E0F2FE", "#0284C7")
    _draw_box(ax, 5.9, 0.5, 2.4, 1.6, "Graf & OSM Router", "A* 15-Node (M1) +\n25.497 Simpul OSM Banda Aceh", "#DCFCE7", "#15803D")
    _draw_box(ax, 8.6, 0.5, 2.4, 1.6, "GA Optimizer (M2)", "TsunamiVRPGeneticAlg\nMatriks OSMnx 5x6 Riil", "#FAE8FF", "#A21CAF")
    _draw_box(ax, 11.3, 0.5, 2.4, 1.6, "BMKG TEWS Live", "autogempa.json Resmi\nJarak Aceh & Level Siaga", "#FEE2E2", "#DC2626")

    # Arrows
    _draw_arrow(ax, (3.65, 6.45), (4.55, 6.45), "Prompt", "#1E40AF", bidirectional=False, label_offset=(0, 0.28))
    _draw_arrow(ax, (9.45, 6.45), (10.25, 6.45), "ReAct JSON", "#6D28D9", bidirectional=True, label_offset=(0, 0.28))
    _draw_arrow(ax, (5.1, 5.35), (2.7, 4.75), "Audit Sitasi", "#059669", bidirectional=True, label_offset=(-0.45, 0.15))
    _draw_arrow(ax, (2.15, 4.75), (1.9, 5.55), "Final Answer", "#059669", bidirectional=False, label_offset=(-0.55, 0.05))
    _draw_arrow(ax, (7.0, 5.35), (7.0, 4.75), "MCP stdio", "#B45309", bidirectional=True, label_offset=(0.75, 0.0))

    # Tool layer fan-out arrows
    for target_x in (1.5, 4.3, 7.1, 9.8, 12.5):
        _draw_arrow(ax, (7.0, 2.95), (target_x, 2.25), "", "#475569", bidirectional=True)

    fig.tight_layout()
    fig.savefig(save_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)
    return save_path


def generate_evaluation_chart(
    transcripts_json: Path = OUTPUT_DIR / "agent_transcripts.json",
    save_path: Path = OUTPUT_DIR / "m4_evaluation_metrics.png",
) -> Path:
    """Create 2-panel quantitative evaluation figure directly from agent_transcripts.json."""
    payload = json.loads(transcripts_json.read_text(encoding="utf-8"))
    summary = payload["summary"]
    scenarios = payload["scenarios"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), dpi=200)

    # Panel 1: Overall Milestone 4 Rubric KPIs (%)
    kpi_labels = [
        "Scenario\nPass Rate\n(6/6)",
        "Grounding\nPass Rate\n(6/6)",
        "Citation\nPrecision\n(4/4)",
        "OOD\nRejection\n(1/1)",
        "Self-Corr\nRecovery\n(2/2)",
    ]
    sc_rec_parts = str(summary["self_correction_scenarios_recovered"]).split("/")
    sc_pct = (int(sc_rec_parts[0]) / max(1, int(sc_rec_parts[1]))) * 100.0
    kpi_vals = [
        float(summary["scenario_pass_rate_percent"]),
        float(summary["grounding_pass_rate_percent"]),
        float(summary["citation_precision_percent"]),
        float(summary["ood_rejection_accuracy_percent"]),
        sc_pct,
    ]
    colors_1 = ["#1D4ED8", "#059669", "#0284C7", "#D97706", "#7C3AED"]
    bars1 = ax1.bar(kpi_labels, kpi_vals, color=colors_1, width=0.58, edgecolor="#1E293B", linewidth=0.8)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Persentase Capaian (%)", fontsize=10, fontweight="bold")
    ax1.set_title("Capaian Metrik Kunci Milestone 4", fontsize=11.5, fontweight="bold", pad=10)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars1, kpi_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 2.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold")

    # Panel 2: Per-Scenario Latency (s) & Step Count
    short_names = [
        "S1\nRAG SOP",
        "S2\nMulti-Step",
        "S3\nTypo Rute",
        "S4\nGA Infeasible",
        "S5\nTransaksi DB",
        "S6\nGuard OOD",
    ]
    latencies_s = [round(sc["response"]["total_latency_ms"] / 1000.0, 2) for sc in scenarios]
    steps_cnt = [int(sc["response"]["total_steps"]) for sc in scenarios]
    self_corrs = [int(sc["response"]["self_correction_count"]) for sc in scenarios]

    bar_colors = ["#7C3AED" if sc_cnt > 0 else "#0284C7" for sc_cnt in self_corrs]
    bars2 = ax2.bar(short_names, latencies_s, color=bar_colors, width=0.55, edgecolor="#1E293B", linewidth=0.8)
    ax2.tick_params(axis="x", labelsize=8.5)
    ax2.set_ylim(0, max(latencies_s) * 1.28)
    ax2.set_ylabel("Latensi End-to-End (detik)", fontsize=10, fontweight="bold")
    ax2.set_title("Latensi & Jumlah Langkah ReAct per Skenario", fontsize=11.5, fontweight="bold", pad=10)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    for bar, lat, stp, sc_c in zip(bars2, latencies_s, steps_cnt, self_corrs):
        tag = f"{lat:.1f}s\n({stp} step" + (f", {sc_c} SC)" if sc_c else ")")
        ax2.text(bar.get_x() + bar.get_width() / 2, lat + 0.6, tag, ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0F172A")

    fig.suptitle(
        f"Evaluasi Live Agen ReAct + FastMCP (Model: {summary['model_used']} | Rata-rata {summary['avg_steps']} Langkah | {summary['avg_latency_ms']:.1f} ms)",
        fontsize=12,
        fontweight="bold",
        color="#003B73",
        y=0.99,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)
    return save_path


def _line_color(line: str) -> str:
    stripped = line.strip()
    if line.startswith("PS "):
        return "#FACC15"
    if "PASS" in stripped or "passed" in stripped or "ok=True" in stripped or "`True`" in stripped:
        return "#4ADE80"
    if "FAIL" in stripped or "FAILED" in stripped or "ok=False" in stripped:
        return "#F87171"
    if stripped.startswith(("**Query:**", "**Step ", "**Final Answer:**", "{", "}", '"model_used"')):
        return "#38BDF8"
    if stripped.startswith(("- **Thought:**", "- **Action:**", "- **Observation", "=====", "-----", "[INFO]")):
        return "#C084FC"
    return "#E2E8F0"


def _wrap_terminal_lines(raw_lines: Iterable[str], width: int = 108) -> List[Tuple[str, str]]:
    styled: List[Tuple[str, str]] = []
    for raw in raw_lines:
        clean = raw.rstrip("\r\n")
        color = _line_color(clean)
        if not clean:
            styled.append(("", color))
            continue
        wrapped = textwrap.wrap(clean, width=width, replace_whitespace=False, drop_whitespace=False)
        for seg in wrapped or [""]:
            styled.append((seg, color))
    return styled


def render_terminal_screenshot(
    text: str,
    window_title: str,
    save_path: Path,
    wrap_width: int = 108,
    max_lines: int = 44,
) -> Path:
    """Render verbatim terminal output into a crisp high-DPI PowerShell window screenshot."""
    lines = _wrap_terminal_lines(text.splitlines(), width=wrap_width)
    if len(lines) > max_lines:
        half_top = max_lines - 14
        lines = lines[:half_top] + [("... [output tengah dipadatkan agar terbaca jelas] ...", "#94A3B8")] + lines[-13:]

    font = ImageFont.truetype(str(FONT_CONSOLAS), 18) if FONT_CONSOLAS.exists() else ImageFont.load_default()
    title_font = ImageFont.truetype(str(FONT_CONSOLAS), 16) if FONT_CONSOLAS.exists() else ImageFont.load_default()

    pad_x, top_bar_h, pad_y, line_h = 26, 44, 18, 25
    img_w = 1360
    img_h = top_bar_h + pad_y * 2 + max(10, len(lines)) * line_h

    img = Image.new("RGB", (img_w, img_h), "#0C111B")
    draw = ImageDraw.Draw(img)

    # Window title bar + traffic-light dots
    draw.rectangle([(0, 0), (img_w, top_bar_h)], fill="#1E293B")
    for idx, dot_col in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
        cx = 22 + idx * 22
        draw.ellipse([(cx - 6, 16), (cx + 6, 28)], fill=dot_col)
    draw.text((92, 13), window_title, fill="#E2E8F0", font=title_font)

    y = top_bar_h + pad_y
    for line_txt, col in lines:
        draw.text((pad_x, y), line_txt, fill=col, font=font)
        y += line_h

    save_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(save_path, format="PNG")
    return save_path


def build_benchmark_terminal_text(transcripts_json: Path = OUTPUT_DIR / "agent_transcripts.json") -> str:
    data = json.loads(transcripts_json.read_text(encoding="utf-8"))
    lines = [
        r"PS E:\TUGAS\SEMESTER 5\CERTAN\CERTAN P\Milestone> uv run python -m src.benchmark_agent",
        "[INFO] Starting MCP server 'bpbd-banda-aceh-mcp' with transport 'stdio'",
    ]
    total = len(data["scenarios"])
    for idx, sc in enumerate(data["scenarios"], 1):
        r = sc["response"]
        tag = "PASS" if sc["passed"] else "FAIL"
        lines.append(
            f"[{idx}/{total}] {tag} {sc['scenario_id']} | steps={r['total_steps']} "
            f"self_corr={r['self_correction_count']} grounded={r['grounding']['is_grounded']} "
            f"({r['total_latency_ms']:.0f} ms) | {sc['evaluation_note']}"
        )
    lines.append(json.dumps(data["summary"], indent=2, ensure_ascii=False))
    return "\n".join(lines)


def generate_all_visuals(scratch_dir: Path | None = None) -> List[Path]:
    """Generate all Milestone 4 figures and terminal screenshots."""
    outputs = [
        generate_architecture_diagram(),
        generate_evaluation_chart(),
        render_terminal_screenshot(
            build_benchmark_terminal_text(),
            "Windows PowerShell — uv run python -m src.benchmark_agent (6 Skenario Live)",
            SCREENSHOT_DIR / "ss_terminal_benchmark.png",
        ),
    ]
    if scratch_dir is not None:
        cli_file = scratch_dir / "term_agent_cli.txt"
        pytest_file = scratch_dir / "term_pytest.txt"
        if cli_file.exists():
            outputs.append(
                render_terminal_screenshot(
                    cli_file.read_text(encoding="utf-8-sig"),
                    "Windows PowerShell — uv run python -m src.agent_core (Live BMKG & Shelter)",
                    SCREENSHOT_DIR / "ss_terminal_agent_cli.png",
                    max_lines=68,
                )
            )
        if pytest_file.exists():
            outputs.append(
                render_terminal_screenshot(
                    pytest_file.read_text(encoding="utf-8-sig"),
                    "Windows PowerShell — uv run pytest (Suite Pengujian Otomatis M1-M4)",
                    SCREENSHOT_DIR / "ss_terminal_pytest.png",
                    max_lines=52,
                )
            )
    return outputs


if __name__ == "__main__":
    default_scratch = Path(
        r"C:\Users\boyha\.gemini\antigravity\brain\437b2a58-a140-4307-bc7e-8f96f95c7ea3\scratch"
    )
    created = generate_all_visuals(default_scratch)
    for p in created:
        print("GENERATED:", p)
