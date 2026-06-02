# Painel Equity B3 — Mercado Brasileiro

Painel Streamlit para análise técnica, fundamental, valuation e forecast estocástico de ações da B3.

Baseado nos materiais:
- **Markowitz Portfolio Theory** (Zhang, 2023)
- **The Market Portfolio** (W. Sharpe, RISMAT Ch. 7)
- **Portfolio Optimization: Theory and Application** (Palomar, Cambridge 2025)
- **Stochastic Control for Optimal Market-Making** (A. Rao, Stanford 2022)

## Estrutura

```
equity-dashboard/
├── app.py                          # entrypoint (home)
├── config.py                       # setores, macro, paleta
├── data/
│   └── b3_universe.py              # universo curado de tickers B3
├── modules/
│   ├── data_loader.py              # yfinance + cache Streamlit
│   ├── analytics.py                # ret/vol/Sharpe/Sortino/beta/DD
│   ├── valuation.py                # Z-score peer comparison
│   ├── stochastic.py               # GBM + Monte Carlo
│   ├── news.py                     # Google News RSS + prompt briefing
│   └── ui.py                       # helpers de UI
├── pages/
│   ├── 1_Visao_Geral.py            # painel macro + ranking
│   ├── 2_Analise_Setorial.py       # comparativo entre setores
│   ├── 3_Valuation.py              # sub/sobreprecificadas
│   ├── 4_Forecast_Estocastico.py   # GBM + notícias
│   ├── 5_Briefing_Macro.py         # briefing sell-side
│   └── 6_FIIs_Real_Estate.py       # monitor de FIIs (tijolo vs papel)
└── .streamlit/
    ├── config.toml                 # tema
    └── secrets.toml.example        # template de chave API
```

## Instalação (Windows)

1. **Instalar Python** (se ainda não tiver): https://www.python.org/downloads/ — versão 3.11 ou 3.12. **Marque "Add Python to PATH"** no instalador.

2. **Abrir PowerShell** na pasta do projeto e criar um virtualenv:
   ```powershell
   cd "C:\Users\Felipe\OneDrive\Área de Trabalho\Finance\03. Market\equity-dashboard"
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Configurar API key (opcional, só pra briefing automático):**
   ```powershell
   copy .streamlit\secrets.toml.example .streamlit\secrets.toml
   # edite secrets.toml e cole sua ANTHROPIC_API_KEY
   ```

4. **Rodar:**
   ```powershell
   streamlit run app.py
   ```
   Abre em `http://localhost:8501`.

## Deploy no Streamlit Cloud

1. Sobe pro GitHub (instruções no fim).
2. Vai em https://share.streamlit.io, conecta o repo.
3. Em Settings → Secrets, cola:
   ```
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
4. Deploy. URL pública em ~1 min.

## As 6 abas

### 1. Visão Geral
- KPIs macro (índices globais, FX, commodities, BTC)
- Barras de retorno YTD por setor (heatmap)
- Top movers (10 melhores / 10 piores YTD)
- **Scatter risco × retorno com iso-Sharpe** e estrela do Ibovespa
- Tabela detalhada filtrável por setor e market cap

### 2. Análise Setorial
- Comparativo entre setores: Sharpe médio, vol, ROE, múltiplos
- **Scatter setorial** (cada ponto = setor, tamanho = nº de ativos)
- **Performance vs Ibovespa** com janela ajustável (1M até 2A)
- Drill-down nos ativos do setor escolhido

### 3. Valuation
- **Score Composto** = média ponderada de Z-scores de múltiplos vs peers do mesmo setor
  - Métricas de "barato" (P/L, P/VPA, EV/EBITDA, P/S): peso 0.85
  - Métricas de qualidade (ROE, margens, crescimento, DY): peso 0.80
- Top 15 subprecificadas + Top 15 sobreprecificadas
- **Box plot por setor** (vê quais setores estão esticados/baratos no agregado)
- Drill-down: comparação ticker-a-ticker contra peers + barras de Z-score

### 4. Forecast Estocástico
- **GBM** calibrado nos últimos N dias úteis (ajustável)
- **Monte Carlo** com 500–10k trajetórias, horizonte de 1 a 12 meses
- Ranking por **Score Forward** = (ret esperado × P(ret>0)) / vol
- Drill-down: **fan chart** com bandas 5–95% / 25–75% e mediana
- Notícias do **Google News RSS** filtradas pelo ticker/empresa

### 5. Briefing Macro
- Prompt sell-side de 6 blocos (agenda, mercados, macro BR/política, macro internacional, **crédito privado/M&A em 4 sub-blocos**, **FIIs/imobiliário em 4 sub-blocos**)
- Geração automática via Claude se `ANTHROPIC_API_KEY` estiver configurada
- Fallback: copia o prompt pronto pra colar em qualquer LLM
- Feed paralelo com manchetes do Google News (12 temas em 3 colunas, incluindo FIIs)

### 6. FIIs / Real Estate
- Monitor do mercado imobiliário por **segmento** (shoppings, logística, crédito/papel, lajes, híbridos/FOFs) + gestoras + âncoras macro
- **3 snapshots semestrais** de preço (12m / 6m / hoje), retorno log de 1 ano e **σ anualizado**
- Resumo por segmento + **scatter risco × retorno**
- **Performance base 100** por segmento vs IFIX nos últimos 12 meses

## Subir pro GitHub

Já tem `git` instalado. Para criar repo e subir:

```powershell
cd "C:\Users\Felipe\OneDrive\Área de Trabalho\Finance\03. Market\equity-dashboard"

# 1. inicializa git
git init
git config user.name "Seu Nome"
git config user.email "seu@email.com"

# 2. primeiro commit
git add .
git commit -m "feat: initial commit - equity dashboard streamlit"

# 3. criar repo no GitHub (gh CLI já instalado via winget)
gh auth login            # uma vez: HTTPS → Login with browser
gh repo create painel-equity-b3 --public --source=. --push \
    --description "Painel Streamlit para análise de ações da B3 (técnica, fundamental, valuation, GBM forecast)"

# alternativa manual (criar repo em github.com/new):
git remote add origin https://github.com/SEU_USUARIO/painel-equity-b3.git
git branch -M main
git push -u origin main
```

## Notas técnicas

- **Cache:** preços com TTL 10 min, fundamentos 1h. yfinance é rate-limited — se subir muitos tickers de uma vez pode falhar; o módulo `data_loader` faz retry e fallback individual.
- **Universo:** ~150 papéis líquidos da B3 curados em `data/b3_universe.py`. yfinance não expõe a lista completa — para crescer o universo é só adicionar tickers.
- **Retornos:** sempre em **log, anualizados** (×252 / √252). Sharpe usa Selic configurável em `config.TAXA_LIVRE_RISCO`.
- **Z-score por setor:** evita comparar peras com bananas. Winsorização nos 1% extremos pra outliers não detonarem a média.
- **GBM:** premissa forte de i.i.d. lognormal (sem caudas pesadas, sem volatility clustering). Use o ranking como filtro de triagem, não como tese.
