"""
Forecast estocástico de preços via Movimento Browniano Geométrico (GBM).

Modelo:
    dS_t = μ S_t dt + σ S_t dW_t

Solução analítica:
    S_T = S_0 * exp((μ - σ²/2) T + σ √T Z), Z ~ N(0,1)

Para simular trajetórias discretas:
    S_{t+1} = S_t * exp((μ - σ²/2) dt + σ √dt Z_t)

Calibração:
    - μ_hat: média dos log-retornos diários × 252  (drift anual)
    - σ_hat: std dos log-retornos diários × √252   (vol anual)

Métricas de saída por ativo:
    - Preço esperado em H dias úteis (média das trajetórias)
    - Quantis 5% / 50% / 95%
    - Retorno esperado anualizado
    - Probabilidade de retorno > 0
    - Sharpe estimado forward (μ - rf) / σ
    - Score forward = retorno esperado × P(ret>0) / vol  ← ranking
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def calibrar_gbm(serie: pd.Series, janela_dias: int = 252) -> dict:
    """
    Calibra μ e σ a partir do histórico recente (janela em dias úteis).
    Retorna dict com drift anual, vol anual, último preço.
    """
    s = serie.dropna().tail(janela_dias)
    if len(s) < 30:
        return {"mu": np.nan, "sigma": np.nan, "s0": np.nan, "n_obs": len(s)}

    lr = np.log(s / s.shift(1)).dropna()
    mu_d = lr.mean()
    sd_d = lr.std()
    return {
        "mu":    float(mu_d * 252),
        "sigma": float(sd_d * np.sqrt(252)),
        "s0":    float(s.iloc[-1]),
        "n_obs": len(s),
    }


def simular_gbm(s0: float, mu: float, sigma: float,
                horizonte_dias: int = 63,
                n_sim: int = 5_000,
                seed: int | None = 42) -> np.ndarray:
    """
    Simula `n_sim` trajetórias do GBM por `horizonte_dias` dias úteis.

    Retorna array (n_sim, horizonte_dias + 1) com S_0 na coluna 0.
    """
    rng = np.random.default_rng(seed)
    dt = 1 / 252
    drift = (mu - 0.5 * sigma ** 2) * dt
    diff  = sigma * np.sqrt(dt)

    z = rng.standard_normal((n_sim, horizonte_dias))
    incrementos = drift + diff * z
    log_paths = np.cumsum(incrementos, axis=1)
    log_paths = np.hstack([np.zeros((n_sim, 1)), log_paths])
    return s0 * np.exp(log_paths)


def metricas_forecast(serie: pd.Series, horizonte_dias: int = 63,
                      n_sim: int = 5_000, rf: float = 0.145,
                      janela_calibracao: int = 252) -> dict:
    """
    Roda a calibração + Monte Carlo e devolve métricas resumidas.

    horizonte_dias = 63 ≈ 3 meses úteis.
    """
    cal = calibrar_gbm(serie, janela_calibracao)
    if pd.isna(cal["mu"]) or pd.isna(cal["sigma"]):
        return {**cal, "ok": False}

    paths = simular_gbm(cal["s0"], cal["mu"], cal["sigma"],
                        horizonte_dias=horizonte_dias, n_sim=n_sim)
    finais = paths[:, -1]
    retornos = finais / cal["s0"] - 1

    p5, p50, p95 = np.quantile(finais, [0.05, 0.50, 0.95])
    ret_esperado = float(retornos.mean())
    prob_ganho = float((retornos > 0).mean())
    prob_ganho_5pct = float((retornos > 0.05).mean())

    # Sharpe forward = (μ - rf) / σ (anualizados)
    sharpe_fwd = (cal["mu"] - rf) / cal["sigma"] if cal["sigma"] > 0 else np.nan

    # Score forward: combina retorno esperado, probabilidade e vol
    # quanto maior, melhor.
    score = (ret_esperado * prob_ganho / max(cal["sigma"], 0.01)) \
        if cal["sigma"] > 0 else np.nan

    return {
        **cal,
        "ok":               True,
        "horizonte_dias":   horizonte_dias,
        "preco_p5":         float(p5),
        "preco_p50":        float(p50),
        "preco_p95":        float(p95),
        "ret_esperado_pct": ret_esperado * 100,
        "prob_ganho":       prob_ganho * 100,
        "prob_ganho_5pct":  prob_ganho_5pct * 100,
        "sharpe_forward":   float(sharpe_fwd),
        "score_forward":    float(score),
        "paths":            paths,
    }


def ranking_forecast(precos: pd.DataFrame, horizonte_dias: int = 63,
                     n_sim: int = 2_000, rf: float = 0.145,
                     janela_calibracao: int = 252) -> pd.DataFrame:
    """
    Aplica o forecast em cada ticker do DataFrame e devolve ranking.

    Inclui `paths` excluído do DataFrame para economizar memória.
    """
    registros = []
    for ticker in precos.columns:
        m = metricas_forecast(precos[ticker], horizonte_dias=horizonte_dias,
                              n_sim=n_sim, rf=rf,
                              janela_calibracao=janela_calibracao)
        if not m.get("ok"):
            continue
        registros.append({
            "Ticker":              ticker,
            "Preço atual":         round(m["s0"], 2),
            "μ anual %":           round(m["mu"] * 100, 2),
            "σ anual %":           round(m["sigma"] * 100, 2),
            f"Preço P50 ({horizonte_dias}d)": round(m["preco_p50"], 2),
            f"Preço P5 ({horizonte_dias}d)":  round(m["preco_p5"], 2),
            f"Preço P95 ({horizonte_dias}d)": round(m["preco_p95"], 2),
            "Ret esperado %":      round(m["ret_esperado_pct"], 2),
            "P(ret > 0) %":        round(m["prob_ganho"], 1),
            "P(ret > 5%) %":       round(m["prob_ganho_5pct"], 1),
            "Sharpe fwd":          round(m["sharpe_forward"], 2),
            "Score Forward":       round(m["score_forward"], 3),
        })
    if not registros:
        return pd.DataFrame()
    return (pd.DataFrame(registros)
              .set_index("Ticker")
              .sort_values("Score Forward", ascending=False))
