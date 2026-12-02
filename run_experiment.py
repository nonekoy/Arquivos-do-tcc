"""
Experimento comparativo SLM vs LLM — TCC FACAPE 2026
Executa 30 tarefas Python em 8 modelos, 3 repetições cada.
Total: 720 execuções.

Requisitos: pip install anthropic openai ollama
Configurar: ANTHROPIC_API_KEY e OPENROUTER_API_KEY nas variáveis de ambiente.
"""

import ast
import json
import time
import re
import os
import subprocess
import sys
import tempfile
import traceback
import warnings
from datetime import datetime, timezone
from pathlib import Path

import anthropic
import ollama
from openai import OpenAI

# ── Configuração ───────────────────────────────────────────────────────────────

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

MODELS = {
    # SLMs locais via Ollama
    "qwen2.5:7b":   {"type": "ollama"},
    "llama3.1:8b":  {"type": "ollama"},
    "mistral:7b":   {"type": "ollama"},
    "phi3:mini":    {"type": "ollama"},
    # LLMs em nuvem
    "anthropic/claude-sonnet-5.5": {"type": "openrouter"},
    "openai/gpt-4o":              {"type": "openrouter"},
    # Raciocínio desligado: no 2.5 Pro ele consumia o limite de tokens e cortava as respostas
    "google/gemini-2.5-flash":    {"type": "openrouter", "extra_body": {"reasoning": {"enabled": False}}},
    "deepseek/deepseek-chat":     {"type": "openrouter"},
}

REPETITIONS = 3
TEMPERATURE = 0.0
MAX_TOKENS = 8192
VERIFY_TIMEOUT = 10  # segundos para executar o código gerado + verificação
VERIFY_OK_MARKER = "__VERIFICACAO_OK__"
TASKS_FILE = Path(__file__).parent / "tasks.json"
RESULTS_FILE = Path(__file__).parent / "results" / "results.json"

# ── Prompts por categoria ──────────────────────────────────────────────────────

PROMPTS = {
    "refactoring": (
        "Refatore o código Python abaixo, melhorando sua estrutura, legibilidade "
        "e aderência às boas práticas (PEP 8, nomes claros, sem duplicação). "
        "Mantenha o comportamento original e os mesmos nomes e parâmetros das "
        "funções e classes públicas (eles serão usados para testar o código).\n\nCódigo:\n```python\n{code}\n```\n\n"
        "Forneça apenas o código refatorado em um bloco ```python."
    ),
    "unit_tests": (
        "Escreva testes unitários completos em Python usando pytest para o código abaixo. "
        "Cubra casos normais, casos de borda e tratamento de erros.\n\n"
        "Código:\n```python\n{code}\n```\n\n"
        "Forneça apenas os testes em um bloco ```python."
    ),
    "debug": (
        "O código Python abaixo contém um ou mais bugs. "
        "Identifique o(s) problema(s) e forneça a versão corrigida.\n\n"
        "Código:\n```python\n{code}\n```\n\n"
        "Forneça apenas o código corrigido em um bloco ```python, "
        "seguido de uma linha de comentário explicando o bug."
    ),
}

# ── Clientes ───────────────────────────────────────────────────────────────────

anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
    timeout=180,      # o padrão (10 min x 3 tentativas) travava o script por horas em quedas de rede
    max_retries=2,
) if OPENROUTER_API_KEY else None

# ── Funções de chamada por tipo ────────────────────────────────────────────────

def call_ollama(model: str, prompt: str) -> dict:
    start = time.perf_counter()
    response = ollama.generate(
        model=model,
        prompt=prompt,
        options={"temperature": TEMPERATURE, "num_predict": MAX_TOKENS},
    )
    latency = time.perf_counter() - start
    return {
        "text": response["response"],
        "prompt_tokens": response.get("prompt_eval_count", 0),
        "completion_tokens": response.get("eval_count", 0),
        "latency": round(latency, 3),
    }


