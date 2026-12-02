"""
Passo 2 — Avaliação Qualitativa
================================
Roda DEPOIS do run_experiment.py.

Abre cada resposta do modelo e pede que você pontue 4 dimensões (0-4).
Salva as notas em results/qualitative_scores.json.

Uso:
    python score_qualitative.py

Para retomar de onde parou, basta rodar novamente — pula respostas já avaliadas.
"""

import json
from pathlib import Path

RESULTS_FILE = Path(__file__).parent / "results" / "results.json"
SCORES_FILE  = Path(__file__).parent / "results" / "qualitative_scores.json"

RUBRIC = {
    "correctness":    ("Corretude lógica",    "O código resolve o problema além de compilar?"),
    "readability":    ("Legibilidade",         "Nomenclatura clara, indentação, sem código morto?"),
    "best_practices": ("Boas práticas",        "PEP 8, funções coesas, sem code smells?"),
    "maintainability":("Manutenibilidade",     "Código modular, baixo acoplamento, complexidade baixa?"),
}

WEIGHTS = {"correctness": 0.30, "readability": 0.25, "best_practices": 0.25, "maintainability": 0.20}

def load_scores():
    if SCORES_FILE.exists():
        return json.loads(SCORES_FILE.read_text())
    return {}

def save_scores(scores):
    SCORES_FILE.parent.mkdir(exist_ok=True)
    SCORES_FILE.write_text(json.dumps(scores, indent=2, ensure_ascii=False))

def key(r):
    return f"{r['model']}|{r['task_id']}|{r['repetition']}"

def weighted_score(scores):
    return round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 2)

def main():
    results = json.loads(RESULTS_FILE.read_text())
    scores  = load_scores()

    total   = len(results)
    pending = [r for r in results if key(r) not in scores]

    print(f"\n{len(scores)}/{total} avaliações concluídas. {len(pending)} pendentes.\n")
    print("Escala: 0=ausente  1=insuficiente  2=regular  3=bom  4=excelente\n")
    print("Digite 'q' a qualquer momento para salvar e sair.\n")

    for r in pending:
        print("=" * 70)
        print(f"Modelo   : {r['model']}")
        print(f"Tarefa   : {r['task_id']}  |  Categoria: {r['category']}  |  Dif: {r['difficulty']}")
        print(f"Rep      : {r['repetition']}  |  Pass@1: {'✓' if r['passed'] else '✗'}  |  Latência: {r['latency_seconds']}s")
        print("-" * 70)
        print("CÓDIGO GERADO:")
        print(r["extracted_code"] or "(sem código extraído)")
        print("=" * 70)

        entry = {}
        for dim, (label, question) in RUBRIC.items():
            while True:
                raw = input(f"  {label} — {question}\n  Nota (0-4): ").strip()
                if raw.lower() == 'q':
                    save_scores(scores)
                    print(f"\nSalvo. {len(scores)}/{total} avaliações concluídas.")
                    return
                if raw in {"0","1","2","3","4"}:
                    entry[dim] = int(raw)
                    break
                print("  Digite um número entre 0 e 4.")

        entry["weighted"] = weighted_score(entry)
        scores[key(r)] = entry
        save_scores(scores)
        print(f"  → Nota ponderada: {entry['weighted']}/4.0\n")

    print(f"\nAvaliação qualitativa concluída! {len(scores)} registros em {SCORES_FILE}")

if __name__ == "__main__":
    main()
