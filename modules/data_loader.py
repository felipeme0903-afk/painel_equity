"""
Carregamento de dados via yfinance, com cache do Streamlit, retry e fallback.

Funções principais:
    - download_precos:       baixa Close ajustado para uma lista de tickers
    - download_info:         baixa dados fundamentalistas (info dict) ticker a ticker
    - classificar_setor_yf:  classifica papéis por setor usando o campo 'sector'
    - validar_tickers:       remove tickers sem dados
"""
from __future__ import annotations

import time
import warnings
from typing import Iterable

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

warnings.filterwarnings("ignore")


# ───────────────────────── helpers ─────────────────────────

def _safe_value(info: dict, key: str):
    v = info.get(key)
    return v if v not in (None, "N/A", "", 0) else np.nan


def _download_lote(tickers: list[str], period: str, tentativas: int = 3):
    """yf.download em lote, com retry e threads desligadas."""
    erro = None
    for attempt in range(tentativas):
        try:
            df = yf.download(
                tickers, period=period, auto_adjust=True,
                threads=False, progress=False,
            )
            if df is not None and not df.empty:
                return df
        except Exception as e:  # noqa: BLE001
            erro = e
        time.sleep(1.0 * (attempt + 1))
    if erro:
        st.warning(f"Download em lote falhou: {type(erro).__name__}")
    return None


# ───────────────────────── preços ─────────────────────────

@st.cache_data(ttl=600, show_spinner=False)
def download_precos(tickers: tuple[str, ...], period: str = "2y") -> pd.DataFrame:
    """
    Baixa preços (Close ajustado) para uma tupla de tickers.

    Tupla porque listas não são hasheáveis pro cache do Streamlit.
    Retorna DataFrame com tickers em colunas.
    """
    if not tickers:
        return pd.DataFrame()
    tickers = list(tickers)

    df = _download_lote(tickers, period)
    if df is not None:
        try:
            cols0 = (df.columns.get_level_values(0)
                     if hasattr(df.columns, "get_level_values")
                     else df.columns)
            close = df["Close"] if "Close" in cols0 else pd.DataFrame()
        except Exception:  # noqa: BLE001
            close = pd.DataFrame()
    else:
        close = pd.DataFrame()

    if isinstance(close, pd.Series):
        close = close.to_frame(name=tickers[0])

    for t in tickers:
        if t not in close.columns:
            close[t] = np.nan

    faltantes = [t for t in tickers if close[t].dropna().empty]
    if faltantes:
        for t in faltantes:
            try:
                time.sleep(0.3)
                h = yf.Ticker(t).history(period=period, auto_adjust=True)
                if "Close" in h.columns and not h["Close"].empty:
                    close[t] = h["Close"]
            except Exception:  # noqa: BLE001
                pass

    return close.ffill().sort_index()


# ───────────────────────── fundamentos ─────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def download_info(ticker: str) -> dict:
    """Baixa info de um ticker. Cache por 1h."""
    for attempt in range(3):
        try:
            time.sleep(0.1)
            return yf.Ticker(ticker).info or {}
        except Exception:  # noqa: BLE001
            if attempt < 2:
                time.sleep(1.0)
    return {}


