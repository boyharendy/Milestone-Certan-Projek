"""Skrip evaluasi, benchmark IR (Precision@K, Recall@K, MRR, MAP), dan studi ablasi Milestone 3."""

import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
import matplotlib.pyplot as plt

from src.knowledge_base.evaluation import TEST_QUERY_SUITE, compute_ir_metrics
from src.knowledge_base.retriever import SearchMode, SemanticRetriever
from src.knowledge_base.vector_store import VectorStore


def _evaluate_suite(
    retriever: SemanticRetriever,
    *,
    threshold: float,
    top_k: int,
    mode: SearchMode,
    verbose: bool = False,
) -> Dict[str, Any]:
    """Mengeksekusi seluruh suite kueri untuk satu kombinasi mode & threshold."""
    results: List[Dict[str, Any]] = []
    in_domain_scores: List[float] = []
    ood_scores: List[float] = []
    latencies: List[float] = []
    correct_predictions = 0

    for item in TEST_QUERY_SUITE:
        qid = item["id"]
        category = item["category"]
        query_text = item["query"]
        expected = item["expected_status"]

        started = time.perf_counter()
        res = retriever.retrieve(
            query=query_text, top_k=top_k, min_threshold=threshold, mode=mode
        )
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        latencies.append(elapsed_ms)

        top_score = res.top_score
        actual = res.status.value
        is_correct = actual == expected
        if is_correct:
            correct_predictions += 1

        if category == "Out-of-Domain":
            ood_scores.append(top_score)
        else:
            in_domain_scores.append(top_score)

        retrieved_files = [it.source_file for it in res.items]
        expected_docs = item.get("expected_target_docs", [])
        top_source = (
            f"{res.items[0].source_file} (p.{res.items[0].page_number})"
            if res.items
            else "None"
        )

        if category == "Out-of-Domain":
            is_top1_rel = actual == expected
            is_topk_rel = actual == expected
        else:
            top_file = res.items[0].source_file if res.items else ""
            is_top1_rel = any(exp.lower() in top_file.lower() for exp in expected_docs)
            is_topk_rel = any(
                any(exp.lower() in rf.lower() for exp in expected_docs)
                for rf in retrieved_files
            )

        if verbose:
            status_flag = "[PASS]" if is_correct else "[FAIL]"
            rel_flag = "GT-MATCH" if is_top1_rel else "GT-MISMATCH"
            print(
                f"{status_flag} {qid:<3} [{category:<13}] Sim: {top_score:.4f} | Latency: {elapsed_ms:6.2f}ms | {rel_flag}"
            )
            print(f'       Kueri : "{query_text}"')
            if res.items:
                print(f"       TopDoc: {top_source}")
            elif res.rejection_reason:
                print(f"       Alasan: {res.rejection_reason}")
            print("-" * 75)

        results.append(
            {
                "id": qid,
                "category": category,
                "query": query_text,
                "description": item["description"],
                "expected_status": expected,
                "actual_status": actual,
                "is_correct": is_correct,
                "expected_target_docs": expected_docs,
                "retrieved_files": retrieved_files,
                "is_top1_relevant": is_top1_rel,
                "is_topk_relevant": is_topk_rel,
                "top_similarity_score": round(top_score, 4),
                "latency_ms": round(elapsed_ms, 2),
                "top_source": top_source,
                "retrieved_sources": [
                    f"{it.source_file} (p.{it.page_number})" for it in res.items
                ],
                "rejection_reason": res.rejection_reason,
            }
        )

    ir_metrics = compute_ir_metrics(results, top_k=top_k)
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    avg_in_domain = sum(in_domain_scores) / len(in_domain_scores) if in_domain_scores else 0.0
    avg_ood = sum(ood_scores) / len(ood_scores) if ood_scores else 0.0
    accuracy = (correct_predictions / len(TEST_QUERY_SUITE)) * 100.0

    in_total = len(in_domain_scores)
    in_correct = sum(1 for r in results if r["category"] != "Out-of-Domain" and r["is_correct"])
    in_recall = (in_correct / in_total * 100.0) if in_total else 0.0

    ood_total = len(ood_scores)
    ood_correct = sum(1 for r in results if r["category"] == "Out-of-Domain" and r["is_correct"])
    ood_precision = (ood_correct / ood_total * 100.0) if ood_total else 0.0

    summary = {
        "mode": mode.value,
        "total_queries": len(TEST_QUERY_SUITE),
        "overall_status_accuracy_percent": round(accuracy, 2),
        "in_domain_recall_percent": round(in_recall, 2),
        "ood_rejection_precision_percent": round(ood_precision, 2),
        "precision_at_1": ir_metrics["precision_at_1"],
        "precision_at_k": ir_metrics["precision_at_k"],
        "recall_at_k": ir_metrics["recall_at_k"],
        "mrr": ir_metrics["mrr"],
        "map_score": ir_metrics["map_score"],
        "hit_rate_at_k": ir_metrics["hit_rate_at_k"],
        "similarity_threshold": threshold,
        "avg_in_domain_similarity": round(avg_in_domain, 4),
        "avg_ood_similarity": round(avg_ood, 4),
        "score_margin": round(avg_in_domain - avg_ood, 4),
        "avg_steady_state_latency_ms": round(avg_latency, 2),
    }
    return {"summary": summary, "query_details": results}


