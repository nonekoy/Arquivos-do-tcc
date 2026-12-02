# Relatório do Experimento — SLM vs LLM em Tarefas de Programação

TCC de Vinicius de Carvalho Pereira (FACAPE, 2026).
Coleta realizada em 17/10/2026. Este arquivo registra os resultados, tudo o que aconteceu durante a coleta e as observações que devem entrar na metodologia e nas limitações.

---

## 1. Situação atual

| Etapa | Status |
|-------|--------|
| Passo 1 — `run_experiment.py` (coleta) | ✅ Concluído: 720/720 execuções, sem duplicatas, nenhuma resposta vazia |
| Passo 2 — `score_qualitative.py` (notas manuais) | ⏳ **Pendente**: 0/720 avaliações |
| Passo 3 — `analyze.py` (análise final) | ⏳ Rodar depois do passo 2. Os números abaixo já saem dele, só falta a parte qualitativa |

---

## 2. Configuração final do experimento

### Modelos

| Grupo | Modelo | Execução |
|-------|--------|----------|
| SLM | qwen2.5:7b | Ollama local (GPU RX 7600 XT, via Vulkan) |
| SLM | llama3.1:8b | Ollama local |
| SLM | mistral:7b | Ollama local |
| SLM | phi3:mini | Ollama local |
| LLM | anthropic/claude-sonnet-5.5 | OpenRouter |
| LLM | openai/gpt-4o | OpenRouter |
| LLM | deepseek/deepseek-chat | OpenRouter |
| LLM | google/gemini-2.5-flash (raciocínio desligado) | OpenRouter |

### Parâmetros

| Parâmetro | Valor |
|-----------|-------|
| `temperature` | 0.0 |
| `max_tokens` | 8192 (era 2048, ver seção 5) |
| Repetições | 3 por tarefa |
| Tarefas | 30 (10 refatoração, 10 testes unitários, 10 debug; 9 fáceis, 12 médias, 9 difíceis) |
| Tempo limite da verificação | 10 s por execução do código gerado |
| Tempo limite das chamadas de API | 180 s, com 2 novas tentativas |
| Total | 8 modelos × 30 tarefas × 3 repetições = 720 execuções |

### Critério de aprovação (pass@1)

| Categoria | Passa quando |
|-----------|--------------|
| Refatoração | O código refatorado passa nos asserts da tarefa (comportamento preservado, mesmos nomes de funções) |
| Debug | O código corrigido passa nos asserts da tarefa |
| Testes unitários | Os testes gerados rodam no **pytest**, passam no código original **e** falham nas 2 versões com bug ("mutantes") da tarefa. É uma forma simples de **teste de mutação** |

---

## 3. Resultados

### 3.1 pass@1 por modelo e categoria

| Modelo | Grupo | Geral | Refatoração | Testes unitários | Debug |
|--------|-------|------:|------------:|-----------------:|------:|
| claude-sonnet-5.5 | LLM | **91,1%** (82/90) | 100% | 73,3% | 100% |
| gpt-4o | LLM | 87,8% (79/90) | 100% | 63,3% | 100% |
| deepseek-chat | LLM | 82,2% (74/90) | 100% | 46,7% | 100% |
| gemini-2.5-flash | LLM | 71,1% (64/90) | 100% | 13,3% | 100% |
| qwen2.5:7b | SLM | 63,3% (57/90) | 70,0% | 30,0% | 90,0% |
| llama3.1:8b | SLM | 41,1% (37/90) | 20,0% | 20,0% | 83,3% |
| mistral:7b | SLM | 37,8% (34/90) | 46,7% | 10,0% | 56,7% |
| phi3:mini | SLM | 26,7% (24/90) | 10,0% | 0,0% | 70,0% |

**Por grupo:** SLMs 42,2% (152/360) × LLMs 83,1% (299/360).

### 3.2 pass@1 por dificuldade

