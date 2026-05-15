"""
Aba 4 — Forecast Estocástico
=============================

Movimento Browniano Geométrico (GBM) calibrado nos últimos 252 dias úteis
para projetar preços em horizonte de 1, 3 ou 6 meses via Monte Carlo.

Ranking de ativos pelo "Score Forward" combina:
    - retorno esperado
    - probabilidade de retorno > 0
    - inverso da vol (penaliza risco)

Drill-down num ticker mostra fan chart das trajetórias e notícias do
Google News para sustentar (ou contestar) a tese.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    COR_PRIMARIA, PALETA_SETORES, SETORES_CURADOS, TAXA_LIVRE_RISCO,
)
from modules.data_loader import (
    download_fundamentos, download_precos, validar_tickers,
)
from modules.news import noticias_para_tese
from modules.stochastic import metricas_forecast, ranking_forecast, simular_gbm
from modules.ui import estilizar_df, render_header


st.set_page_config(page_title="Forecast Estocástico — B3", layout="wide", page_icon="🔮")
render_header(
    "Forecast Estocástico — GBM + Monte Carlo",
    "Projeção de preços via Movimento Browniano Geométrico · ranking de oportunidades",
)


# ─────────── sidebar ───────────
st.sidebar.markdown("### Parâmetros do forecast")
horizonte = st.sidebar.selectbox(
    "Horizonte",
    options=[("1 mês", 21), ("2 meses", 42), ("3 meses", 63),
             ("6 meses", 126), ("12 meses", 252)],
    format_func=lambda x: x[0],
    index=2,
    key="fc_horizonte",
)
horizonte_dias = horizonte[1]

n_sim = st.sidebar.slider(
    "Nº de simulações Monte Carlo",
    min_value=500, max_value=10_000, value=2000, step=500,
    key="fc_nsim",
)
janela_cal = st.sidebar.slider(
    "Janela de calibração (dias úteis)",
    min_value=63, max_value=756, value=252, step=63,
    key="fc_janela",
)

setores_sel = st.sidebar.multiselect(
    "Setores",
    options=list(SETORES_CURADOS.keys()),
    default=list(SETORES_CURADOS.keys()),
    key="fc_setores",
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "**GBM**: assume retornos log i.i.d. normais. Modelo simples, não "
    "captura caudas pesadas / volatility clustering. Use o ranking como "
    "filtro, sempre cruze com tese fundamentalista."
)


# ─────────── carga ───────────
universo = tuple(t for s in setores_sel for t in SETORES_CURADOS[s])
if not universo:
    st.warning("Selecione pelo menos um setor.")
    st.stop()

with st.spinner("Baixando preços e fundamentos..."):
    universo_valido = validar_tickers(universo)
    precos = download_precos(universo_valido, period="3y")
    fund   = download_fundamentos(universo_valido)

if precos.empty:
    st.error("Sem dados de preços.")
    st.stop()


# ─────────── ranking ───────────
st.markdown(f"### Ranking — projeção GBM {horizonte[0]}")

with st.spinner(f"Rodando Monte Carlo ({n_sim} trajetórias × {len(precos.columns)} ativos)..."):
    ranking = ranking_forecast(
        precos,
        horizonte_dias=horizonte_dias,
        n_sim=n_sim,
        rf=TAXA_LIVRE_RISCO,
        janela_calibracao=janela_cal,
    )

if ranking.empty:
    st.error("Nenhum ativo pôde ser modelado.")
    st.stop()

# Anexa setor e empresa
mapa_setor = {t: s for s, lista in SETORES_CURADOS.items() for t in lista}
ranking["Setor"] = ranking.index.map(mapa_setor)
if "Empresa" in fund.columns:
    ranking["Empresa"] = ranking.index.map(fund["Empresa"].to_dict())

col_ord = ["Empresa", "Setor", "Preço atual", "μ anual %", "σ anual %",
           f"Preço P50 ({horizonte_dias}d)", f"Preço P5 ({horizonte_dias}d)",
           f"Preço P95 ({horizonte_dias}d)", "Ret esperado %",
           "P(ret > 0) %", "P(ret > 5%) %", "Sharpe fwd", "Score Forward"]
col_ord = [c for c in col_ord if c in ranking.columns]

col_a, col_b = st.columns(2)
with col_a:
    st.markdown("#### 🟢 Melhores (maior Score Forward)")
    st.dataframe(
        estilizar_df(
            ranking.head(15)[col_ord],
            gradient_cols=["Score Forward", "Ret esperado %", "Sharpe fwd"],
        ),
        use_container_width=True, height=500,
    )

with col_b:
    st.markdown("#### 🔴 Piores")
    st.dataframe(
        estilizar_df(
            ranking.tail(10)[col_ord].iloc[::-1],
            gradient_cols=["Score Forward", "Ret esperado %"],
        ),
        use_container_width=True, height=500,
    )


# ─────────── drill-down em um ativo ───────────
st.markdown("---")
st.markdown("### Drill-down: projeção e notícias de um ativo")

ticker_pick = st.selectbox(
    "Escolha um ativo",
    options=ranking.head(30).index.tolist() + ranking.tail(10).index.tolist(),
    format_func=lambda t: f"{t} — {ranking.loc[t, 'Empresa'] if 'Empresa' in ranking.columns else ''}",
    key="fc_pick",
)


if ticker_pick:
    serie = precos[ticker_pick].dropna()
    metricas = metricas_forecast(
        serie,
        horizonte_dias=horizonte_dias,
        n_sim=min(n_sim, 3000),
        rf=TAXA_LIVRE_RISCO,
        janela_calibracao=janela_cal,
    )

    if not metricas.get("ok"):
        st.warning("Sem dados suficientes para esse ativo.")
        st.stop()

    # ── métricas em destaque ──
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Preço atual",     f"R$ {metricas['s0']:.2f}")
    col2.metric("Drift anual μ",   f"{metricas['mu']*100:.2f}%")
    col3.metric("Vol anual σ",     f"{metricas['sigma']*100:.2f}%")
    col4.metric("Sharpe fwd",      f"{metricas['sharpe_forward']:.2f}")

    col5, col6, col7 = st.columns(3)
    col5.metric(
        f"Preço esperado P50 ({horizonte_dias}d)",
        f"R$ {metricas['preco_p50']:.2f}",
        delta=f"{(metricas['preco_p50']/metricas['s0']-1)*100:+.1f}%",
    )
    col6.metric(
        "P(retorno > 0)",
        f"{metricas['prob_ganho']:.1f}%",
    )
    col7.metric(
        "P(retorno > 5%)",
        f"{metricas['prob_ganho_5pct']:.1f}%",
    )

    # ── fan chart ──
    st.markdown("##### Fan chart das trajetórias simuladas")
    paths = metricas["paths"]
    s0 = metricas["s0"]

    hist = serie.tail(252)
    dias_hist = list(range(-len(hist) + 1, 1))

    q05 = np.quantile(paths, 0.05, axis=0)
    q25 = np.quantile(paths, 0.25, axis=0)
    q50 = np.quantile(paths, 0.50, axis=0)
    q75 = np.quantile(paths, 0.75, axis=0)
    q95 = np.quantile(paths, 0.95, axis=0)
    dias_fwd = list(range(0, horizonte_dias + 1))

    fig = go.Figure()
    # histórico
    fig.add_trace(go.Scatter(
        x=dias_hist, y=hist.values, mode="lines",
        line=dict(color=COR_PRIMARIA, width=2),
        name="Histórico (252d)",
    ))
    # bandas
    fig.add_trace(go.Scatter(
        x=dias_fwd, y=q95, mode="lines",
        line=dict(width=0), showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=dias_fwd, y=q05, mode="lines",
        line=dict(width=0), fill="tonexty",
        fillcolor="rgba(34,197,94,0.12)",
        name="Banda 5–95%",
    ))
    fig.add_trace(go.Scatter(
        x=dias_fwd, y=q75, mode="lines",
        line=dict(width=0), showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=dias_fwd, y=q25, mode="lines",
        line=dict(width=0), fill="tonexty",
        fillcolor="rgba(34,197,94,0.28)",
        name="Banda 25–75%",
    ))
    fig.add_trace(go.Scatter(
        x=dias_fwd, y=q50, mode="lines",
        line=dict(color="#16a34a", width=2.4, dash="dash"),
        name="Mediana (P50)",
    ))
    # algumas trajetórias amostrais
    rng = np.random.default_rng(0)
    amostra_idx = rng.choice(paths.shape[0], size=15, replace=False)
    for i in amostra_idx:
        fig.add_trace(go.Scatter(
            x=dias_fwd, y=paths[i],
            mode="lines",
            line=dict(color="rgba(100,100,100,0.18)", width=0.6),
            showlegend=False, hoverinfo="skip",
        ))
    fig.add_vline(x=0, line_dash="dot", line_color="#6b7280")
    fig.update_layout(
        height=480, plot_bgcolor="white",
        xaxis_title="Dias úteis (0 = hoje)",
        yaxis_title="Preço (R$)",
        font=dict(family="Arial"),
        legend=dict(orientation="h", y=-0.15),
        margin=dict(t=20, b=60),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── notícias ──
    st.markdown("##### Notícias da mídia (Google News, últimas semanas)")
    empresa_nome = (fund.loc[ticker_pick, "Empresa"]
                    if ticker_pick in fund.index and "Empresa" in fund.columns
                    else None)
    with st.spinner("Buscando notícias..."):
        noticias = noticias_para_tese(ticker_pick, empresa_nome, limite=10)

    if not noticias:
        st.info("Nenhuma notícia encontrada no Google News pra esse ativo.")
    else:
        for n in noticias:
            data_str = (n["publicado"].strftime("%d/%m/%Y")
                        if pd.notna(n["publicado"]) else "data ?")
            st.markdown(
                f"- **[{n['titulo']}]({n['url']})**  \n"
                f"  <span style='color:#6b7280;font-size:12px'>"
                f"{n['fonte']} · {data_str}</span>",
                unsafe_allow_html=True,
            )

st.markdown("---")
st.caption(
    "**Como ler:** retorno esperado e probabilidades vêm de Monte Carlo "
    "GBM (i.i.d. lognormal), calibrado na janela escolhida. Premissa de "
    "estacionariedade é FORTE — papéis pós-IPO, em estresse setorial ou "
    "com mudança regulatória recente não respeitam isso. O 'Score Forward' "
    "é heurística de filtro, não tese."
)