def run_mode_and_threshold_ablation(
    retriever: SemanticRetriever,
    *,
    top_k: int = 3,
    default_threshold: float = 0.50,
    thresholds: tuple[float, ...] = (0.35, 0.40, 0.45, 0.50, 0.55, 0.60),
) -> Dict[str, Any]:
    """Membandingkan mode SEMANTIC vs LEXICAL vs HYBRID serta kalibrasi ambang batas."""
    mode_comparison: List[Dict[str, Any]] = []
    for mode in (SearchMode.SEMANTIC, SearchMode.LEXICAL, SearchMode.HYBRID):
        eval_res = _evaluate_suite(
            retriever, threshold=default_threshold, top_k=top_k, mode=mode, verbose=False
        )
        mode_comparison.append(eval_res["summary"])

    threshold_sweep: List[Dict[str, Any]] = []
    for tau in thresholds:
        eval_res = _evaluate_suite(
            retriever, threshold=tau, top_k=top_k, mode=SearchMode.HYBRID, verbose=False
        )
        s = eval_res["summary"]
        threshold_sweep.append(
            {
                "threshold": tau,
                "overall_status_accuracy_percent": s["overall_status_accuracy_percent"],
                "in_domain_recall_percent": s["in_domain_recall_percent"],
                "ood_rejection_precision_percent": s["ood_rejection_precision_percent"],
                "precision_at_k": s["precision_at_k"],
                "recall_at_k": s["recall_at_k"],
                "mrr": s["mrr"],
            }
        )

    return {"mode_comparison": mode_comparison, "threshold_sweep": threshold_sweep}