| Modelo | Fácil (27) | Média (36) | Difícil (27) |
|--------|-----------:|-----------:|-------------:|
| claude-sonnet-5.5 | 88,9% | 91,7% | 92,6% |
| gpt-4o | 77,8% | 94,4% | 88,9% |
| deepseek-chat | 70,4% | 91,7% | 81,5% |
| gemini-2.5-flash | 66,7% | 66,7% | 81,5% |
| qwen2.5:7b | 66,7% | 66,7% | 55,6% |
| llama3.1:8b | 44,4% | 50,0% | 25,9% |
| mistral:7b | 37,0% | 33,3% | 44,4% |
| phi3:mini | 29,6% | 13,9% | 40,7% |

A dificuldade não está distribuída igual entre as categorias, então essa tabela mistura efeito de categoria e de dificuldade. Interprete com cuidado.

### 3.3 Detalhe dos testes unitários (teste de mutação)

| Modelo | Testes passam no código original (de 30) | Mutantes detectados (de 60) |
|--------|----------------------------------------:|----------------------------:|
| claude-sonnet-5.5 | 22 | 44 |
| gpt-4o | 19 | 38 |
| deepseek-chat | 15 | 29 |
| llama3.1:8b | 10 | 16 |
| qwen2.5:7b | 9 | 18 |
| gemini-2.5-flash | 4 | 8 |
| mistral:7b | 3 | 6 |
| phi3:mini | 0 | 0 |

A principal causa de falha em todos os modelos é escrever testes com **expectativa errada**, que falham até no código correto. Quando os testes passavam no original, quase sempre detectavam os 2 bugs.

### 3.4 Latência (segundos por execução)

| Modelo | Mediana | Média | Máx |
|--------|--------:|------:|----:|
| gpt-4o | 2,03 | 2,41 | 5,75 |
| gemini-2.5-flash | 2,43 | 5,60 | 31,47 |
| claude-sonnet-5.5 | 3,53 | 25,23* | 658,56* |
| phi3:mini | 4,46 | 6,24 | 26,17 |
| llama3.1:8b | 6,99 | 7,15 | 15,26 |
| deepseek-chat | 8,44 | 10,94 | 34,99 |
| qwen2.5:7b | 9,83 | 13,06 | 44,19 |
| mistral:7b | 12,82 | 13,75 | 28,60 |

\* A média e o máximo do Claude estão inflados por 6 execuções durante uma instabilidade de rede (ver seção 5.8). **Use a mediana no TCC.**

### 3.5 Tokens de saída por execução

| Modelo | Mediana | Média |
|--------|--------:|------:|
| gpt-4o | 180 | 267 |
| qwen2.5:7b | 214 | 287 |
| deepseek-chat | 232 | 346 |
| gemini-2.5-flash | 294 | 1101* |
| llama3.1:8b | 320 | 333 |
| mistral:7b | 351 | 397 |
| phi3:mini | 372 | 503 |
| claude-sonnet-5.5 | 462 | 1947** |

\* A média do Gemini é puxada por 4 respostas em loop que bateram no limite de 8192 tokens (seção 5.7).
\** O Claude escreve suítes de testes muito longas (até ~7500 tokens).

### 3.6 Teste de Mann-Whitney U (SLM × LLM, α = 0,05)

| Métrica | U | p | Resultado |
|---------|--:|--:|-----------|
| pass@1 | 38340,0 | 1,09 × 10⁻²⁹ (< 0,0001) | significativo |
| latência | 86255,5 | 1,49 × 10⁻¹⁴ (< 0,0001) | significativo |
| pontuação qualitativa | — | — | pendente (passo 2) |

Ver a ressalva estatística na seção 6.

---

## 4. Custos e tempo

- **OpenRouter:** crédito de US$ 7. Foram gastos aproximadamente US$ 2,92 na primeira rodada e ~US$ 1,50 na segunda, cerca de **US$ 4–4,50 no total**. O valor é estimado a partir dos tokens; o valor exato está no painel do OpenRouter, em *Activity*.
- **SLMs locais:** custo zero. Cada modelo levou de 10 a 21 min para as 90 execuções.
- **Coleta:** de 08:13 às 20:57 (horário de Brasília) em 17/10/2026, incluindo as interrupções descritas abaixo.

