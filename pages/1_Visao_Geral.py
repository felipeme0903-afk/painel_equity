"""
Aba 1 — Visão Geral
====================

Versão refinada do painel original:
    - cards macro (índices globais, FX, commodities)
    - barras de retorno YTD por setor
    - top movers (melhores/piores YTD)
    - scatter Risco × Retorno com iso-Sharpe e estrela do Ibovespa
    - tabela detalhada por ativo (filtro de setor, market cap)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# torna config/modules importáveis quando rodando como página do Streamlit
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    BENCHMARK, COR_PRIMARIA, MACRO_TICKERS, PALETA_SETORES, SETORES_CURADOS,
    TAXA_LIVRE_RISCO, datas_referencia,
)
from modules.analytics import (
    log_returns, retorno_anualizado, sharpe, tabela_tecnica, vol_anualizada,
)
from modules.data_loader import (
    download_fundamentos, download_precos, validar_tickers,
)
from modules.ui import (
    estilizar_df, kpi_card, render_header, render_kpi_row,
)


st.set_page_config(page_title="Visão Geral — B3", layout="wide", page_icon="📊")
render_header(
    "Visão Geral — Mercado Brasileiro",
    f"Atualizado em {pd.Timestamp.now():%d/%m/%Y %H:%M} · "
    f"Sharpe vs Selic {TAXA_LIVRE_RISCO*100:.2f}% · Benchmark Ibovespa",
)


# ─────────── sidebar: setores ───────────
st.sidebar.markdown("### Filtros")
setores_sel = st.sidebar.multiselect(
    "Setores",
    options=list(SETORES_CURADOS.keys()),
    default=list(SETORES_CURADOS.keys()),
    key="vg_setores",
)
mktcap_min = st.sidebar.number_input(
    "Market Cap mínimo (R$ Bi)", min_value=0.0, value=0.0, step=1.0,
    key="vg_mktcap",
)
periodo = st.sidebar.selectbox(
    "Janela histórica",
    options=["1y", "2y", "3y", "5y"], index=1,
    key="vg_periodo",
)

# Universo selecionado
universo = tuple(t for s in setores_sel for t in SETORES_CURADOS[s])
if not universo:
    st.warning("Selecione pelo menos um setor.")
    st.stop()


# ─────────── carga de dados ───────────
with st.spinner("Baixando preços e fundamentos..."):
    universo_valido = validar_tickers(universo)
    precos = download_precos(universo_valido, period=periodo)
    macro_tickers = tuple(MACRO_TICKERS.keys())
    macro = download_precos(macro_tickers, period=periodo)
    fund = download_fundamentos(universo_valido)

if precos.empty:
    st.error("Sem dados de preços. Tente outro período.")
    st.stop()


# ─────────── métricas técnicas ───────────
datas = datas_referencia()
bench_serie = macro[BENCHMARK].dropna() if BENCHMARK in macro.columns else pd.Series(dtype=float)
bench_lr = log_returns(bench_serie) if not bench_serie.empty else pd.Series(dtype=float)

df_tec = tabela_tecnica(precos, bench_lr, TAXA_LIVRE_RISCO, datas)

# Mapa ticker→setor (apenas universo curado)
mapa_setor = {t: s for s, lista in SETORES_CURADOS.items() for t in lista}
df_tec["Setor"] = df_tec.index.map(mapa_setor)

# Join com fundamentos para market cap
df_full = df_tec.join(fund, how="left")
df_full["Mkt Cap (Bi)"] = df_full["Mkt Cap (R$)"] / 1e9

# Filtro de market cap
if mktcap_min > 0:
    df_full = df_full[df_full["Mkt Cap (Bi)"] >= mktcap_min]
    if df_full.empty:
        st.warning(f"Nenhum ativo com market cap >= R$ {mktcap_min:.1f} Bi.")
        st.stop()


# ─────────── cards macro ───────────
st.markdown("### Macro & Referências Globais")

cards = []
for tk, nome in MACRO_TICKERS.items():
    if tk not in macro.columns:
        continue
    s = macro[tk].dropna()
    if len(s) < 2:
        continue
    ult = float(s.iloc[-1])
    ret_ytd = retorno_anualizado(s, datas["ini_ano_atual"], datas["hoje"])
    cards.append((nome, ult, ret_ytd, "YTD anu."))

render_kpi_row(cards)


# ─────────── barras por setor ───────────
st.markdown("---")
st.markdown("### Retorno YTD anualizado médio por setor")

col_ytd = next((c for c in df_full.columns if "YTD" in c and "%" in c), None)
if col_ytd:
    df_setor = (df_full.groupby("Setor", dropna=True)[col_ytd]
                       .mean().round(2)
                       .reset_index()
                       .sort_values(col_ytd, ascending=False))

    fig = px.bar(
        df_setor, x="Setor", y=col_ytd, text_auto=".1f",
        color=col_ytd, color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
    )
    fig.update_layout(
        height=380, xaxis_tickangle=-25, showlegend=False,
        plot_bgcolor="white", font=dict(family="Arial"),
        coloraxis_showscale=False, margin=dict(t=20, b=80),
    )
    st.plotly_chart(fig, use_container_width=True)


# ─────────── top movers ───────────
st.markdown("---")
st.markdown("### Ranking de ativos — YTD anualizado")

empresa_de = (df_full["Empresa"].to_dict()
              if "Empresa" in df_full.columns else {})
setor_de = df_full["Setor"].to_dict()

df_rank = df_full.dropna(subset=[col_ytd]).sort_values(col_ytd)
piores = df_rank.head(10)
melhores = df_rank.tail(10).iloc[::-1]


def _hover(df):
    return np.stack([
        [empresa_de.get(t, "—") for t in df.index],
        [setor_de.get(t, "—") for t in df.index],
    ], axis=-1)


fig_top = make_subplots(
    rows=1, cols=2,
    subplot_titles=("Piores YTD anualizado", "Melhores YTD anualizado"),
    horizontal_spacing=0.18,
)
fig_top.add_bar(
    x=piores[col_ytd], y=piores.index, orientation="h",
    marker_color="#6b7280", text=piores[col_ytd].round(1),
    textposition="outside", customdata=_hover(piores),
    hovertemplate="<b>%{y} — %{customdata[0]}</b><br>"
                  "Setor: %{customdata[1]}<br>"
                  "Ret YTD anu.: %{x:.2f}%<extra></extra>",
    row=1, col=1,
)
fig_top.add_bar(
    x=melhores[col_ytd], y=melhores.index, orientation="h",
    marker_color=COR_PRIMARIA, text=melhores[col_ytd].round(1),
    textposition="outside", customdata=_hover(melhores),
    hovertemplate="<b>%{y} — %{customdata[0]}</b><br>"
                  "Setor: %{customdata[1]}<br>"
                  "Ret YTD anu.: %{x:.2f}%<extra></extra>",
    row=1, col=2,
)
fig_top.update_layout(
    height=440, showlegend=False, plot_bgcolor="white",
    font=dict(family="Arial"),
)
fig_top.update_yaxes(autorange="reversed")
st.plotly_chart(fig_top, use_container_width=True)


# ─────────── scatter risco × retorno com iso-Sharpe ───────────
st.markdown("---")
st.markdown("### Risco × Retorno (iso-Sharpe a partir da Selic)")

ibov_lr_ytd = (log_returns(bench_serie.loc[datas["ini_ano_atual"]:])
               if not bench_serie.empty else pd.Series(dtype=float))
ibov_ret = retorno_anualizado(bench_serie, datas["ini_ano_atual"], datas["hoje"])
ibov_vol = vol_anualizada(ibov_lr_ytd)
ibov_sr  = sharpe(ibov_ret, ibov_vol, TAXA_LIVRE_RISCO)

vol_col = "Vol anu. %"
df_sc = df_full.dropna(subset=[vol_col, col_ytd]).copy()

fig_sc = go.Figure()
setores_unicos = sorted(df_sc["Setor"].dropna().unique())
for i, setor in enumerate(setores_unicos):
    sub = df_sc[df_sc["Setor"] == setor]
    fig_sc.add_trace(go.Scatter(
        x=sub[vol_col], y=sub[col_ytd],
        mode="markers+text", text=sub.index.str.replace(".SA", ""),
        textposition="top center",
        textfont=dict(size=8, color="#374151"),
        marker=dict(size=10, color=PALETA_SETORES[i % len(PALETA_SETORES)],
                    line=dict(width=0.5, color="white")),
        name=setor,
        hovertemplate=("<b>%{text}</b><br>"
                       f"Setor: {setor}<br>"
                       "Vol: %{x:.2f}%<br>"
                       "Ret: %{y:.2f}%<extra></extra>"),
    ))

# estrela do Ibov
if not pd.isna(ibov_vol):
    fig_sc.add_trace(go.Scatter(
        x=[ibov_vol], y=[ibov_ret],
        mode="markers+text", text=[f"Ibov (S={ibov_sr:.2f})"],
        textposition="bottom center",
        marker=dict(size=16, color="black", symbol="star"),
        showlegend=False,
        hovertemplate=(f"<b>Ibovespa</b><br>Vol: {ibov_vol:.2f}%<br>"
                       f"Ret: {ibov_ret:.2f}%<extra></extra>"),
    ))

rf_pct = TAXA_LIVRE_RISCO * 100
vol_max = float(df_sc[vol_col].max() or 60) * 1.05
vol_grid = np.linspace(0, vol_max, 50)
for s_iso, dash, color in [(0, "dot", "#9ca3af"),
                            (1, "dash", "#0a2540"),
                            (2, "dash", "#16a34a")]:
    fig_sc.add_trace(go.Scatter(
        x=vol_grid, y=rf_pct + s_iso * vol_grid,
        mode="lines",
        line=dict(dash=dash, color=color, width=1),
        name=f"S={s_iso}", showlegend=True, hoverinfo="skip",
    ))

fig_sc.update_layout(
    height=520, plot_bgcolor="white",
    font=dict(family="Arial", size=11),
    xaxis_title="Vol anualizada (%/ano)",
    yaxis_title="Ret anualizado (%/ano)",
    legend=dict(orientation="h", yanchor="top", y=-0.12,
                xanchor="center", x=0.5, font=dict(size=9)),
    margin=dict(t=20, b=80),
)
st.plotly_chart(fig_sc, use_container_width=True)


# ─────────── tabela detalhada ───────────
st.markdown("---")
st.markdown(
    f"### Detalhe por ativo — {len(df_full)} ativos · "
    f"{df_full['Setor'].nunique()} setores"
)

ORDEM_COLS = [
    "Empresa", "Setor", "Preço",
    col_ytd, vol_col, "Sharpe (YTD)", "Sortino (YTD)", "Max DD %",
    "Beta (1a)", "RSI(14)",
    "vs Máx 52s %", "vs Mín 52s %", "vs MM50 %", "vs MM200 %",
    "P/L", "P/VPA", "EV/EBITDA", "DY (%)", "ROE (%)",
    "Margem Líq (%)", "Mkt Cap (Bi)",
]
cols_existentes = [c for c in ORDEM_COLS if c in df_full.columns]
df_view = df_full[cols_existentes].sort_values(col_ytd, ascending=False)

st.dataframe(
    estilizar_df(
        df_view,
        gradient_cols=[col_ytd, "Sharpe (YTD)", "Sortino (YTD)"],
    ),
    use_container_width=True, height=600,
)

st.caption(
    "Sharpe = (Ret_anu − Selic) / Vol_anu · "
    "Sortino usa downside deviation · "
    "MM50/MM200 são log-diferenças do preço vs média móvel · "
    "Beta da janela 252d, exclui BDRs no scatter."
)