def run_retrieval_benchmark(
    threshold: float = 0.50,
    top_k: int = 3,
    output_dir: str = "output",
    vector_store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """Menjalankan evaluasi temu balik semantik, metrik IR, dan studi ablasi lengkap."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print("=" * 75)
    print("BENCHMARK TEMU BALIK SEMANTIK, METRIK IR & ABLASI (MILESTONE 3)")
    print("=" * 75)
    print(f"Ambang Batas Similarity (Threshold): {threshold}")
    print(f"Top-K Dokumen                       : {top_k}")
    print(f"Total Kueri Uji                     : {len(TEST_QUERY_SUITE)}")
    print("=" * 75)

    store = vector_store or VectorStore()
    retriever = SemanticRetriever(vector_store=store, threshold=threshold)

    print("Menyiapkan model dan indeks BM25 korpus (warm-up)...")
    warmup_start = time.perf_counter()
    _ = retriever.retrieve(query="uji coba pemanasan model temu balik kebencanaan", top_k=1)
    cold_start_sec = time.perf_counter() - warmup_start
    print(f"[OK] Warm-up selesai ({cold_start_sec:.2f} detik).")
    print("=" * 75)

    primary = _evaluate_suite(
        retriever, threshold=threshold, top_k=top_k, mode=SearchMode.HYBRID, verbose=True
    )
    ablation = run_mode_and_threshold_ablation(
        retriever, top_k=top_k, default_threshold=threshold
    )

    summary = dict(primary["summary"])
    summary["cold_start_load_seconds"] = round(cold_start_sec, 2)

    # Hapus field sementara retrieved_files sebelum serialisasi JSON agar rapi
    clean_details = [
        {k: v for k, v in rec.items() if k != "retrieved_files"}
        for rec in primary["query_details"]
    ]

    report = {
        "metadata": {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            "vector_store": "ChromaDB (PersistentClient) + Okapi BM25",
            "collection": store.collection_name,
            "total_indexed_chunks": store.count(),
        },
        "summary": summary,
        "ablation": ablation,
        "query_details": clean_details,
    }

    json_path = out_path / "retrieval_benchmark.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Laporan JSON tersimpan di: {json_path}")

    fig_path = out_path / "retrieval_similarity.png"
    _generate_similarity_plot(clean_details, threshold, fig_path)
    print(f"[OK] Grafik similarity tersimpan di: {fig_path}")

    ablation_fig_path = out_path / "retrieval_ablation.png"
    _generate_ablation_plot(
        ablation["mode_comparison"], ablation["threshold_sweep"], ablation_fig_path
    )
    print(f"[OK] Grafik ablasi tersimpan di: {ablation_fig_path}")

    print("\n" + "=" * 75)
    print("RINGKASAN METRIK EVALUASI TEMU BALIK & IR")
    print("=" * 75)
    print(f"Total Dokumen di Database    : {store.count()} chunks")
    print(f"Akurasi Status (In/OOD)      : {summary['overall_status_accuracy_percent']:.2f}%")
    print(f"Precision@1 / Precision@{top_k}   : {summary['precision_at_1']:.4f} / {summary['precision_at_k']:.4f}")
    print(f"Recall@{top_k} / HitRate@{top_k}         : {summary['recall_at_k']:.4f} / {summary['hit_rate_at_k']:.4f}")
    print(f"MRR / MAP                    : {summary['mrr']:.4f} / {summary['map_score']:.4f}")
    print(f"In-Domain Recall             : {summary['in_domain_recall_percent']:.2f}%")
    print(f"OOD Rejection Precision      : {summary['ood_rejection_precision_percent']:.2f}%")
    print(f"Score Margin (In - OOD)      : {summary['score_margin']:.4f}")
    print(f"Cold-Start / Steady Latency  : {cold_start_sec:.2f}s / {summary['avg_steady_state_latency_ms']:.2f} ms")
    print("=" * 75)
    return report


def _generate_similarity_plot(
    results: List[Dict[str, Any]],
    threshold: float,
    output_image_path: Path,
) -> None:
    """Menghasilkan plot diagram batang skor similarity dengan garis ambang batas."""
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, ax = plt.subplots(figsize=(14, 6.5))

    query_labels = [r["id"] for r in results]
    scores = [r["top_similarity_score"] for r in results]
    categories = [r["category"] for r in results]

    color_map = {
        "Spesifik": "#1f77b4",
        "Parafrase": "#2ca02c",
        "Ambigu": "#ff7f0e",
        "Out-of-Domain": "#d62728",
    }
    bar_colors = [color_map.get(cat, "#7f7f7f") for cat in categories]

    bars = ax.bar(query_labels, scores, color=bar_colors, width=0.58, edgecolor="black", linewidth=0.8)
    for bar, score in zip(bars, scores):
        ax.annotate(
            f"{score:.2f}",
            xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )

    ax.axhline(y=threshold, color="crimson", linestyle="--", linewidth=2.0)
    ax.axhspan(0.0, threshold, color="red", alpha=0.08)
    ax.set_ylim(0.0, 1.05)
    ax.set_xlabel("ID Kueri Uji Bisnis (20 Kueri)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Hybrid Similarity Score (Top-1)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Distribusi Skor Temu Balik Kebencanaan vs Out-of-Domain (Milestone 3)\n"
        "Dense (MiniLM-L12-v2) + Full-Corpus Okapi BM25 | ChromaDB Persisten",
        fontsize=12,
        fontweight="bold",
        pad=15,
    )

    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    legend_elements = [
        Patch(facecolor="#1f77b4", edgecolor="black", label="In-Domain: Regulasi / Spesifik"),
        Patch(facecolor="#2ca02c", edgecolor="black", label="In-Domain: Parafrase / Bahasa Alami"),
        Patch(facecolor="#ff7f0e", edgecolor="black", label="In-Domain: Ambigu / Singkat"),
        Patch(facecolor="#d62728", edgecolor="black", label="Out-of-Domain (OOD Distractor)"),
        Line2D([0], [0], color="crimson", linestyle="--", linewidth=2.0, label=f"Ambang Batas (τ = {threshold:.2f})"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", frameon=True, fontsize=9)
    plt.tight_layout()
    fig.savefig(output_image_path, dpi=300)
    plt.close(fig)


def _generate_ablation_plot(
    mode_comparison: List[Dict[str, Any]],
    threshold_sweep: List[Dict[str, Any]],
    output_image_path: Path,
) -> None:
    """Menghasilkan grafik 2-panel perbandingan mode retrieval dan kurva kalibrasi threshold."""
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))

    modes = [m["mode"].upper() for m in mode_comparison]
    x = list(range(len(modes)))
    width = 0.24
    p_vals = [m["precision_at_k"] for m in mode_comparison]
    r_vals = [m["recall_at_k"] for m in mode_comparison]
    mrr_vals = [m["mrr"] for m in mode_comparison]

    b1 = ax1.bar([i - width for i in x], p_vals, width=width, label="Precision@K", color="#2a9d8f")
    b2 = ax1.bar(x, r_vals, width=width, label="Recall@K", color="#264653")
    b3 = ax1.bar([i + width for i in x], mrr_vals, width=width, label="MRR", color="#e9c46a")
    for bars in (b1, b2, b3):
        for bar in bars:
            ax1.annotate(
                f"{bar.get_height():.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )
    ax1.set_xticks(x)
    ax1.set_xticklabels(modes, fontweight="bold")
    ax1.set_ylim(0.0, 1.12)
    ax1.set_ylabel("Skor Metrik IR [0–1]", fontweight="bold")
    ax1.set_title("Perbandingan Mode: Semantic vs Lexical vs Hybrid", fontweight="bold")
    ax1.legend(loc="lower right", frameon=True)

    taus = [t["threshold"] for t in threshold_sweep]
    in_rec = [t["in_domain_recall_percent"] for t in threshold_sweep]
    ood_prec = [t["ood_rejection_precision_percent"] for t in threshold_sweep]
    ax2.plot(taus, in_rec, marker="o", linewidth=2.2, color="#2ca02c", label="In-Domain Recall (%)")
    ax2.plot(taus, ood_prec, marker="s", linewidth=2.2, color="#d62728", label="OOD Rejection Precision (%)")
    ax2.axvline(x=0.50, color="gray", linestyle="--", linewidth=1.4, label="Threshold Terpilih (0.50)")
    ax2.set_ylim(0.0, 108.0)
    ax2.set_xlabel("Ambang Batas Similarity (τ)", fontweight="bold")
    ax2.set_ylabel("Persentase (%)", fontweight="bold")
    ax2.set_title("Kurva Kalibrasi Threshold (Trade-off In-Domain vs OOD)", fontweight="bold")
    ax2.legend(loc="lower center", frameon=True)

    fig.tight_layout()
    fig.savefig(output_image_path, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    run_retrieval_benchmark()