def call_anthropic(model: str, prompt: str) -> dict:
    start = time.perf_counter()
    msg = anthropic_client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
        messages=[{"role": "user", "content": prompt}],
    )
    latency = time.perf_counter() - start
    return {
        "text": msg.content[0].text,
        "prompt_tokens": msg.usage.input_tokens,
        "completion_tokens": msg.usage.output_tokens,
        "latency": round(latency, 3),
    }


def call_openrouter(model: str, prompt: str) -> dict:
    start = time.perf_counter()
    resp = openrouter_client.chat.completions.create(
        model=model,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
        messages=[{"role": "user", "content": prompt}],
        extra_body=MODELS[model].get("extra_body"),
    )
    latency = time.perf_counter() - start
    return {
        "text": resp.choices[0].message.content or "",
        "prompt_tokens": resp.usage.prompt_tokens,
        "completion_tokens": resp.usage.completion_tokens,
        "latency": round(latency, 3),
    }


def call_model(model: str, prompt: str) -> dict:
    cfg = MODELS[model]
    if cfg["type"] == "ollama":
        return call_ollama(model, prompt)
    elif cfg["type"] == "anthropic":
        return call_anthropic(model, prompt)
    else:
        return call_openrouter(model, prompt)

# ── Extração de código ─────────────────────────────────────────────────────────

