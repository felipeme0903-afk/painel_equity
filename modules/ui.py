"""
Helpers de UI: estilização de tabelas, cards macro, header.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from config import (
    COR_NEGATIVA, COR_POSITIVA, COR_PRIMARIA, COR_SECUNDARIA,
    TAXA_LIVRE_RISCO,
)


def render_header(titulo: str, subtitulo: str = "") -> None:
    rf_pct = TAXA_LIVRE_RISCO * 100
    sub = subtitulo or (
        f"Atualizado em {datetime.now():%d/%m/%Y %H:%M} · "
        f"Log returns anualizados · Sharpe vs Selic {rf_pct:.2f}%"
    )
    st.markdown(
        f"""
        <div style='background:linear-gradient(90deg,{COR_PRIMARIA},{COR_SECUNDARIA});
                    color:white;padding:18px 24px;border-radius:12px;
                    font-family:-apple-system,Segoe UI,Arial;margin-bottom:14px'>
          <h1 style='margin:0;font-size:22px;font-weight:600'>{titulo}</h1>
          <p style='margin:6px 0 0;opacity:.88;font-size:13px'>{sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(titulo: str, valor: float, ret_pct: float | None = None,
             sufixo: str = "") -> str:
    if ret_pct is None or pd.isna(ret_pct):
        delta = ""
    else:
        cor = COR_POSITIVA if ret_pct >= 0 else COR_NEGATIVA
        seta = "▲" if ret_pct >= 0 else "▼"
        delta = (f"<div style='color:{cor};font-size:13px;font-weight:600;"
                 f"margin-top:2px'>{seta} {ret_pct:+.2f}% {sufixo}</div>")
    return f"""
    <div style='background:white;border:1px solid #e5e7eb;border-radius:10px;
                padding:12px 16px;margin:4px;min-width:140px;display:inline-block;
                box-shadow:0 1px 3px rgba(0,0,0,.06);font-family:Arial'>
      <div style='color:#6b7280;font-size:10px;text-transform:uppercase;
                  letter-spacing:.5px'>{titulo}</div>
      <div style='font-size:18px;font-weight:700;margin-top:3px;color:#111'>
        {valor:,.2f}</div>
      {delta}
    </div>"""


def render_kpi_row(items: list[tuple[str, float, float | None, str]]) -> None:
    html = "".join(kpi_card(*item) for item in items)
    st.markdown(f"<div>{html}</div>", unsafe_allow_html=True)


def estilizar_df(df: pd.DataFrame, gradient_cols: list[str] | None = None):
    """Tabela estilizada com header escuro e (opcional) gradient em colunas numéricas."""
    fmt = {c: "{:.2f}" for c in df.select_dtypes(include="number").columns}
    styler = (df.style
              .format(fmt, na_rep="—")
              .set_properties(**{"font-size": "12px", "text-align": "right"})
              .set_table_styles([
                  {"selector": "th",
                   "props": [("background", COR_PRIMARIA), ("color", "white"),
                             ("font-size", "11px"), ("padding", "6px 10px"),
                             ("text-align", "center")]},
                  {"selector": "td", "props": [("padding", "5px 10px")]},
              ]))

    if gradient_cols:
        for col in gradient_cols:
            if col in df.columns:
                try:
                    styler = styler.background_gradient(
                        subset=[col], cmap="RdYlGn",
                    )
                except Exception:  # noqa: BLE001
                    pass

    return styler


def filtro_lateral_universo(setores: dict, key_prefix: str = "univ") -> dict:
    """Filtros padrão da sidebar: setores e market cap. Retorna dict de seleções."""
    st.sidebar.markdown("### Filtros do universo")

    setores_sel = st.sidebar.multiselect(
        "Setores",
        options=list(setores.keys()),
        default=list(setores.keys()),
        key=f"{key_prefix}_setores",
    )

    mktcap_range = st.sidebar.select_slider(
        "Market Cap mínimo (R$ Bi)",
        options=[0, 1, 5, 10, 25, 50, 100, 250, 500],
        value=0,
        key=f"{key_prefix}_mktcap",
    )

    apenas_curado = st.sidebar.checkbox(
        "Apenas universo curado (~150 mais líquidos)",
        value=True,
        key=f"{key_prefix}_curado",
        help="Desmarcando, ainda usa o curado — a B3 não expõe lista pública "
             "de tickers via yfinance.",
    )

    return {
        "setores":      setores_sel,
        "mktcap_min":   mktcap_range,
        "apenas_curado": apenas_curado,
    }