---

## 5. O que aconteceu (registro cronológico)

### 5.1 Preparação do ambiente
- O Ollama encontrou a GPU AMD RX 7600 XT via **Vulkan**, não ROCm, com 16 GB de VRAM e os modelos rodando 100% na GPU.
- Dependências instaladas em `.venv`: anthropic, openai, ollama, scipy e pytest.

### 5.2 Modelos de nuvem atualizados (antes da coleta)
- `claude-3-5-sonnet-20241022` já tinha sido desativado pela Anthropic → trocado por `claude-sonnet-5.5`.
- `google/gemini-pro-1.5` já tinha sido descontinuado → trocado inicialmente por `gemini-2.5-pro` e depois por `gemini-2.5-flash` (ver 5.6).
- Todos os LLMs passaram a ir pelo **OpenRouter**, com uma chave só. Isso também deixa a latência dos 4 LLMs comparável, já que todos passam pelo mesmo intermediário.

### 5.3 Bugs corrigidos no script (antes da coleta)
1. O script quebrava ao iniciar sem a chave de API, mesmo para rodar só os SLMs.
2. **Erros de API/rede eram gravados como FAIL** e nunca refeitos, o que contaminaria o pass@1. Agora não são salvos e são refeitos na próxima execução.
3. A verificação não tinha tempo limite: um loop infinito no código gerado travaria o experimento. Agora roda em processo separado, com limite de 10 s.
4. `datetime.utcnow()` estava obsoleto no Python 3.14 → `datetime.now(timezone.utc)`.
5. O `analyze.py` usava os nomes antigos dos modelos: Claude e Gemini teriam ficado fora do grupo LLM no Mann-Whitney. Agora os grupos vêm do `run_experiment.py`.
6. Foi adicionado um "aquecimento" de cada SLM antes de medir, para o tempo de carregar o modelo na GPU não entrar na latência.

### 5.4 Critério dos testes unitários refeito (antes da coleta) — mudança metodológica
A verificação original **não testava os testes gerados**: só chamava as funções originais. Na prática:
- testes corretos, do jeito que o prompt pedia → FAIL;
- copiar o código original sem nenhum teste → PASS;
- código + `assert True` → PASS.

Ela foi substituída pelo critério de teste de mutação (seção 2): pytest + 2 versões com bug por tarefa (campo `mutants` em `tasks.json`). Foi confirmado que todos os 20 mutantes podem ser detectados por testes razoáveis.

### 5.5 Correções nas tarefas (antes da coleta, com base em um piloto)
Foi feito um **piloto** com qwen2.5:7b e phi3:mini nas 30 tarefas, analisando cada FAIL. Correções:

| Tarefa | Problema | Correção |
|--------|----------|----------|
| refactor_03 | A verificação procurava "1500", mas o total correto é R$1200 → toda refatoração correta falhava | Asserts trocados para R$1200,00 / R$120,00 / R$1080,00 |
| debug_03 | A verificação exigia `count_vowels('AEIOU') == 0`, ou seja, que o bug continuasse | Corrigido para `== 5` |
| debug_06 | O código com bug passava; não havia especificação do comportamento esperado | Docstring com a especificação + `categorize_score(-1) == 'invalid'` |
| debug_10 | O código com bug passava; não havia especificação | Docstring (descontos somam, máx. 15%) + esperado `85.0` |
| Prompt de refatoração | Os modelos renomeavam as funções ("nomes claros") e a verificação falhava | O prompt passou a pedir que nomes e parâmetros das funções e classes públicas sejam mantidos |

**Para a metodologia:** registrar que o prompt de refatoração e 4 verificações foram ajustados depois de um piloto, antes da coleta oficial.

