"""
Passo 3 — Análise dos Resultados
==================================
Roda DEPOIS de score_qualitative.py.

Lê results/results.json + results/qualitative_scores.json e gera:
  - Tabela de pass@1 por modelo e categoria
  - Tabela de latência média por modelo
  - Tabela de tokens médios por modelo
  - Tabela de pontuação qualitativa por modelo
  - Teste Mann-Whitney U (SLMs vs LLMs) para cada métrica
  - Arquivo results/analysis.json com todos os dados

Uso:
    python analyze.py
"""

import json
from pathlib import Path
from collections import defaultdict
from statistics import median
from scipy import stats

from run_experiment import MODELS

RESULTS_FILE = Path(__file__).parent / "results" / "results.json"
SCORES_FILE  = Path(__file__).parent / "results" / "qualitative_scores.json"
OUTPUT_FILE  = Path(__file__).parent / "results" / "analysis.json"

# Grupos derivados de run_experiment.MODELS (fonte única dos nomes dos modelos)
SLMS = {m for m, cfg in MODELS.items() if cfg["type"] == "ollama"}
LLMS = {m for m, cfg in MODELS.items() if cfg["type"] != "ollama"}

CATEGORIES = ["refactoring", "unit_tests", "debug"]

def key(r):
    return f"{r['model']}|{r['task_id']}|{r['repetition']}"

def fmt(v, decimals=2):
    return round(float(v), decimals)

def mannwhitney(a, b, label):
    stat, p = stats.mannwhitneyu(a, b, alternative='two-sided')
    sig = "✓ significativo" if p < 0.05 else "✗ não significativo"
    return {"metric": label, "U": fmt(stat), "p_value": float(p),
            "p_text": "< 0.0001" if p < 0.0001 else f"= {p:.4f}",
            "alpha": 0.05, "result": sig}

def main():
    results = json.loads(RESULTS_FILE.read_text())
    scores  = json.loads(SCORES_FILE.read_text()) if SCORES_FILE.exists() else {}

    # ── Agrega por modelo ──────────────────────────────────────────────────────
    by_model = defaultdict(lambda: defaultdict(list))

    unknown = {r["model"] for r in results} - SLMS - LLMS
    if unknown:
        print(f"AVISO: modelos em results.json fora de MODELS (ignorados no Mann-Whitney): {sorted(unknown)}")

    for r in results:
        m = r["model"]
        cat = r["category"]
        by_model[m]["pass"].append(int(r["passed"]))
        by_model[m]["latency"].append(r["latency_seconds"])
        by_model[m]["tokens"].append(r["completion_tokens"])
        by_model[m][f"pass_{cat}"].append(int(r["passed"]))

        q = scores.get(key(r))
        if q:
            by_model[m]["qualitative"].append(q["weighted"])

    # ── Tabelas ────────────────────────────────────────────────────────────────
    table_pass   = {}
    table_lat    = {}
    table_tokens = {}
    table_qual   = {}

    for m, data in by_model.items():
        table_pass[m] = {
            "overall":      fmt(sum(data["pass"]) / len(data["pass"]) * 100),
            "refactoring":  fmt(sum(data.get("pass_refactoring", [0])) / max(len(data.get("pass_refactoring",[1])),1) * 100),
            "unit_tests":   fmt(sum(data.get("pass_unit_tests",  [0])) / max(len(data.get("pass_unit_tests", [1])),1) * 100),
            "debug":        fmt(sum(data.get("pass_debug",       [0])) / max(len(data.get("pass_debug",      [1])),1) * 100),
        }
        # Mediana: robusta a latências infladas por instabilidade de rede/servidor
        table_lat[m]    = {"median_s": fmt(median(data["latency"])),
                           "mean_s": fmt(sum(data["latency"]) / len(data["latency"])),
                           "min_s":  fmt(min(data["latency"])),
                           "max_s":  fmt(max(data["latency"]))}
        table_tokens[m] = {"mean":   fmt(sum(data["tokens"]) / len(data["tokens"]), 0),
                           "total":  sum(data["tokens"])}
        if data["qualitative"]:
            table_qual[m] = fmt(sum(data["qualitative"]) / len(data["qualitative"]))

    # ── Mann-Whitney U ─────────────────────────────────────────────────────────
    def collect(group, metric):
        vals = []
        for m in group:
            if m in by_model:
                vals.extend(by_model[m][metric])
        return vals

    slm_pass   = collect(SLMS, "pass")
    llm_pass   = collect(LLMS, "pass")
    slm_lat    = collect(SLMS, "latency")
    llm_lat    = collect(LLMS, "latency")
    slm_qual   = collect(SLMS, "qualitative")
    llm_qual   = collect(LLMS, "qualitative")

    mw_tests = []
    if slm_pass and llm_pass:
        mw_tests.append(mannwhitney(slm_pass, llm_pass, "pass@1 (SLM vs LLM)"))
    if slm_lat and llm_lat:
        mw_tests.append(mannwhitney(slm_lat, llm_lat, "latência (SLM vs LLM)"))
    if slm_qual and llm_qual:
        mw_tests.append(mannwhitney(slm_qual, llm_qual, "pontuação qualitativa (SLM vs LLM)"))

    # ── Saída ──────────────────────────────────────────────────────────────────
    analysis = {
        "pass_at_1_percent":     table_pass,
        "latency_seconds":       table_lat,
        "completion_tokens":     table_tokens,
        "qualitative_score_0_4": table_qual,
        "mann_whitney_u":        mw_tests,
    }

    OUTPUT_FILE.write_text(json.dumps(analysis, indent=2, ensure_ascii=False))

    # ── Impressão resumida ─────────────────────────────────────────────────────
    print("\n=== PASS@1 (%) ===")
    print(f"{'Modelo':<35} {'Geral':>7} {'Refator':>8} {'Testes':>8} {'Debug':>8}")
    print("-" * 70)
    for m, v in table_pass.items():
        tag = "[SLM]" if m in SLMS else "[LLM]"
        print(f"{tag} {m:<30} {v['overall']:>7} {v['refactoring']:>8} {v['unit_tests']:>8} {v['debug']:>8}")

    print("\n=== LATÊNCIA (s) ===")
    print(f"{'Modelo':<41} {'Mediana':>8} {'Média':>8} {'Máx':>8}")
    for m, v in table_lat.items():
        tag = "[SLM]" if m in SLMS else "[LLM]"
        print(f"{tag} {m:<35} {v['median_s']:>8} {v['mean_s']:>8} {v['max_s']:>8}")

    print("\n=== TOKENS MÉDIOS (saída) ===")
    for m, v in table_tokens.items():
        tag = "[SLM]" if m in SLMS else "[LLM]"
        print(f"{tag} {m:<35} {v['mean']:>8} tokens/exec")

    if table_qual:
        print("\n=== PONTUAÇÃO QUALITATIVA (0–4) ===")
        for m, v in table_qual.items():
            tag = "[SLM]" if m in SLMS else "[LLM]"
            print(f"{tag} {m:<35} {v:>8}")

    print("\n=== MANN-WHITNEY U ===")
    for t in mw_tests:
        print(f"  {t['metric']}: U={t['U']}  p {t['p_text']}  → {t['result']}")

    print(f"\nAnálise completa salva em: {OUTPUT_FILE}\n")

if __name__ == "__main__":
    main()
