<div align="center">

# 🐾 PetQuest
### Planejador de Treinamentos Caninos & Laboratório de Programação Dinâmica

**Projeto de Algoritmos — Módulo Programação Dinâmica (PD) — PA 26.2**

![Status](https://img.shields.io/badge/status-conclu%C3%ADdo-brightgreen)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/flask-3.0-black)
![Algoritmos](https://img.shields.io/badge/algoritmos%20PD-6%20(9%20variantes)-purple)
![Testes](https://img.shields.io/badge/testes-105%20passing-success)
![Banco%20de%20Dados](https://img.shields.io/badge/banco%20de%20dados-nenhum%20(JSON)-lightgrey)
![Licença](https://img.shields.io/badge/licen%C3%A7a-acad%C3%AAmica-informational)
[![Repositório Upstream](https://img.shields.io/badge/upstream-G21__Programacao__Dinamica__PA__26.2-181717?logo=github)](https://github.com/projeto-de-algoritmos-2026/G21_Programacao_Dinamica_PA_26.2)

Repositório: `projeto-de-algoritmos-2026/G21_Programacao_Dinamica_PA_26.2`

</div>

---

<div align="center">
  <h2>🎯 Objetivos</h2>
</div>

Este projeto foi desenvolvido para a disciplina de **Projeto de Algoritmos**, no módulo de **Programação Dinâmica (PD)**, com os seguintes objetivos:

- Demonstrar, de forma **visual, interativa e experimental**, como a Programação Dinâmica explora **subestrutura ótima** e **sobreposição de subproblemas** (tanto na abordagem **iterativa bottom-up** quanto na **recursiva com memoização top-down**).
- Implementar integralmente os 6 algoritmos de Programação Dinâmica estudados na disciplina — **Interval Scheduling com Peso (Iterativo e Recursivo)**, **Maior Subsequência Crescente / LIS (Iterativo)**, **Mochila 0/1 sem Quebra (Iterativo e Recursivo)**, **Problema dos Selos (Iterativo)**, **Alinhamento de Sequência (Iterativo)** e **Bellman-Ford (Iterativo)**.
- Aplicar esses conceitos a uma aplicação prática e intuitiva: o **PetQuest**, voltado à organização de treinamentos, passeios, exercícios, recursos e evolução de cães.
- Oferecer um **Laboratório de Algoritmos**, **Comparador (Iterativo vs Recursivo e PD vs Guloso)** e **Benchmarks** reproduzíveis em tempo real, com medições reais executadas pelo backend em Python.
- Disponibilizar **animações interativas** da evolução dos treinamentos (destacando comandos omitidos e executados fora de ordem) e visualização passo a passo de relaxamentos em redes de caminhos de parques.

---

<div align="center">
  <h2>📖 Sobre o projeto</h2>
</div>

O **PetQuest** combina duas frentes integradas em uma aplicação web rápida e acessível:

1. **📅 Planejador Diário PetQuest** — o tutor ou treinador escolhe um cão cadastrado, ajusta a capacidade da bolsa de passeio, a meta de petiscos/ração e o parque, e gera o plano completo do dia combinando simultaneamente os 6 algoritmos de Programação Dinâmica.
2. **🧪 Laboratório de Algoritmos de PD** — cada um dos 6 algoritmos possui uma aba interativa dedicada onde é possível carregar cenários prontos, editar entradas, gerar instâncias aleatórias com *seed* reproduzível e inspecionar tabelas DP, caminhos de reconstrução (*backtracking*), animações passo a passo e mapas SVG.

Nenhum resultado exibido é simulado: todas as tabelas, custos, tempos e métricas são calculados pelo backend em Python no momento da requisição.

---

<div align="center">
  <h2>🚀 Funcionalidades</h2>
</div>

| Módulo | Descrição |
|---|---|
| 🏠 Painel Geral | Visão consolidada dos cães em treinamento, gráfico de evolução histórica de obediência, sessões registradas e atalhos para os 6 algoritmos |
| 📅 Planejador do Dia | Fluxo integrado com seleção de cenários, execução simultânea dos 6 algoritmos de PD, registro de sessões, exportação em JSON e modo impressão |
| 🐕 Cães & Progresso | CRUD completo (criar, editar, excluir e registrar histórico de sessões) sobre o dataset local em `data/pets.json` |
| 🧪 Laboratório de PD | 6 abas interativas com linha do tempo Gantt, escada animada de LIS, matriz 2D e curva de sensibilidade da Mochila, gráfico `dp[v]` dos Selos, construtor rápido + animador de velocidade ajustável no Alinhamento, contraexemplos em 1 clique e mapa SVG + detalhamento passo a passo de Bellman-Ford |
| ⚖️ Comparações | Compara lado a lado **Iterativo vs Recursivo Memoizado**, **LIS O(n²) vs O(n log n)** e **PD vs Heurísticas Gulosas** |
| 📊 Benchmarks | Mede tempo de execução, comparações e estados em memória para tamanhos de entrada crescentes com gráficos Chart.js |
| 📚 Teoria & Recorrências | Recorrências matemáticas, casos base, complexidade de tempo/espaço e pseudocódigo de cada algoritmo |

---

<div align="center">
  <h2>🧠 Algoritmos implementados</h2>
</div>

**Programação Dinâmica — Núcleo da Disciplina (P4)**

- **Interval Scheduling com Peso** — *Iterativo (bottom-up)* e *Recursivo (top-down com memoização)*, com cálculo de predecessores `p(j)` via busca binária e contraste com baseline guloso.
- **Maior Subsequência Crescente (LIS)** — *Iterativo PD O(n²)* com reconstrução completa e variante avançada *Iterativa O(n log n)* (busca binária / vetor de caudas).
- **Mochila 0/1 sem Quebra (Knapsack)** — *Iterativo 2D (bottom-up)* com redução exata por MDC e visualização da matriz de *backtracking*, *Recursivo (top-down com memoização)* com contagem de estados economizados e contraste guloso.
- **Problema dos Selos** — *Iterativo (bottom-up)* para composição exata de porções padronizadas de ração/petiscos, com detecção de metas inatingíveis e contraexemplos onde a abordagem gulosa falha.
- **Alinhamento de Sequência** — *Iterativo (Needleman-Wunsch)* comparando comandos esperados e executados (`sentar`, `ficar`, `deitar`, etc.), com agrupamento comportamental opcional, detecção automática de **comandos omitidos** e **executados fora de ordem** e reprodução animada passo a passo.
- **Bellman-Ford** — *Iterativo* sobre redes direcionadas de caminhos de parques, com suporte a pesos negativos (trechos de recuperação/hidratação), parada antecipada, histórico completo por passagem e detecção + extração de **ciclos negativos**.

---

<div align="center">
  <h2>🏗️ Arquitetura</h2>
</div>

Arquitetura leve e direta — sem Docker, sem banco de dados externo e sem etapa de build no frontend:

```text
Frontend  → HTML + CSS + JavaScript puro (responsivo e acessível)
Backend   → Python + Flask
Dados     → Arquivos JSON locais (data/)
Gráficos  → Chart.js + Mapas interativos em SVG
Testes    → pytest
```

### Estrutura de diretórios

```text
G21_Programacao_Dinamica_PA_26.2/
├── app.py
├── requirements.txt
├── start.ps1 / stop.ps1       (execução e encerramento em 1 comando no Windows)
├── start.sh / stop.sh         (execução e encerramento em 1 comando no Linux/macOS)
├── README.md
├── .gitignore
│
├── algorithms/
│   ├── common.py
│   ├── pet_store.py
│   ├── benchmark.py
│   ├── weighted_interval/
│   ├── lis/
│   ├── knapsack/
│   ├── stamps/
│   ├── sequence_alignment/
│   └── bellman_ford/
│
├── data/
│   ├── pets.json
│   ├── activities.json
│   ├── exercises.json
│   ├── equipment.json
│   ├── portions.json
│   ├── command_sessions.json
│   ├── parks.json
│   └── benchmark_presets.json
│
├── scripts/
│   └── generate_data.py
│
├── tests/
├── static/{css,js}/
└── templates/
```

---

<div align="center">
  <h2>⚙️ Instalação e Execução Rápida</h2>
</div>

### Pré-requisitos

- Python 3.11 ou superior instalado

### Execução automática em um único comando (Recomendado)

Os scripts abaixo verificam o Python, criam o ambiente virtual local `.venv`, instalam automaticamente as dependências de `requirements.txt`, iniciam o servidor Flask e **abrem a aplicação automaticamente no navegador**.

**Windows (PowerShell):**

```powershell
# Iniciar (instala dependências, sobe o servidor e abre no navegador)
.\start.ps1

# Encerrar o servidor
.\stop.ps1
```

**Linux / macOS:**

```bash
# Iniciar
chmod +x start.sh stop.sh
./start.sh

# Encerrar
./stop.sh
```

### Execução direta via Python (alternativa sem script)

```bash
pip install -r requirements.txt
python app.py
```

Ao executar `python app.py`, o navegador é aberto automaticamente em `http://127.0.0.1:5000`. Para encerrar o servidor a qualquer momento, clique no botão **⏹ Encerrar Servidor** no topo da interface, pressione `Ctrl+C` no terminal ou execute `.\stop.ps1` / `./stop.sh`.

### Regenerar fixtures de benchmark (opcional)

```bash
python scripts/generate_data.py
```

---

<div align="center">
  <h2>📦 Dados Locais (JSON)</h2>
</div>

Todos os dados da aplicação residem em `data/` em formato JSON legível e editável:

- `pets.json` — 12 perfis de cães (Rex, Luna, Thor, Mel, Bob, Maya, Zeus, Nina, Apollo, Cacau, Simba e Amora) com capacidade de bolsa, meta diária de petiscos, parque favorito e histórico de evolução.
- `activities.json` — 6 agendas de atividades com horários e prioridades (incluindo contraexemplo clássico PD vs Guloso, preparatório de competição e agenda urbana densa).
- `exercises.json` — 6 sequências de exercícios (obediência, agilidade, filhotes, urbano, condicionamento e faro cognitivo).
- `equipment.json` — 6 kits de brinquedos e equipamentos de passeio com peso em gramas e utilidade.
- `portions.json` — 7 conjuntos padronizados de porções (gramas e kcal), incluindo sistemas não canônicos e caso de meta inatingível.
- `command_sessions.json` — 12 comandos catalogados e 8 sessões de comandos esperados vs executados com omissões, substituições, deslocamentos e trocas de ordem.
- `parks.json` — 7 redes direcionadas de caminhos de parques (Parque da Cidade, Bosque dos Ipês, Olhos d'Água, Águas Claras, Jardim Botânico, Burle Marx e cenário didático com ciclo negativo).

---

<div align="center">
  <h2>📊 Benchmarks</h2>
</div>

A página **Benchmarks** executa os algoritmos em tempo real sobre instâncias determinísticas de tamanhos crescentes e exibe gráficos comparativos de tempo de execução e tabelas detalhadas com número de comparações, estados armazenados, *cache hits* e qualidade da solução.

---

<div align="center">
  <h2>🧪 Testes</h2>
</div>

105 testes automatizados com `pytest`, cobrindo:

- **Intervalos com Peso**: equivalência Iterativo = Recursivo em instâncias pequenas e grandes (n=180), verificação contra oráculo de força bruta em múltiplas *seeds*, contraexemplo guloso e validação de entradas inválidas.
- **LIS**: equivalência PD Iterativa O(n²) = Patience O(n log n) em modo estrito e não decrescente, verificação contra força bruta e validação de ganho de comparações em entradas grandes (n=250).
- **Mochila 0/1**: equivalência Iterativo 2D = Recursivo Memoizado, verificação contra força bruta, contraexemplo guloso por densidade, monotonicidade da curva de sensibilidade DP e economia de estados na memoização.
- **Selos**: verificação contra oráculo independente por busca em largura (BFS) até metas de 600g, contraexemplos onde o guloso usa mais porções ou falha em compor exatamente, e metas inatingíveis.
- **Alinhamento de Sequência**: verificação contra oráculo recursivo independente, simetria de custo, detecção de comandos omitidos, inversões adjacentes e comandos deslocados fora de ordem, agrupamento comportamental e sequências longas.
- **Bellman-Ford**: validação cruzada contra oráculo independente **Floyd-Warshall** em grafos com pesos negativos de recuperação, modo distância física, vértices inalcançáveis, laço negativo de comprimento 1 e detecção/extração exata de ciclos negativos.
- **Persistência JSON, Histórico, Benchmarks e API HTTP**: ciclo CRUD completo + histórico evolutivo de sessões isolado em diretório temporário, renderização das 7 páginas HTML, contratos JSON, presets customizados do planejador e tratamento de erros 400/404.

```bash
python -m pytest -v
```

---

## 🎥 Apresentação

<div align="center">
  <a href="" target="_blank">
    <img src="https://img.shields.io/badge/YouTube-Apresenta%C3%A7%C3%A3o-red?style=for-the-badge&logo=youtube&logoColor=white" alt="Apresentação no YouTube">
  </a>
</div>

---

<div align="center">
  <h2>👩‍💻 Contribuidores</h2>
</div>

<table align="center">
  <tr>
    <td align="center">
      <a href="https://github.com/xGabrielCv">
        <img src="https://github.com/xGabrielCv.png" width="90" alt="Jésus Gabriel Carvalho Ventura"/><br>
        <sub><b>Jésus Gabriel Carvalho Ventura</b></sub>
      </a><br>
      <sub>Matrícula: 211062956</sub><br>
      <sub><a href="mailto:jgabrielcv1903@gmail.com">jgabrielcv1903@gmail.com</a></sub>
    </td>
    <td align="center">
      <a href="https://github.com/cwtshh">
        <img src="https://github.com/cwtshh.png" width="90" alt="Gustavo Costa"/><br>
        <sub><b>Gustavo Costa</b></sub>
      </a><br>
      <sub>Matrícula: 211061814</sub><br>
      <sub><a href="mailto:gucosta1719@gmail.com">gucosta1719@gmail.com</a></sub>
    </td>
  </tr>
</table>