### 5.6 Limite de tokens e troca do Gemini (durante a coleta) — mudança metodológica
Na primeira rodada completa, com `max_tokens = 2048`:
- **Claude:** 0/30 em testes unitários. As 30 respostas foram **cortadas no meio do código**, porque ele escreve suítes de testes com mais de 2048 tokens.
- **Gemini 2.5 Pro:** pass@1 de 30% (refatoração 3/30, testes 0/30). O **raciocínio interno consumia o limite de tokens** (~1900 de 2048), sobrando espaço só para o começo do código.

Decisões:
- `max_tokens` passou para **8192**. Nenhuma resposta dos outros 6 modelos chegou a 2048 tokens, então o limite nunca os afetou e eles não foram refeitos.
- Refeitas só as 30 execuções de testes unitários do Claude. As refatorações e debugs dele não tinham sido cortados.
- **Gemini 2.5 Pro substituído por Gemini 2.5 Flash com o raciocínio desligado**, e as 90 execuções refeitas.
- Os dados descartados estão em `results/descartados_truncados.json`, como evidência.

> ⚠️ **Declarar no TCC:** o Flash é um modelo menor e mais barato que o Pro. Isso não é viés de medição, mas muda o que está sendo comparado e pode puxar o desempenho médio do grupo LLM para baixo. O fato de o raciocínio consumir o limite de tokens também é um **achado**: modelos com raciocínio têm um custo oculto de tokens.

### 5.7 Bug na correção dos testes unitários (durante a coleta) — corrigido
Imports em várias linhas (`from modulo import (\n a,\n b,\n)`) não eram removidos por completo, o que gerava erro de sintaxe e reprovava testes válidos. Só o Claude usou esse formato, nas 3 primeiras execuções da segunda rodada; essas 3 foram apagadas e refeitas. A remoção de imports passou a usar o analisador de código do Python (`ast`). Todos os resultados salvos foram reavaliados com a versão nova, e **nenhum resultado de outro modelo mudou**. Não houve viés: o critério é o mesmo para todos.

### 5.8 Queda de rede (durante a coleta)
Uma instabilidade de rede (ou suspensão do PC) fez muitas requisições darem timeout. O tempo limite padrão da biblioteca (10 min × 3 tentativas) travou o script por ~8 horas. Consequências:
- As execuções com erro **não foram salvas** e foram refeitas depois. Não afetam o pass@1.
- **6 execuções de testes do Claude** foram salvas com latência inflada (659, 276, 141, 124, 89 e 89 s, contra ~20–40 s normais). Por isso a análise usa a **mediana**.
- O tempo limite das chamadas de API foi reduzido para 180 s, com 2 novas tentativas.

### 5.9 Observações sobre o comportamento dos modelos
- **Gemini 2.5 Flash em loop:** 4 respostas de testes unitários repetiram `9999...` ou a mesma linha até o limite de 8192 tokens. É um comportamento conhecido do Gemini com `temperature = 0`; o próprio Google recomenda 1.0 para os modelos 2.5. É uma falha legítima do modelo nas condições do experimento.
- **Repetições quase idênticas:** com `temperature = 0`, as 3 repetições dão praticamente a mesma resposta. Às vezes a 1ª difere das outras duas por efeito de cache e não-determinismo da GPU, o que é normal.
- **qwen2.5:7b** renomeou a função no refactor_01 mesmo com a instrução explícita para não renomear, e inverteu os valores de frete no refactor_04. São falhas legítimas.
- **phi3:mini** gera com frequência código com erro de sintaxe e texto misturado dentro do código.

---

## 6. Limitações e pontos para discutir com o orientador