def extract_code(text: str) -> str:
    """Extrai o primeiro bloco ```python``` da resposta."""
    match = re.search(r"```python\s*(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # fallback: tenta extrair bloco ``` genérico
    match = re.search(r"```\s*(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()

# ── Avaliação pass/fail ────────────────────────────────────────────────────────

def run_verification(task: dict, generated_code: str) -> bool:
    """
    Executa o código gerado + os testes de verificação da tarefa em um processo
    separado, com tempo limite (evita que loops infinitos travem o experimento).
    Retorna True se passar, False caso contrário (inclusive por timeout).
    """
    full_code = generated_code + "\n\n" + task["verification"]
    runner = (
        "import sys\n"
        "exec(compile(sys.stdin.read(), '<generated>', 'exec'), {})\n"
        f"print({VERIFY_OK_MARKER!r})\n"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", runner],
            input=full_code,
            capture_output=True,
            text=True,
            timeout=VERIFY_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0 and VERIFY_OK_MARKER in proc.stdout

def _prepare_test_module(tests_code: str, code_under_test: str) -> str:
    """
    Monta o arquivo de teste: testes gerados + código sob teste no final.
    Imports do módulo testado (ex.: `from utils import slugify`, inclusive em
    várias linhas com parênteses) são removidos, pois o nome do módulo é inventado
    pelo modelo; as funções já estão no arquivo.
    O código sob teste vem por último para prevalecer sobre cópias feitas pelo modelo.
    """
    known = set(sys.stdlib_module_names) | {"pytest", "_pytest"}
    lines = tests_code.splitlines()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(tests_code)
    except SyntaxError:
        tree = None  # código inválido: vai falhar no pytest de qualquer forma
    replacements = {}  # linha inicial (0-based) -> (linha final, texto substituto)
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                # import relativo (`from .utils import x`) é sempre do módulo testado
                modules = [node.module or ""] if node.level == 0 else ["."]
            elif isinstance(node, ast.Import):
                modules = [a.name for a in node.names]
            else:
                continue
            if all(m.split(".")[0] in known for m in modules):
                continue
            indent = " " * node.col_offset
            if isinstance(node, ast.Import):
                # `import utils` -> utils.func passa a apontar para este arquivo
                text = "\n".join(f"{indent}{(a.asname or a.name).split('.')[0]} = sys.modules[__name__]"
                                  for a in node.names)
            else:
                text = f"{indent}pass"
            replacements[node.lineno - 1] = (node.end_lineno - 1, text)
    out = []
    k = 0
    while k < len(lines):
        if k in replacements:
            end, text = replacements[k]
            out.append(text)
            k = end + 1
        else:
            out.append(lines[k])
            k += 1
    return "import sys\n" + "\n".join(out) + "\n\n# ── código sob teste ──\n" + code_under_test


def _run_pytest(test_module: str) -> int:
    """Roda o pytest em um diretório temporário. Retorna o código de saída (-1 em timeout)."""
    with tempfile.TemporaryDirectory() as tmp:
        test_file = Path(tmp) / "test_generated.py"
        test_file.write_text(test_module, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", test_file.name],
                cwd=tmp,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=VERIFY_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return -1
    return proc.returncode


def run_unit_test_verification(task: dict, generated_tests: str) -> dict:
    """
    Avalia os testes gerados pelo modelo:
      1. devem passar no código original (pytest sai com 0; sem testes = falha);
      2. devem falhar em cada versão com bug (mutante) da tarefa.
    passed = original ok e todos os mutantes detectados.
    """
    original_ok = _run_pytest(_prepare_test_module(generated_tests, task["code"])) == 0
    killed = 0
    if original_ok:
        for mutant in task["mutants"]:
            if _run_pytest(_prepare_test_module(generated_tests, mutant)) != 0:
                killed += 1
    return {
        "passed": original_ok and killed == len(task["mutants"]),
        "tests_pass_original": original_ok,
        "mutants_killed": killed,
        "mutants_total": len(task["mutants"]),
    }

# ── Persistência incremental ───────────────────────────────────────────────────

def load_results() -> list:
    if RESULTS_FILE.exists():
        with open(RESULTS_FILE) as f:
            return json.load(f)
    return []


def save_results(results: list):
    RESULTS_FILE.parent.mkdir(exist_ok=True)
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def already_done(results: list, model: str, task_id: str, repetition: int) -> bool:
    return any(
        r["model"] == model and r["task_id"] == task_id and r["repetition"] == repetition
        for r in results
    )

# ── Loop principal ─────────────────────────────────────────────────────────────

def main():
    tasks = json.loads(TASKS_FILE.read_text())
    results = load_results()

    total = len(MODELS) * len(tasks) * REPETITIONS
    done = len(results)
    print(f"Experimento iniciado — {total} execuções no total, {done} já concluídas.\n")

    for model in MODELS:
        if MODELS[model]["type"] == "openrouter" and openrouter_client is None:
            print(f"Pulando {model}: OPENROUTER_API_KEY não definida.")
            continue
        pending = any(not already_done(results, model, t["id"], rep)
                      for t in tasks for rep in range(1, REPETITIONS + 1))
        if pending and MODELS[model]["type"] == "ollama":
            # Aquecimento (não registrado): carrega o modelo na GPU para que o tempo
            # de carregamento não entre na latência da primeira execução.
            print(f"Carregando {model} na memória...")
            ollama.generate(model=model, prompt="ok", options={"num_predict": 1})
        for task in tasks:
            for rep in range(1, REPETITIONS + 1):
                if already_done(results, model, task["id"], rep):
                    continue

                prompt = PROMPTS[task["category"]].format(code=task["code"])
                print(f"[{len(results)+1}/{total}] {model} | {task['id']} | rep {rep} ... ", end="", flush=True)

                try:
                    resp = call_model(model, prompt)
                    code = extract_code(resp["text"])
                    extra = {}
                    if task["category"] == "unit_tests":
                        extra = run_unit_test_verification(task, code)
                        passed = extra.pop("passed")
                    else:
                        passed = run_verification(task, code)

                    record = {
                        "model": model,
                        "task_id": task["id"],
                        "category": task["category"],
                        "difficulty": task["difficulty"],
                        "repetition": rep,
                        "prompt_tokens": resp["prompt_tokens"],
                        "completion_tokens": resp["completion_tokens"],
                        "latency_seconds": resp["latency"],
                        "passed": passed,
                        "response": resp["text"],
                        "extracted_code": code,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        **extra,
                    }
                    print(f"{'PASS' if passed else 'FAIL'} | {resp['latency']}s | {resp['completion_tokens']} tokens")

                except Exception as e:
                    # Erros de API/rede não são salvos, para serem refeitos na próxima execução
                    # em vez de contarem como falha do modelo.
                    print(f"ERRO (não salvo, será refeito): {e}")
                    continue

                results.append(record)
                save_results(results)

    print(f"\nExperimento concluído. Resultados em: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
