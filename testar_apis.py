"""
Teste rápido das APIs em nuvem (rodar ANTES do experimento oficial).
=====================================================================
Faz 1 chamada por LLM com uma tarefa de debug e mostra se a resposta veio
completa. Não grava nada em results/results.json. Custo: menos de US$ 0,01.

Uso:
    export OPENROUTER_API_KEY="sk-or-..."
    python testar_apis.py
"""

import json
import sys

import run_experiment as r

if r.openrouter_client is None:
    sys.exit("OPENROUTER_API_KEY não definida. Rode: export OPENROUTER_API_KEY=\"sk-or-...\"")

task = next(t for t in json.loads(r.TASKS_FILE.read_text()) if t["id"] == "debug_01")
prompt = r.PROMPTS[task["category"]].format(code=task["code"])

problemas = 0
for model, cfg in r.MODELS.items():
    if cfg["type"] != "openrouter":
        continue
    print(f"{model} ... ", end="", flush=True)
    try:
        resp = r.openrouter_client.chat.completions.create(
            model=model,
            max_tokens=r.MAX_TOKENS,
            temperature=r.TEMPERATURE,
            messages=[{"role": "user", "content": prompt}],
            extra_body=cfg.get("extra_body"),
        )
    except Exception as e:
        problemas += 1
        print(f"ERRO: {e}")
        continue
    text = resp.choices[0].message.content or ""
    finish = resp.choices[0].finish_reason
    details = getattr(resp.usage, "completion_tokens_details", None)
    reasoning = (getattr(details, "reasoning_tokens", 0) or 0) if details else 0
    passed = r.run_verification(task, r.extract_code(text))
    aviso = ""
    if not text:
        aviso = "  <-- RESPOSTA VAZIA"
    elif finish == "length":
        aviso = "  <-- CORTADA pelo limite de tokens"
    elif reasoning and cfg.get("extra_body"):
        aviso = "  <-- RACIOCÍNIO DEVERIA ESTAR DESLIGADO"
    if aviso:
        problemas += 1
    print(f"{'PASS' if passed else 'FAIL'} | {resp.usage.completion_tokens} tokens ({reasoning} de raciocínio) | fim: {finish}{aviso}")

print("\nTudo certo, pode rodar o experimento." if problemas == 0
      else f"\n{problemas} modelo(s) com problema — veja acima antes de rodar o experimento.")
