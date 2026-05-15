"""
Métricas técnicas e de risco em log, anualizadas.

Convenções:
    - retornos log diários: ln(P_t / P_{t-1})
    - retorno anualizado:   média × 252
    - vol anualizada:       std × √252
    - Sharpe:               (R_anual - Rf) / Vol_anual, com Rf em decimal
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ───────────────────────── primitivas ─────────────────────────

def log_returns(serie: pd.Series) -> pd.Series:
    return np.log(serie / serie.shift(1)).dropna()


def retorno_anualizado(serie: pd.Series, data_ini=None, data_fim=None) -> float:
    """Retorno log anualizado (em %)."""
    s = serie.dropna()
    if data_ini is not None:
        s = s.loc[pd.Timestamp(data_ini):]
    if data_fim is not None:
        s = s.loc[:pd.Timestamp(data_fim)]
    if len(s) < 2:
        return np.nan
    lr = log_returns(s)
    if lr.empty:
        return np.nan
    return float(lr.mean() * 252 * 100)


def vol_anualizada(log_ret: pd.Series) -> float:
    if log_ret.empty or len(log_ret) < 5:
        return np.nan
    return float(log_ret.std() * np.sqrt(252) * 100)


def sharpe(ret_anual_pct: float, vol_anual_pct: float, rf: float) -> float:
    """Sharpe = (R - Rf) / vol. Inputs em %, Rf em decimal."""
    if pd.isna(ret_anual_pct) or pd.isna(vol_anual_pct) or vol_anual_pct <= 0:
        return np.nan
    return float((ret_anual_pct - rf * 100) / vol_anual_pct)


def sortino(log_ret: pd.Series, rf_diario: float = 0.0) -> float:
    """Sortino = excess_return / downside_dev. Anualizado."""
    if log_ret.empty:
        return np.nan
    excess = log_ret - rf_diario
    downside = excess[excess < 0]
    if downside.empty:
        return np.nan
    return float(excess.mean() / downside.std() * np.sqrt(252))


def max_drawdown(serie: pd.Series) -> float:
    """Maximum drawdown da série (em %, negativo)."""
    s = serie.dropna()
    if len(s) < 2:
        return np.nan
    pico = s.cummax()
    dd = (s / pico - 1) * 100
    return float(dd.min())


def beta(ret_ativo: pd.Series, ret_bench: pd.Series, n_obs: int = 252) -> float:
    """Beta da janela dos n_obs dias úteis mais recentes."""
    ret_a = ret_ativo.tail(n_obs)
    ret_b = ret_bench.reindex(ret_a.index)
    df = pd.concat([ret_a, ret_b], axis=1).dropna()
    if len(df) < 60:
        return np.nan
    cov = np.cov(df.iloc[:, 0], df.iloc[:, 1])
    if cov[1, 1] <= 0:
        return np.nan
    return float(cov[0, 1] / cov[1, 1])


def rsi(serie: pd.Series, periodo: int = 14) -> float:
    """RSI atual (último valor)."""
    delta = serie.diff()
    ganho = delta.clip(lower=0).ewm(com=periodo - 1, min_periods=periodo).mean()
    perda = (-delta.clip(upper=0)).ewm(com=periodo - 1, min_periods=periodo).mean()
    rs = ganho / perda
    return float((100 - 100 / (1 + rs)).iloc[-1])


# ───────────────────────── tabela técnica/risco ─────────────────────────

def tabela_tecnica(precos: pd.DataFrame, bench_log_ret: pd.Series,
                   rf: float, datas: dict) -> pd.DataFrame:
    """
    Métricas técnicas e de risco para cada ticker em `precos`.

    Args:
        precos:        DataFrame com tickers em colunas.
        bench_log_ret: Série de log-returns do benchmark.
        rf:            Taxa livre de risco (decimal anual).
        datas:         dict com keys 'hoje', 'ini_ano_atual', 'ini_ano_ant', 'meio_ano_ant'.

    Returns:
        DataFrame indexado por Ticker.
    """
    hoje_ts = precos.index[-1]
    ini_ytd = pd.Timestamp(datas["ini_ano_atual"])

    registros = []
    for ticker in precos.columns:
        serie = precos[ticker].dropna()
        if len(serie) < 30:
            continue

        p_atual    = serie.iloc[-1]
        p_52w_max  = serie.tail(252).max()
        p_52w_min  = serie.tail(252).min()
        mm50       = serie.tail(50).mean()
        mm200      = serie.tail(200).mean() if len(serie) >= 200 else np.nan
        s_ytd      = serie.loc[ini_ytd:]
        lr_ytd     = log_returns(s_ytd) if len(s_ytd) > 2 else pd.Series(dtype=float)
        lr_diario  = log_returns(serie)

        ret_anual_ytd = retorno_anualizado(serie, ini_ytd, hoje_ts)
        vol_anual_ytd = vol_anualizada(lr_ytd)
        sr            = sharpe(ret_anual_ytd, vol_anual_ytd, rf)
        sortino_ytd   = sortino(lr_ytd, rf_diario=rf / 252)

        registros.append({
            "Ticker":                  ticker,
            "Preço":                   round(p_atual, 2),
            f"Ret YTD ({datas['ini_ano_atual'].year}) %": round(ret_anual_ytd, 2) if not pd.isna(ret_anual_ytd) else np.nan,
            f"Ret H1 ({datas['ini_ano_ant'].year}) %":    round(retorno_anualizado(serie, datas["ini_ano_ant"], datas["meio_ano_ant"]), 2),
            f"Ret 12m+ ({datas['ini_ano_ant'].year}+) %": round(retorno_anualizado(serie, datas["ini_ano_ant"], hoje_ts), 2),
            "Vol anu. %":              round(vol_anual_ytd, 2) if not pd.isna(vol_anual_ytd) else np.nan,
            "Sharpe (YTD)":            round(sr, 2) if not pd.isna(sr) else np.nan,
            "Sortino (YTD)":           round(sortino_ytd, 2) if not pd.isna(sortino_ytd) else np.nan,
            "Max DD %":                round(max_drawdown(serie.loc[ini_ytd:]), 2),
            "Beta (1a)":               round(beta(lr_diario, bench_log_ret, 252), 2),
            "RSI(14)":                 round(rsi(serie), 1),
            "vs Máx 52s %":            round(np.log(p_atual / p_52w_max) * 100, 2) if p_52w_max > 0 else np.nan,
            "vs Mín 52s %":            round(np.log(p_atual / p_52w_min) * 100, 2) if p_52w_min > 0 else np.nan,
            "vs MM50 %":               round(np.log(p_atual / mm50) * 100, 2) if mm50 > 0 else np.nan,
            "vs MM200 %":              round(np.log(p_atual / mm200) * 100, 2) if mm200 and mm200 > 0 else np.nan,
        })

    return pd.DataFrame(registros).set_index("Ticker")
