"""
Aba 2 — Análise Setorial
=========================

- Comparativo entre setores: retorno, vol, Sharpe, múltiplos médios
- Performance vs Ibovespa por setor (janela ajustável)
- Filtro de market cap para ranking intra-setor
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    BENCHMARK, COR_PRIMARIA, MACRO_TICKERS, PALETA_SETORES, SETORES_CURADOS,
    TAXA_LIVRE_RISCO, datas_referencia,
)
from modules.analytics import log_returns, tabela_tecnica
from modules.data_loader import (
    download_fundamentos, download_precos, validar_tickers,
)
from modules.ui import estilizar_df, render_header


st.set_page_config(page_title="Análise Setorial — B3", layout="wide", page_icon="🏭")
render_header("Análise Setorial — B3", "Comparativo entre setores e performance vs Ibovespa")


# ─────────── sidebar ───────────
st.sidebar.markdown("### Filtros")
periodo = st.sidebar.selectbox(
    "Janela histórica para métricas",
    options=["1y", "2y", "3y", "5y"], index=1,
    key="as_periodo",
)
mktcap_min = st.sidebar.number_input(
    "Market Cap mínimo (R$ Bi)", min_value=0.0, value=0.0, step=1.0,
    key="as_mktcap",
)


# ─────────── carga ───────────
universo = tuple(t for lista in SETORES_CURADOS.values() for t in lista)

with st.spinner("Baixando preços, macro e fundamentos..."):
    universo_valido = validar_tickers(universo)
    precos = download_precos(universo_valido, period=periodo)
    macro  = download_precos(tuple(MACRO_TICKERS.keys()), period=periodo)
    fund   = download_fundamentos(universo_valido)

if precos.empty:
    st.error("Sem dados de preços.")
    st.stop()

datas = datas_referencia()
bench_serie = macro[BENCHMARK].dropna() if BENCHMARK in macro.columns else pd.Series(dtype=float)
bench_lr = log_returns(bench_serie) if not bench_serie.empty else pd.Series(dtype=float)

df_tec = tabela_tecnica(precos, bench_lr, TAXA_LIVRE_RISCO, datas)
mapa_setor = {t: s for s, lista in SETORES_CURADOS.items() for t in lista}
df_tec["Setor"] = df_tec.index.map(mapa_setor)

df_full = df_tec.join(fund, how="left")
df_full["Mkt Cap (Bi)"] = df_full["Mkt Cap (R$)"] / 1e9

if mktcap_min > 0:
    df_full = df_full[df_full["Mkt Cap (Bi)"] >= mktcap_min]


# ─────────── tabela-resumo setorial ───────────
st.markdown("### Comparativo entre setores")

col_ytd = next((c for c in df_full.columns if "YTD" in c and "%" in c), None)
col_h1  = next((c for c in df_full.columns if c.startswith("Ret H1")), None)
col_12m = next((c for c in df_full.columns if c.startswith("Ret 12m")), None)

agreg = {
    col_ytd:           "mean",
    col_h1:            "mean",
    col_12m:           "mean",
    "Vol anu. %":      "mean",
    "Sharpe (YTD)":    "mean",
    "Sortino (YTD)":   "mean",
    "Max DD %":        "mean",
    "Beta (1a)":       "mean",
    "P/L":             "mean",
    "P/VPA":           "mean",
    "EV/EBITDA":       "mean",
    "DY (%)":          "mean",
    "ROE (%)":         "mean",
    "Margem Líq (%)":  "mean",
    "Mkt Cap (Bi)":    "sum",
}
agreg = {k: v for k, v in agreg.items() if k is not None and k in df_full.columns}

resumo = (df_full.groupby("Setor").agg(agreg).round(2))
resumo.insert(0, "# Ativos",
              df_full.groupby("Setor").size())
resumo = resumo.sort_values("Sharpe (YTD)", ascending=False)

st.dataframe(
    estilizar_df(
        resumo,
        gradient_cols=[col_ytd, "Sharpe (YTD)", "Sortino (YTD)", "ROE (%)"],
    ),
    use_container_width=True, height=520,
)


# ─────────── scatter setorial ───────────
st.markdown("---")
st.markdown("### Risco médio × Retorno médio (cada ponto = setor)")

df_s = resumo.reset_index().dropna(subset=["Vol anu. %", col_ytd])
fig = px.scatter(
    df_s, x="Vol anu. %", y=col_ytd,
    size="# Ativos", color="Setor",
    color_discrete_sequence=PALETA_SETORES,
    text="Setor", hover_data=["Sharpe (YTD)", "DY (%)", "P/L"],
)
fig.update_traces(textposition="top center", textfont=dict(size=9))
fig.update_layout(
    height=480, plot_bgcolor="white", showlegend=False,
    font=dict(family="Arial"),
)
st.plotly_chart(fig, use_container_width=True)


# ─────────── performance vs Ibovespa ───────────
st.markdown("---")
st.markdown("### Performance vs Ibovespa — setor escolhido")

col_a, col_b = st.columns([2, 3])
with col_a:
    setor_pick = st.selectbox(
        "Setor",
        options=list(SETORES_CURADOS.keys()),
        key="as_setor_pick",
    )
with col_b:
    janela = st.radio(
        "Janela",
        options=["1M", "3M", "6M", "YTD", "1A", "2A"],
        index=3, horizontal=True,
        key="as_janela",
    )

JANELAS_OFFSET = {
    "1M": pd.DateOffset(months=1),
    "3M": pd.DateOffset(months=3),
    "6M": pd.DateOffset(months=6),
    "1A": pd.DateOffset(years=1),
    "2A": pd.DateOffset(years=2),
}
if janela == "YTD":
    data_ini = pd.Timestamp(datas["ini_ano_atual"])
else:
    data_ini = pd.Timestamp(datas["hoje"]).normalize() - JANELAS_OFFSET[janela]

precos_jan = precos.loc[data_ini:]
ibov_jan = bench_serie.loc[data_ini:]

if precos_jan.empty or ibov_jan.empty:
    st.warning("Sem dados pra essa janela.")
else:
    norm = precos_jan.div(precos_jan.iloc[0]).mul(100)
    ibov_norm = ibov_jan.div(ibov_jan.iloc[0]).mul(100)

    tickers_setor = [t for t in SETORES_CURADOS[setor_pick] if t in norm.columns]
    fig_p = go.Figure()
    empresas = fund["Empresa"].to_dict() if "Empresa" in fund.columns else {}
    for i, t in enumerate(tickers_setor):
        nome = empresas.get(t, t)
        fig_p.add_trace(go.Scatter(
            x=norm.index, y=norm[t],
            name=f"{t.replace('.SA','')} — {nome}",
            mode="lines",
            line=dict(width=1.8, color=PALETA_SETORES[i % len(PALETA_SETORES)]),
            hovertemplate=(f"<b>{t} — {nome}</b><br>"
                           "%{x|%d/%m/%Y}<br>Base 100: %{y:.2f}<extra></extra>"),
        ))
    fig_p.add_trace(go.Scatter(
        x=ibov_norm.index, y=ibov_norm.values,
        name="Ibovespa", mode="lines",
        line=dict(dash="dash", color="black", width=2.4),
        hovertemplate=("<b>Ibovespa</b><br>%{x|%d/%m/%Y}<br>"
                       "Base 100: %{y:.2f}<extra></extra>"),
    ))
    fig_p.update_layout(
        height=460, plot_bgcolor="white",
        font=dict(family="Arial"), hovermode="x unified",
        yaxis_title="Base 100",
        title=f"{setor_pick} · janela {janela}",
    )
    fig_p.add_hline(y=100, line_dash="dot", line_color="#9ca3af", line_width=1)
    st.plotly_chart(fig_p, use_container_width=True)


# ─────────── tabela detalhada intra-setor ───────────
st.markdown("---")
st.markdown(f"### Ativos do setor: **{setor_pick}**")

df_setor = df_full[df_full["Setor"] == setor_pick]
ORDEM_COLS = [
    "Empresa", "Preço", col_ytd, "Vol anu. %", "Sharpe (YTD)",
    "Sortino (YTD)", "Max DD %", "Beta (1a)", "RSI(14)",
    "P/L", "P/VPA", "EV/EBITDA", "DY (%)", "ROE (%)",
    "Margem Líq (%)", "Mkt Cap (Bi)",
]
cols_existentes = [c for c in ORDEM_COLS if c in df_setor.columns]
st.dataframe(
    estilizar_df(
        df_setor[cols_existentes].sort_values(col_ytd, ascending=False),
        gradient_cols=[col_ytd, "Sharpe (YTD)"],
    ),
    use_container_width=True, height=400,
)
