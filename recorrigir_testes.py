"""
Recorrige as execuções de testes unitários já salvas (sem chamar nenhuma API).
==============================================================================
Usado depois da correção na remoção de imports em várias linhas
(`from modulo import (\n a,\n b,\n)`), que gerava IndentationError e reprovava
testes válidos. Reavalia o `extracted_code` salvo de cada execução de
unit_tests com a verificação atual e atualiza results/results.json.

Rode SOMENTE com o run_experiment.py parado (os dois escrevem no mesmo arquivo).

Uso:
    python recorrigir_testes.py
"""

import json
import shutil
from collections import Counter

import run_experiment as r

tasks = {t["id"]: t for t in json.loads(r.TASKS_FILE.read_text())}
results = r.load_results()

backup = r.RESULTS_FILE.with_name("results_antes_recorrecao.json")
shutil.copy(r.RESULTS_FILE, backup)

mudou_para_pass = Counter()
mudou_para_fail = Counter()
total = Counter()
for rec in results:
    if rec["category"] != "unit_tests":
        continue
    total[rec["model"]] += 1
    novo = r.run_unit_test_verification(tasks[rec["task_id"]], rec["extracted_code"])
    passed = novo.pop("passed")
    if passed and not rec["passed"]:
        mudou_para_pass[rec["model"]] += 1
    elif rec["passed"] and not passed:
        mudou_para_fail[rec["model"]] += 1
    rec["passed"] = passed
    rec.update(novo)

r.save_results(results)

print(f"Backup do arquivo anterior: {backup}\n")
print(f"{'Modelo':32} {'execuções':>9} {'FAIL→PASS':>10} {'PASS→FAIL':>10}")
for m in total:
    print(f"{m:32} {total[m]:>9} {mudou_para_pass[m]:>10} {mudou_para_fail[m]:>10}")