@st.cache_data(ttl=3600, show_spinner=False)
def download_fundamentos(tickers: tuple[str, ...]) -> pd.DataFrame:
    """Tabela de fundamentos para uma tupla de tickers."""
    registros = []
    for t in tickers:
        info = download_info(t)
        if not info:
            registros.append({"Ticker": t, "Empresa": t})
            continue
        registros.append({
            "Ticker": t,
            "Empresa": info.get("longName") or info.get("shortName") or t,
            "Setor_YF": info.get("sector") or "",
            "Indústria_YF": info.get("industry") or "",
            "P/L": _safe_value(info, "trailingPE"),
            "P/L Forward": _safe_value(info, "forwardPE"),
            "P/VPA": _safe_value(info, "priceToBook"),
            "EV/EBITDA": _safe_value(info, "enterpriseToEbitda"),
            "P/S": _safe_value(info, "priceToSalesTrailing12Months"),
            "DY (%)": _safe_value(info, "dividendYield"),
            "ROE (%)": _safe_value(info, "returnOnEquity"),
            "ROA (%)": _safe_value(info, "returnOnAssets"),
            "Margem Líq (%)": _safe_value(info, "profitMargins"),
            "Margem EBITDA (%)": _safe_value(info, "ebitdaMargins"),
            "Crescimento Receita (%)": _safe_value(info, "revenueGrowth"),
            "Crescimento Lucro (%)": _safe_value(info, "earningsGrowth"),
            "Dívida/Patrimônio": _safe_value(info, "debtToEquity"),
            "Mkt Cap (R$)": _safe_value(info, "marketCap"),
            "Beta_YF": _safe_value(info, "beta"),
            "Target Médio": _safe_value(info, "targetMeanPrice"),
            "Recomendação": info.get("recommendationKey", ""),
            "Volume Médio": _safe_value(info, "averageVolume"),
        })

    df = pd.DataFrame(registros).set_index("Ticker")

    # Normalização: yfinance entrega alguns em decimal, outros em pp.
    # Para % de retorno (margens, ROE, etc.) detectar e converter.
    for col in ["DY (%)", "ROE (%)", "ROA (%)", "Margem Líq (%)",
                "Margem EBITDA (%)", "Crescimento Receita (%)",
                "Crescimento Lucro (%)"]:
        if col in df.columns:
            df[col] = df[col].apply(
                lambda v: v if pd.isna(v) or abs(v) > 1 else v * 100
            )
    return df


# ───────────────────────── validação ─────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def validar_tickers(tickers: tuple[str, ...]) -> tuple[str, ...]:
    """Devolve apenas tickers que responderam ao yfinance."""
    if not tickers:
        return tuple()
    df = _download_lote(list(tickers), "5d")
    if df is None or df.empty:
        return tuple()
    try:
        cols0 = (df.columns.get_level_values(0)
                 if hasattr(df.columns, "get_level_values")
                 else df.columns)
        close = df["Close"] if "Close" in cols0 else pd.DataFrame()
    except Exception:  # noqa: BLE001
        return tuple()

    if isinstance(close, pd.Series):
        close = close.to_frame(name=list(tickers)[0])

    validos = set(close.dropna(axis=1, how="all").columns)
    return tuple(t for t in tickers if t in validos)


# ───────────────────────── notícias ─────────────────────────

@st.cache_data(ttl=900, show_spinner=False)
def buscar_noticias(ticker: str, limite: int = 8) -> list[dict]:
    """
    Notícias do ticker via yfinance.

    Retorna lista de dicts: {titulo, fonte, url, publicado, resumo}
    """
    try:
        ynews = yf.Ticker(ticker).news or []
    except Exception:  # noqa: BLE001
        ynews = []

    saida = []
    for n in ynews[:limite]:
        content = n.get("content") or n
        link = (content.get("canonicalUrl") or {}).get("url") or content.get("link", "")
        provider = (content.get("provider") or {}).get("displayName") \
            or content.get("publisher", "Yahoo Finance")
        pub_ms = content.get("pubDate") or content.get("providerPublishTime", 0)
        if isinstance(pub_ms, (int, float)) and pub_ms > 1e11:
            pub_ms = pub_ms / 1000
        try:
            pub = pd.to_datetime(pub_ms, unit="s") if isinstance(pub_ms, (int, float)) \
                else pd.to_datetime(pub_ms)
        except Exception:  # noqa: BLE001
            pub = pd.NaT
        saida.append({
            "titulo":    content.get("title", ""),
            "fonte":     provider,
            "url":       link,
            "publicado": pub,
            "resumo":    content.get("summary", ""),
        })
    return saida
