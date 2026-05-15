"""
Screen de valuation: identifica ações sub/sobreprecificadas usando
Z-scores de múltiplos contra peers do mesmo setor + score composto.

Lógica:
    1. Para cada métrica de valuation (P/L, P/VPA, EV/EBITDA), calcular o
       Z-score do ativo contra os peers do mesmo setor (winsorização nos
       1% extremos para evitar outliers detonarem a média).
    2. Métricas onde "menor é melhor" (P/L, P/VPA, EV/EBITDA, P/S) entram
       com sinal invertido — Z negativo = barato.
    3. Métricas de qualidade (ROE, Margem Líq, Crescimento) entram normais
       — Z positivo = bom.
    4. Score composto = média ponderada dos Z-scores. Quanto MAIS NEGATIVO,
       mais subprecificado parece (barato com qualidade boa). MAIS POSITIVO
       = caro / qualidade ruim.

Importante: Z-score por si só NÃO é sinal de compra. É um filtro pra olhar
papéis discrepantes do peer group e gerar a tese.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# Métricas onde "menor é melhor" (barato) — Z será invertido
METRICAS_BARATO = {
    "P/L":       0.30,
    "P/VPA":     0.15,
    "EV/EBITDA": 0.30,
    "P/S":       0.10,
}

# Métricas onde "maior é melhor" (qualidade)
METRICAS_QUALIDADE = {
    "ROE (%)":               0.30,
    "Margem Líq (%)":        0.15,
    "Margem EBITDA (%)":     0.10,
    "Crescimento Receita (%)": 0.15,
    "DY (%)":                0.10,
}


def _winsorize(s: pd.Series, q: float = 0.01) -> pd.Series:
    """Limita valores aos quantis [q, 1-q]."""
    s = pd.to_numeric(s, errors="coerce")
    if s.dropna().empty:
        return s
    lo, hi = s.quantile(q), s.quantile(1 - q)
    return s.clip(lower=lo, upper=hi)


def _zscore(s: pd.Series) -> pd.Series:
    """Z-score robusto. Para séries com poucos pontos válidos retorna NaN."""
    s = _winsorize(s)
    if s.dropna().shape[0] < 3:
        return pd.Series(np.nan, index=s.index)
    mu, sd = s.mean(), s.std()
    if sd == 0 or pd.isna(sd):
        return pd.Series(np.nan, index=s.index)
    return (s - mu) / sd


def calcular_zscores_por_setor(
    df: pd.DataFrame,
    coluna_setor: str = "Setor",
) -> pd.DataFrame:
    """
    Adiciona Z-scores por setor para cada métrica + score composto.

    df: DataFrame com colunas das métricas de valuation/qualidade
        + uma coluna `Setor`.

    Retorna df enriquecido com colunas `Z_<métrica>` e `Score Composto`.
    Score < 0 → barato/quality > peers (interpretação "subprecificada")
    Score > 0 → caro/quality < peers (interpretação "sobreprecificada")
    """
    out = df.copy()
    todas_metricas = {**METRICAS_BARATO, **METRICAS_QUALIDADE}

    # Z-scores por setor
    for metrica in todas_metricas:
        if metrica not in out.columns:
            continue
        out[f"Z_{metrica}"] = (
            out.groupby(coluna_setor, group_keys=False)[metrica]
               .transform(_zscore)
        )

    # Score composto: barato (-) é bom, qualidade (+) é boa
    # → invertemos sinal das métricas de "barato" para que ambas as
    #   contribuições negativas signifiquem "boa oportunidade".
    score = pd.Series(0.0, index=out.index)
    peso_total = pd.Series(0.0, index=out.index)

    for metrica, peso in METRICAS_BARATO.items():
        col = f"Z_{metrica}"
        if col in out.columns:
            contrib = out[col] * peso   # Z baixo (barato) → score baixo
            score = score.add(contrib.fillna(0), fill_value=0)
            peso_total = peso_total.add(out[col].notna().astype(float) * peso,
                                        fill_value=0)

    for metrica, peso in METRICAS_QUALIDADE.items():
        col = f"Z_{metrica}"
        if col in out.columns:
            contrib = -out[col] * peso  # Z alto (qualidade boa) → score baixo
            score = score.add(contrib.fillna(0), fill_value=0)
            peso_total = peso_total.add(out[col].notna().astype(float) * peso,
                                        fill_value=0)

    score = (score / peso_total.replace(0, np.nan)).round(2)
    out["Score Composto"] = score

    # Classificação textual
    def classificar(s):
        if pd.isna(s):
            return "—"
        if s <= -1.0:
            return "🟢 Muito subprecificada"
        if s <= -0.4:
            return "🟢 Subprecificada"
        if s >= 1.0:
            return "🔴 Muito sobreprecificada"
        if s >= 0.4:
            return "🟡 Sobreprecificada"
        return "⚪ Neutra"

    out["Classificação"] = out["Score Composto"].apply(classificar)
    return out


def ranking_oportunidades(df_z: pd.DataFrame, top_n: int = 20,
                          tipo: str = "subprecificadas") -> pd.DataFrame:
    """
    Retorna top_n papéis classificados.

    tipo='subprecificadas' → score mais negativo
    tipo='sobreprecificadas' → score mais positivo
    """
    df = df_z.dropna(subset=["Score Composto"]).copy()
    asc = tipo == "subprecificadas"
    return df.sort_values("Score Composto", ascending=asc).head(top_n)
