"""
Aba 5 — Briefing Macro
=======================

Briefing diário sell-side: macro Brasil + global + crédito privado.

- Se ANTHROPIC_API_KEY estiver configurado em st.secrets ou env,
  o briefing é gerado automaticamente via Claude.
- Se não, o app entrega o prompt formatado para colar em qualquer LLM
  (incluindo Claude.ai, ChatGPT, Gemini etc).
"""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.news import (
    build_prompt_briefing, buscar_google_news, gerar_briefing,
)
from modules.ui import render_header


st.set_page_config(page_title="Briefing Macro", layout="wide", page_icon="📰")
render_header(
    "Briefing Macro — Sell-Side Diário",
    "Macro Brasil + global + crédito privado · estilo gestor ocupado",
)


# ─────────── sidebar ───────────
st.sidebar.markdown("### Configurações")
data_briefing = st.sidebar.date_input(
    "Data do briefing", value=date.today(), key="bf_data",
)
modelo = st.sidebar.selectbox(
    "Modelo Claude",
    options=["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"],
    index=1,
    key="bf_modelo",
    help="Opus = melhor qualidade · Sonnet = balance · Haiku = rápido/barato",
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Para gerar automaticamente, configure `ANTHROPIC_API_KEY` em "
    "`.streamlit/secrets.toml`:\n\n"
    "```toml\nANTHROPIC_API_KEY = \"sk-ant-...\"\n```"
)


# ─────────── gera ou expõe o prompt ───────────
data_dt = datetime.combine(data_briefing, datetime.min.time())

col1, col2 = st.columns([1, 1])
with col1:
    gerar_auto = st.button("🚀 Gerar briefing agora", type="primary",
                            use_container_width=True)
with col2:
    ver_prompt = st.button("📋 Ver/copiar o prompt cru",
                            use_container_width=True)

if gerar_auto:
    with st.spinner("Chamando o LLM..."):
        resultado = gerar_briefing(data=data_dt, modelo=modelo)

    if resultado["tipo"] == "briefing":
        st.success("Briefing gerado com Claude")
        st.markdown(resultado["conteudo"])
        st.download_button(
            label="⬇ Baixar como markdown",
            data=resultado["conteudo"].encode("utf-8"),
            file_name=f"briefing_macro_{data_briefing}.md",
            mime="text/markdown",
        )
    else:
        st.warning(
            "API key não encontrada (ou erro na chamada). Copie o prompt "
            "abaixo e cole em qualquer LLM."
        )
        st.code(resultado["conteudo"], language="markdown")

elif ver_prompt:
    prompt = build_prompt_briefing(data_dt)
    st.info("Prompt pronto para colar em qualquer LLM:")
    st.code(prompt, language="markdown")


# ─────────── feed paralelo de manchetes ───────────
st.markdown("---")
st.markdown("### Manchetes em tempo real — Macro Brasil")

queries_macro = [
    "Brasil Selic Copom",
    "Brasil PIB inflação IPCA",
    "Banco Central Brasil política monetária",
    "Brasil fiscal arcabouço Haddad",
    "Brasil dólar câmbio",
    "Brasil dívida pública NTN-B",
    "debênture emissão Brasil",
    "FIDC crédito privado Brasil",
    "M&A Brasil aquisição",
    "IFIX fundos imobiliários",
    "FII dividendos rendimento distribuição",
    "vacância lajes corporativas escritórios",
]

n_por_query = st.slider("Manchetes por tema", 2, 6, 4, key="bf_n_per_q")

cols = st.columns(3)
for i, q in enumerate(queries_macro):
    col = cols[i % 3]
    with col:
        st.markdown(f"##### 📌 {q}")
        with st.spinner(""):
            ns = buscar_google_news(q, limite=n_por_query)
        if not ns:
            st.caption("— sem resultados —")
        else:
            for n in ns:
                data_str = (n["publicado"].strftime("%d/%m")
                            if pd.notna(n["publicado"]) else "?")
                st.markdown(
                    f"<div style='font-size:12px;line-height:1.4;margin-bottom:8px'>"
                    f"<a href='{n['url']}' target='_blank' "
                    f"style='color:#0a2540;text-decoration:none;font-weight:500'>"
                    f"{n['titulo'][:110]}</a><br>"
                    f"<span style='color:#6b7280'>{n['fonte']} · {data_str}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )


st.markdown("---")
st.caption(
    "O briefing usa o prompt sell-side macro descrito na sua tese. "
    "O modelo busca notícias das últimas 24–48h e estrutura em 6 blocos. "
    "O bloco de crédito privado é o mais detalhado (4 sub-blocos: deal do dia, "
    "spreads, risco latente, posicionamento); o bloco de FIIs cobre IFIX, "
    "yields, P/VP, vacância e posicionamento tijolo vs papel."
)
