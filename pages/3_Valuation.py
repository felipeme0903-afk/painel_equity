"""
Aba 3 — Valuation
==================

Identifica ações sub e sobreprecificadas via Z-score contra peers do setor.

Premissas:
    - Compara cada papel APENAS contra peers do mesmo setor (Z dentro do
      grupo, não geral). Isso evita comparar banco com mineradora.
    - Combina múltiplos de "barato" (P/L, P/VPA, EV/EBITDA, P/S) com
      métricas de qualidade (ROE, Margem, Crescimento, DY).
    - Score Composto negativo = barato + qualidade boa = OPORTUNIDADE.
    - Score positivo = caro / qualidade ruim = CUIDADO.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    BENCHMARK, MACRO_TICKERS, PALETA_SETORES, SETORES_CURADOS,
    TAXA_LIVRE_RISCO, datas_referencia,
)
from modules.analytics import log_returns, tabela_tecnica
from modules.data_loader import (
    download_fundamentos, download_precos, validar_tickers,
)
from modules.ui import estilizar_df, render_header
from modules.valuation import (
    METRICAS_BARATO, METRICAS_QUALIDADE,
    calcular_zscores_por_setor, ranking_oportunidades,
)


st.set_page_config(page_title="Valuation — B3", layout="wide", page_icon="💰")
render_header(
    "Valuation — Sub e Sobreprecificadas",
    "Z-score de múltiplos vs peers do mesmo setor · score composto",
)


# ─────────── sidebar ───────────
st.sidebar.markdown("### Filtros")
setores_sel = st.sidebar.multiselect(
    "Setores",
    options=list(SETORES_CURADOS.keys()),
    default=list(SETORES_CURADOS.keys()),
    key="vl_setores",
)
mktcap_min = st.sidebar.number_input(
    "Market Cap mínimo (R$ Bi)", min_value=0.0, value=2.0, step=1.0,
    key="vl_mktcap",
)
top_n = st.sidebar.slider(
    "Top N no ranking", min_value=5, max_value=30, value=15, key="vl_topn",
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Pesos do score")
st.sidebar.caption(
    "Métricas de 'barato' têm Z invertido — quanto menor o múltiplo "
    "vs peers, melhor.\n\n"
    "Métricas de 'qualidade' entram normais — quanto maior, melhor."
)
with st.sidebar.expander("Ver pesos atuais"):
    pesos_df = pd.DataFrame(
        list(METRICAS_BARATO.items()) + list(METRICAS_QUALIDADE.items()),
        columns=["Métrica", "Peso"],
    )
    pesos_df["Tipo"] = (["Barato"] * len(METRICAS_BARATO)
                         + ["Qualidade"] * len(METRICAS_QUALIDADE))
    st.dataframe(pesos_df, hide_index=True, use_container_width=True)


# ─────────── carga ───────────
universo = tuple(t for s in setores_sel for t in SETORES_CURADOS[s])
if not universo:
    st.warning("Selecione pelo menos um setor.")
    st.stop()

with st.spinner("Baixando preços e fundamentos..."):
    universo_valido = validar_tickers(universo)
    precos = download_precos(universo_valido, period="1y")
    macro  = download_precos(tuple(MACRO_TICKERS.keys()), period="1y")
    fund   = download_fundamentos(universo_valido)

if precos.empty or fund.empty:
    st.error("Sem dados suficientes.")
    st.stop()


datas = datas_referencia()
bench_serie = macro[BENCHMARK].dropna() if BENCHMARK in macro.columns else pd.Series(dtype=float)
bench_lr = log_returns(bench_serie) if not bench_serie.empty else pd.Series(dtype=float)

df_tec = tabela_tecnica(precos, bench_lr, TAXA_LIVRE_RISCO, datas)
mapa_setor = {t: s for s, lista in SETORES_CURADOS.items() for t in lista}

df = fund.copy()
df["Setor"] = df.index.map(mapa_setor)
df["Mkt Cap (Bi)"] = df["Mkt Cap (R$)"] / 1e9

# Filtro mktcap
df = df[df["Mkt Cap (Bi)"] >= mktcap_min]

# Junta retorno YTD pra cross-check
col_ytd = next((c for c in df_tec.columns if "YTD" in c and "%" in c), None)
if col_ytd and col_ytd in df_tec.columns:
    df["Ret YTD %"] = df_tec[col_ytd]
if "Vol anu. %" in df_tec.columns:
    df["Vol anu. %"] = df_tec["Vol anu. %"]
if "Sharpe (YTD)" in df_tec.columns:
    df["Sharpe (YTD)"] = df_tec["Sharpe (YTD)"]

# Calcula Z-scores
df_z = calcular_zscores_por_setor(df, coluna_setor="Setor")


# ─────────── rankings principais ───────────
col1, col2 = st.columns(2)

with col1:
    st.markdown("#### 🟢 Subprecificadas (Top oportunidades)")
    top_sub = ranking_oportunidades(df_z, top_n=top_n, tipo="subprecificadas")
    cols_show = [
        "Empresa", "Setor", "Score Composto", "Classificação",
        "P/L", "P/VPA", "EV/EBITDA", "ROE (%)", "DY (%)",
        "Ret YTD %", "Mkt Cap (Bi)",
    ]
    cols_show = [c for c in cols_show if c in top_sub.columns]
    st.dataframe(
        estilizar_df(top_sub[cols_show], gradient_cols=["Score Composto"]),
        use_container_width=True, height=460,
    )

with col2:
    st.markdown("#### 🔴 Sobreprecificadas (cuidado)")
    top_sobre = ranking_oportunidades(df_z, top_n=top_n, tipo="sobreprecificadas")
    cols_show = [c for c in cols_show if c in top_sobre.columns]
    st.dataframe(
        estilizar_df(top_sobre[cols_show], gradient_cols=["Score Composto"]),
        use_container_width=True, height=460,
    )


# ─────────── distribuição de scores por setor ───────────
st.markdown("---")
st.markdown("### Distribuição de Score Composto por setor")

df_plot = df_z.dropna(subset=["Score Composto"]).copy()
fig = px.box(
    df_plot.reset_index(),
    x="Setor", y="Score Composto",
    color="Setor", color_discrete_sequence=PALETA_SETORES,
    points="all", hover_data=["Empresa", "P/L", "ROE (%)"],
)
fig.add_hline(y=0, line_dash="dot", line_color="#6b7280")
fig.update_layout(
    height=440, plot_bgcolor="white", showlegend=False,
    xaxis_tickangle=-25,
    yaxis_title="Score (negativo = subprecificada)",
    font=dict(family="Arial"),
    margin=dict(t=20, b=120),
)
st.plotly_chart(fig, use_container_width=True)


# ─────────── drill-down por ativo ───────────
st.markdown("---")
st.markdown("### Drill-down: detalhar um ativo")

ticker_pick = st.selectbox(
    "Ticker",
    options=sorted(df_z.index.tolist()),
    key="vl_ticker_pick",
)

if ticker_pick:
    linha = df_z.loc[ticker_pick]
    setor_pick = linha["Setor"]
    peers = df_z[df_z["Setor"] == setor_pick]

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("Score Composto", f"{linha['Score Composto']:.2f}",
                  delta=linha.get("Classificação", ""))
    with col_b:
        st.metric("Setor", setor_pick.split(". ", 1)[-1])
    with col_c:
        st.metric("Peers no setor", f"{len(peers)} ativos")

    st.markdown(f"##### Comparação com peers do setor")

    cols_comp = ["Empresa", "Score Composto", "Classificação",
                 "P/L", "P/VPA", "EV/EBITDA", "ROE (%)", "DY (%)",
                 "Margem Líq (%)", "Ret YTD %", "Mkt Cap (Bi)"]
    cols_comp = [c for c in cols_comp if c in peers.columns]
    peers_sorted = peers[cols_comp].sort_values("Score Composto")

    # destaca a linha do ativo escolhido
    def highlight_row(s):
        return ["background-color: #fef3c7" if s.name == ticker_pick else ""
                for _ in s]

    styler = (peers_sorted.style
              .format({c: "{:.2f}" for c in peers_sorted.select_dtypes(include="number").columns},
                      na_rep="—")
              .apply(highlight_row, axis=1)
              .set_table_styles([
                  {"selector": "th",
                   "props": [("background", "#0a2540"), ("color", "white"),
                             ("padding", "6px 10px"), ("text-align", "center")]},
                  {"selector": "td", "props": [("padding", "5px 10px")]},
              ]))
    st.dataframe(styler, use_container_width=True, height=380)

    # Z-scores em barras
    z_cols = [f"Z_{m}" for m in {**METRICAS_BARATO, **METRICAS_QUALIDADE}
              if f"Z_{m}" in linha.index]
    if z_cols:
        z_vals = linha[z_cols].astype(float)
        fig_z = px.bar(
            x=[c.replace("Z_", "") for c in z_cols],
            y=z_vals.values,
            color=z_vals.values,
            color_continuous_scale="RdYlGn_r",
            color_continuous_midpoint=0,
            labels={"x": "Métrica", "y": "Z-score vs peers"},
            title=f"Z-scores de {ticker_pick} vs setor",
        )
        fig_z.add_hline(y=0, line_color="#6b7280")
        fig_z.update_layout(
            height=380, plot_bgcolor="white",
            coloraxis_showscale=False,
            font=dict(family="Arial"),
        )
        st.plotly_chart(fig_z, use_container_width=True)


st.markdown("---")
st.caption(
    "⚠ **Score é heurístico de triagem, não recomendação.** Z-scores são "
    "relativos ao peer group — um setor inteiro pode estar barato/caro vs "
    "o mercado e isso não aparece aqui. Sempre cruze com tese fundamentalista "
    "e contexto macro antes de decidir."
)
