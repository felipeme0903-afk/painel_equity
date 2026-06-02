"""
Aba 6 — FIIs / Real Estate
===========================

Monitor do mercado imobiliário listado: FIIs por segmento (tijolo vs papel),
gestoras e âncoras macro de referência.

Reproduz o monitor semestral original:
    - 3 snapshots de preço a cada 6 meses (12m / 6m / hoje)
    - retorno log acumulado de 1 ano
    - volatilidade anualizada (σ diário × √252)
    - resumo por segmento (retorno × risco médios)

Acrescenta visual consistente com o resto do painel:
    - KPIs das âncoras macro
    - scatter risco × retorno por segmento
    - performance base 100 por segmento vs IFIX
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

from config import FII_RENOMEAR, FII_SEGMENTOS, PALETA_SETORES
from modules.data_loader import download_precos
from modules.ui import estilizar_df, render_header, render_kpi_row


st.set_page_config(page_title="FIIs / Real Estate — B3", layout="wide", page_icon="🏢")
render_header(
    "FIIs / Real Estate — Mercado Imobiliário",
    "Tijolo vs papel · gestoras · janelas semestrais · retorno log e σ anualizados",
)

GRUPO_MACRO = "Macroeconomia"


# ─────────── sidebar ───────────
st.sidebar.markdown("### Filtros")
segmentos_sel = st.sidebar.multiselect(
    "Segmentos",
    options=list(FII_SEGMENTOS.keys()),
    default=list(FII_SEGMENTOS.keys()),
    key="fii_segmentos",
)
periodo = st.sidebar.selectbox(
    "Janela histórica de download",
    options=["1y", "2y", "3y"], index=1,
    key="fii_periodo",
    help="Os snapshots semestrais e o σ usam os últimos ~12 meses dentro desta janela.",
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Snapshots a cada 6 meses (12m / 6m / hoje). Retorno log de 1 ano = "
    "ln(P_hoje / P_12m). σ anual = desvio-padrão dos log-retornos diários × √252, "
    "calculado nos últimos 252 pregões."
)

if not segmentos_sel:
    st.warning("Selecione pelo menos um segmento.")
    st.stop()


# ─────────── carga ───────────
universo = tuple(t for s in segmentos_sel for t in FII_SEGMENTOS[s])

with st.spinner("Baixando preços..."):
    precos = download_precos(universo, period=periodo)

# mantém só colunas com histórico suficiente
colunas_validas = [c for c in precos.columns if precos[c].notna().sum() > 30]
precos = precos[colunas_validas]

if precos.empty:
    st.error("Sem dados de preços. Tente outro período.")
    st.stop()

mapa_segmento = {
    t: s for s, lista in FII_SEGMENTOS.items() for t in lista if t in colunas_validas
}


# ─────────── snapshots semestrais + métricas ───────────
hoje_ts = precos.index[-1]
datas_alvo = [hoje_ts - pd.DateOffset(months=6 * i) for i in range(3)]  # 0, 6, 12m


def _snap(data) -> pd.Series:
    idx = precos.index.get_indexer([pd.Timestamp(data)], method="nearest")[0]
    return precos.iloc[idx]


P_hoje, P_6m, P_12m = (_snap(d) for d in datas_alvo)

label_hoje = datas_alvo[0].strftime("%d/%m/%Y")
label_6m   = datas_alvo[1].strftime("%d/%m/%Y")
label_12m  = datas_alvo[2].strftime("%d/%m/%Y")

ret_1ano  = np.log(P_hoje / P_12m) * 100               # retorno log acumulado 1a (%)
log_ret   = np.log(precos / precos.shift(1))
std_anual = log_ret.tail(252).std() * np.sqrt(252) * 100  # σ anual (%)

tabela = pd.DataFrame({
    f"Preço {label_12m}":  P_12m,
    f"Preço {label_6m}":   P_6m,
    f"Preço {label_hoje}": P_hoje,
    "Ret. Log 1a (%)":     ret_1ano,
    "σ anual (%)":         std_anual,
})
tabela.index.name = "Ticker"
tabela["Segmento"] = tabela.index.map(mapa_segmento)
tabela = tabela.dropna(subset=["Segmento"])
tabela = tabela.reset_index()
tabela["Ticker"] = tabela["Ticker"].replace(FII_RENOMEAR)
tabela = tabela.set_index(["Segmento", "Ticker"]).sort_index()


# ─────────── KPIs macro ───────────
st.markdown("### Âncoras macro")
ancoras = FII_SEGMENTOS.get(GRUPO_MACRO, [])
cards = []
for tk in ancoras:
    if tk not in precos.columns:
        continue
    s = precos[tk].dropna()
    if len(s) < 2:
        continue
    nome = FII_RENOMEAR.get(tk, tk.replace(".SA", ""))
    ret_12m = float(np.log(s.iloc[-1] / _snap(datas_alvo[2])[tk]) * 100) \
        if tk in P_12m.index and not pd.isna(P_12m[tk]) else np.nan
    cards.append((nome, float(s.iloc[-1]), ret_12m, "1a log"))
if cards:
    render_kpi_row(cards)


# ─────────── tabela principal ───────────
st.markdown("---")
st.markdown("### Monitor por ativo — janelas semestrais")
st.dataframe(
    estilizar_df(tabela, gradient_cols=["Ret. Log 1a (%)"]),
    use_container_width=True, height=600,
)


# ─────────── resumo por segmento ───────────
st.markdown("---")
st.markdown("### Resumo por segmento — janela de 1 ano")

resumo = (
    tabela.reset_index()
          .groupby("Segmento")[["Ret. Log 1a (%)", "σ anual (%)"]]
          .mean()
          .rename(columns={
              "Ret. Log 1a (%)": "Retorno médio (log 1a, %)",
              "σ anual (%)":     "Risco médio (σ anual, %)",
          })
          .sort_values("Retorno médio (log 1a, %)", ascending=False)
)

col_tab, col_sc = st.columns([1, 1])
with col_tab:
    st.dataframe(
        estilizar_df(resumo, gradient_cols=["Retorno médio (log 1a, %)"]),
        use_container_width=True, height=320,
    )

with col_sc:
    df_sc = resumo.reset_index()
    fig_sc = px.scatter(
        df_sc, x="Risco médio (σ anual, %)", y="Retorno médio (log 1a, %)",
        color="Segmento", text="Segmento",
        color_discrete_sequence=PALETA_SETORES,
    )
    fig_sc.update_traces(textposition="top center",
                         textfont=dict(size=9), marker=dict(size=13))
    fig_sc.add_hline(y=0, line_dash="dot", line_color="#9ca3af")
    fig_sc.update_layout(
        height=320, plot_bgcolor="white", showlegend=False,
        font=dict(family="Arial"),
        xaxis_title="Risco (σ anual, %)", yaxis_title="Retorno (log 1a, %)",
        margin=dict(t=20, b=40),
    )
    st.plotly_chart(fig_sc, use_container_width=True)


# ─────────── performance base 100 por segmento ───────────
st.markdown("---")
st.markdown("### Performance base 100 — últimos 12 meses (média por segmento)")

ini_12m = pd.Timestamp(datas_alvo[2])
precos_jan = precos.loc[ini_12m:]
fig_perf = go.Figure()
for i, seg in enumerate(segmentos_sel):
    tickers_seg = [t for t in FII_SEGMENTOS[seg] if t in precos_jan.columns]
    if not tickers_seg:
        continue
    bloco = precos_jan[tickers_seg].dropna(how="all")
    if bloco.empty:
        continue
    norm = bloco.div(bloco.iloc[0]).mul(100).mean(axis=1)  # média do segmento
    fig_perf.add_trace(go.Scatter(
        x=norm.index, y=norm.values, mode="lines", name=seg,
        line=dict(width=2.2 if seg == GRUPO_MACRO else 1.8,
                  color=PALETA_SETORES[i % len(PALETA_SETORES)],
                  dash="dash" if seg == GRUPO_MACRO else "solid"),
        hovertemplate=f"<b>{seg}</b><br>%{{x|%d/%m/%Y}}<br>"
                      "Base 100: %{y:.2f}<extra></extra>",
    ))
fig_perf.add_hline(y=100, line_dash="dot", line_color="#9ca3af", line_width=1)
fig_perf.update_layout(
    height=460, plot_bgcolor="white", font=dict(family="Arial"),
    hovermode="x unified", yaxis_title="Base 100",
    legend=dict(orientation="h", yanchor="top", y=-0.15,
                xanchor="center", x=0.5, font=dict(size=9)),
    margin=dict(t=20, b=80),
)
st.plotly_chart(fig_perf, use_container_width=True)


st.markdown("---")
st.caption(
    "Tijolo (lajes, logística, shoppings) reage a vacância e curva de juros real; "
    "papel (FIIs de CRI) acompanha CDI/IPCA e spread de crédito. σ anual é só "
    "dispersão histórica — não captura risco de crédito nem de liquidez. "
    "Use como termômetro de momentum relativo entre segmentos, não como tese isolada."
)
