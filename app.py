"""
Entry point do Equity Dashboard — execute com:

    streamlit run app.py

As 5 abas (páginas) ficam em ./pages/ e são detectadas automaticamente
pelo Streamlit.
"""
from __future__ import annotations

import streamlit as st

from modules.ui import render_header
from config import TAXA_LIVRE_RISCO


st.set_page_config(
    page_title="Equity Dashboard — B3",
    layout="wide",
    page_icon="📈",
    initial_sidebar_state="expanded",
)


render_header(
    "Equity Dashboard — Mercado Brasileiro",
    "Painel multi-aba · análise técnica, fundamental, valuation e forecast estocástico",
)


st.markdown(
    f"""
    ### Bem-vindo

    Este painel reúne **6 áreas de análise** acessíveis pela barra lateral esquerda:

    | # | Aba | O que faz |
    |---|-----|-----------|
    | 1 | **Visão Geral** | KPIs macro, ranking de ativos, scatter risco × retorno com iso-Sharpe |
    | 2 | **Análise Setorial** | Comparativo entre setores, performance vs Ibovespa, filtros de market cap |
    | 3 | **Valuation** | Identifica papéis sub/sobreprecificados via Z-score contra peers do setor |
    | 4 | **Forecast Estocástico** | Monte Carlo GBM para projetar preços + ranking de oportunidades + notícias |
    | 5 | **Briefing Macro** | Briefing sell-side diário (macro Brasil + global + crédito privado + FIIs) |
    | 6 | **FIIs / Real Estate** | Monitor do mercado imobiliário: tijolo vs papel, janelas semestrais, retorno × risco |

    ---

    **Parâmetros globais ativos:**
    - Taxa livre de risco (Selic ref.): **{TAXA_LIVRE_RISCO*100:.2f}%** a.a.
    - Benchmark: **Ibovespa (^BVSP)**
    - Retornos em **log, anualizados** (×252 / √252)

    **Fonte de dados:** Yahoo Finance via biblioteca `yfinance` · cache de 10–60 min
    """
)


with st.sidebar:
    st.markdown("### Sobre")
    st.caption(
        "Stack: Streamlit · yfinance · plotly · numpy · pandas\n\n"
        "Para o briefing macro com geração automática via LLM, "
        "defina `ANTHROPIC_API_KEY` em `.streamlit/secrets.toml` ou "
        "como variável de ambiente."
    )
