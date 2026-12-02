# Experimento — SLM vs LLM em Tarefas de Programação

Este repositório contém o experimento do TCC de Vinicius de Carvalho Pereira (FACAPE, 2026).

**Objetivo:** comparar Small Language Models (SLMs) locais com Large Language Models (LLMs) em nuvem em 30 tarefas práticas de programação Python, coletando latência, consumo de tokens e taxa de sucesso (pass@1).

---

## Estrutura

```
experimento/
├── README.md                  # este arquivo
├── tasks.json                 # 30 tarefas Python (refatoração, testes, debug)
├── run_experiment.py          # passo 1 — coleta automática de dados
├── score_qualitative.py       # passo 2 — avaliação qualitativa manual
├── analyze.py                 # passo 3 — análise estatística e tabelas
├── requirements.txt           # dependências Python
└── results/
    ├── results.json           # gerado pelo passo 1
    ├── qualitative_scores.json# gerado pelo passo 2
    └── analysis.json          # gerado pelo passo 3
```

## Fluxo completo do experimento

```
Passo 1: python run_experiment.py
         → 720 execuções automáticas
         → results/results.json

Passo 2: python score_qualitative.py
         → você lê cada resposta e dá notas (0–4) em 4 dimensões
         → results/qualitative_scores.json

Passo 3: python analyze.py
         → gera tabelas de pass@1, latência, tokens, qualidade
         → aplica teste Mann-Whitney U (SLMs vs LLMs)
         → results/analysis.json + imprime resumo no terminal
```

---

## Modelos testados

| Categoria | Modelo | Execução |
|-----------|--------|----------|
| SLM local | qwen2.5:7b | Ollama (local) |
| SLM local | llama3.1:8b | Ollama (local) |
| SLM local | mistral:7b | Ollama (local) |
| SLM local | phi3:mini | Ollama (local) |
| LLM nuvem | anthropic/claude-sonnet-5.5 | OpenRouter |
| LLM nuvem | openai/gpt-4o | OpenRouter |
| LLM nuvem | google/gemini-2.5-flash (sem raciocínio) | OpenRouter |
| LLM nuvem | deepseek/deepseek-chat | OpenRouter |

**Total:** 8 modelos × 30 tarefas × 3 repetições = **720 execuções**

---

## Pré-requisitos de hardware

- GPU AMD RX 7600 XT (16 GB VRAM) com ROCm instalado
- 16 GB RAM
- Conexão com internet (para APIs em nuvem)

---

## Instalação passo a passo

### 1. Python e dependências

```bash
pip install -r requirements.txt
```

### 2. Ollama com ROCm (para os SLMs locais)

```bash
# Instalar Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Verificar se reconhece a GPU AMD
ollama run phi3:mini "olá"
```

Se a GPU não for reconhecida automaticamente, defina a variável de ambiente antes de iniciar o Ollama:

```bash
export HSA_OVERRIDE_GFX_VERSION=11.0.0   # RX 7600 XT
ollama serve &
```

### 3. Baixar os 4 modelos SLM

Execute um de cada vez e aguarde o download completo:

```bash
ollama pull qwen2.5:7b
ollama pull llama3.1:8b
ollama pull mistral:7b
ollama pull phi3:mini
```

### 4. Configurar chaves de API

Todos os LLMs em nuvem (Claude, GPT-4o, Gemini, DeepSeek) são acessados pelo OpenRouter, então só é necessária uma chave. Exporte-a no terminal onde vai rodar o script:

```bash
export OPENROUTER_API_KEY="sk-or-..."      # chave do OpenRouter (Claude, GPT-4o, Gemini, DeepSeek)
```

Para obter a chave: https://openrouter.ai/keys (é preciso adicionar crédito em Credits).

---

## Executando o experimento

```bash
python run_experiment.py
```

O script imprime o progresso em tempo real:

```
[1/720] qwen2.5:7b | refactor_01 | rep 1 ... PASS | 3.2s | 185 tokens
[2/720] qwen2.5:7b | refactor_01 | rep 2 ... PASS | 3.1s | 190 tokens
...
```

**Importante:** se o script for interrompido (queda de luz, erro de rede, etc.), basta rodar novamente — ele detecta automaticamente quais execuções já foram salvas e continua de onde parou.

---

## Resultado gerado

Ao final (ou a qualquer ponto durante a execução), `results/results.json` contém:

```json
[
  {
    "model": "qwen2.5:7b",
    "task_id": "refactor_01",
    "category": "refactoring",
    "difficulty": "easy",
    "repetition": 1,
    "prompt_tokens": 120,
    "completion_tokens": 185,
    "latency_seconds": 3.2,
    "passed": true,
    "response": "texto completo da resposta do modelo",
    "extracted_code": "código Python extraído da resposta",
    "timestamp": "2026-10-15T14:00:00"
  }
]
```

---

## Como cada tarefa é verificada (pass@1)

Todo código gerado é executado em um processo separado, com tempo limite de 10 s (`VERIFY_TIMEOUT`). Timeout conta como falha.

| Categoria | Critério de aprovação |
|-----------|-----------------------|
| Refatoração | O código refatorado passa nos asserts de `verification` (comportamento preservado). |
| Debug | O código corrigido passa nos asserts de `verification`. |
| Testes unitários | Os testes gerados rodam no **pytest** e (1) passam no código original **e** (2) falham em cada uma das 2 versões com bug (`mutants` em `tasks.json`). |

Na categoria de testes unitários, os imports do módulo testado (ex.: `from utils import ...`) são removidos automaticamente, e o código sob teste é inserido no mesmo arquivo. Cada mutante altera uma única regra do código original (ex.: remove a verificação de saldo insuficiente). Os registros dessa categoria trazem também `tests_pass_original`, `mutants_killed` e `mutants_total`.

Erros de API ou de rede **não** são gravados: a execução é refeita na próxima vez que o script rodar.

---

## Parâmetros fixados (não alterar)

| Parâmetro | Valor | Motivo |
|-----------|-------|--------|
| `temperature` | 0.0 | Elimina variância estocástica |
| `max_tokens` | 8192 | Limite uniforme entre modelos (2048 cortava as respostas do Claude e do Gemini 2.5 Pro; nenhum outro modelo chegou a 2048) |
| Repetições | 3 | Estabilidade de métricas |
| `VERIFY_TIMEOUT` | 10 s | Evita que código gerado com loop infinito trave o experimento |

Esses parâmetros estão definidos no início de `run_experiment.py` e foram fixados conforme a metodologia do TCC.

---

## Estimativa de tempo e custo

| Grupo | Execuções | Tempo estimado | Custo estimado |
|-------|-----------|----------------|----------------|
| SLMs locais | 360 | ~1h–1h30 | R$ 0,00 |
| Claude + GPT-4o + Gemini + DeepSeek (OpenRouter) | 360 | ~1h | ~US$ 2–6 |
| **Total** | **720** | **~2h–2h30** | **~US$ 2–6** |

Tempos locais medidos em piloto na RX 7600 XT (qwen2.5:7b ≈ 12 s/execução, phi3:mini ≈ 7 s/execução).

---

## Dúvidas frequentes

**O Ollama não está rodando?**
```bash
ollama serve &
```

**Erro de autenticação na API?**
Verifique se as variáveis de ambiente estão exportadas na mesma sessão do terminal.

**Como verificar se a GPU está sendo usada pelo Ollama?**
```bash
watch -n1 rocm-smi
```

**Posso rodar só os SLMs primeiro?**
Sim. Comente os modelos LLM no dicionário `MODELS` em `run_experiment.py` e rode. Depois descomente e rode novamente — o script continuará de onde parou.