1. **Independência das amostras:** as 3 repetições de cada tarefa são quase idênticas (`temperature = 0`), mas entram como amostras separadas no Mann-Whitney (n = 360 por grupo). Isso infla o tamanho da amostra e deixa os p-valores menores do que deveriam. Alternativa: tirar a média das 3 repetições por tarefa e comparar por tarefa.
2. **Teste estatístico para pass@1:** o pass@1 só vale 0 ou 1. Para dado binário, qui-quadrado ou teste exato de Fisher costumam ser preferidos ao Mann-Whitney. Para latência e nota qualitativa, Mann-Whitney está adequado.
3. **Gerações diferentes de modelos:** Claude Sonnet 5.5 (2026) e Gemini 2.5 Flash contra GPT-4o e DeepSeek-chat, que são mais antigos.
4. **Gemini 2.5 Flash no lugar do Pro** (seção 5.6).
5. **Latência da nuvem** inclui rede e o intermediário (OpenRouter), e varia com a carga do servidor e o horário. Claude (testes) e Gemini rodaram horas depois dos outros.
6. **Tokens do Gemini Pro** (rodada descartada): o OpenRouter contava o raciocínio como tokens de saída.
7. **`temperature = 0`** pode prejudicar modelos que recomendam temperatura maior (caso do Gemini).
8. **Distribuição de dificuldade** desigual entre categorias.
9. **Segurança:** o código gerado é executado na máquina, em subprocesso e sem sandbox. Baixo risco para essas tarefas, mas vale mencionar.

---

## 7. Arquivos da pasta

| Arquivo | O que é |
|---------|---------|
| `run_experiment.py` | Passo 1: coleta. **Não precisa rodar de novo** |
| `score_qualitative.py` | Passo 2: notas manuais (0–4 em 4 dimensões) |
| `analyze.py` | Passo 3: tabelas + Mann-Whitney (inclui mediana de latência) |
| `tasks.json` | 30 tarefas (com `mutants` nos testes unitários) |
| `testar_apis.py` | Teste rápido das APIs (1 chamada por LLM) |
| `recorrigir_testes.py` | Reavalia os testes unitários salvos sem chamar API. Não precisa rodar: os resultados já estão corretos |
| `README.md` | Documentação atualizada |
| `RELATORIO_EXPERIMENTO.md` | Este arquivo |
| `results/results.json` | **Resultados oficiais (720 execuções)** |
| `results/results_completo_max2048.json` | 1ª rodada completa, com `max_tokens = 2048` (inclui o Gemini Pro e o Claude cortados) |
| `results/descartados_truncados.json` | As 120 execuções descartadas por corte de tokens |
| `results/results_antes_remover_3_claude.json` | Backup intermediário |
| `*.bak`, `*.antes_*` | Versões antigas dos scripts e tarefas (podem ser apagadas) |

---

## 8. Como continuar no outro PC

1. Copie a pasta `experimento` inteira, **sem a pasta `.venv`** (o ambiente virtual não funciona em outra máquina).
2. No outro PC, com Python 3.10 ou mais novo:

   **Linux/macOS**
   ```bash
   cd experimento
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   **Windows (PowerShell)**
   ```powershell
   cd experimento
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Não precisa** de Ollama, GPU nem chave de API: a coleta já terminou.
4. Avaliação qualitativa (pode ser feita aos poucos; `q` salva e sai, e o script continua de onde parou):
   ```bash
   python score_qualitative.py
   ```
   Gera `results/qualitative_scores.json`. Se for alternar entre os dois PCs, leve sempre esse arquivo junto.
5. Análise final:
   ```bash
   python analyze.py
   ```
   Gera `results/analysis.json` e imprime as tabelas.

---

## 9. Pendências

- [ ] Avaliação qualitativa das 720 respostas (`score_qualitative.py`).
- [ ] Rodar `analyze.py` com as notas qualitativas.
- [ ] Decidir com o orientador: agregar as repetições por tarefa? Usar qui-quadrado ou Fisher para pass@1?
- [ ] Escrever na metodologia: piloto e ajustes (5.4, 5.5), limite de tokens e troca do Gemini (5.6), queda de rede e uso da mediana (5.8).
- [ ] Conferir o gasto exato no painel do OpenRouter (*Activity*).
