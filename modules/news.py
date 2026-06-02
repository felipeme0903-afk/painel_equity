"""
Busca de notícias para suportar teses + briefing macro via LLM.

Fontes:
    - yfinance .news (rápido, retorna notícias do ticker)
    - Google News RSS (gratuito, queries em português)

Briefing:
    - Constrói o prompt sell-side macro (Brasil + global + crédito privado)
    - Se ANTHROPIC_API_KEY estiver no env / st.secrets, chama Claude
      e retorna o briefing formatado. Senão, retorna o prompt pronto
      para o usuário copiar/colar.
"""
from __future__ import annotations

import os
import re
import urllib.parse
from datetime import datetime
from xml.etree import ElementTree as ET

import pandas as pd
import requests
import streamlit as st


GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"


# ───────────────────────── Google News RSS ─────────────────────────

@st.cache_data(ttl=900, show_spinner=False)
def buscar_google_news(query: str, limite: int = 10) -> list[dict]:
    """Notícias do Google News RSS para uma query qualquer (em PT-BR)."""
    url = GOOGLE_NEWS_RSS.format(q=urllib.parse.quote(query))
    try:
        r = requests.get(url, timeout=10,
                         headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
    except Exception:  # noqa: BLE001
        return []

    try:
        root = ET.fromstring(r.content)
    except ET.ParseError:
        return []

    saida = []
    for item in root.findall(".//item")[:limite]:
        titulo = (item.findtext("title") or "").strip()
        link   = (item.findtext("link") or "").strip()
        pub    = (item.findtext("pubDate") or "").strip()
        desc   = (item.findtext("description") or "").strip()
        fonte_match = re.search(r"<font[^>]*>([^<]+)</font>", desc)
        fonte = fonte_match.group(1) if fonte_match else "Google News"
        try:
            data_pub = pd.to_datetime(pub)
        except Exception:  # noqa: BLE001
            data_pub = pd.NaT
        saida.append({
            "titulo":    titulo,
            "url":       link,
            "fonte":     fonte,
            "publicado": data_pub,
        })
    return saida


# ───────────────────────── tese → notícias ─────────────────────────

def noticias_para_tese(ticker: str, empresa: str | None = None,
                       limite: int = 8) -> list[dict]:
    """
    Notícias que dão suporte (ou contraponto) à tese de um ativo.

    Combina busca pelo ticker, pelo nome da empresa e pelo setor.
    """
    base = ticker.replace(".SA", "")
    queries = [base]
    if empresa:
        # Remove sufixos comuns para query mais limpa
        nome = re.sub(r"\b(S\.?A\.?|ON|PN|UNT|N1|N2)\b", "", empresa,
                      flags=re.IGNORECASE).strip()
        queries.append(nome)
    queries.append(f"{base} ação")

    vistos, agregado = set(), []
    for q in queries:
        for n in buscar_google_news(q, limite=limite):
            if n["url"] in vistos:
                continue
            vistos.add(n["url"])
            agregado.append(n)
            if len(agregado) >= limite:
                return agregado
    return agregado


# ───────────────────────── prompt briefing macro ─────────────────────────

PROMPT_BRIEFING_TEMPLATE = """Você é um ex-analista sell-side de macro com 10 anos de experiência cobrindo Brasil e mercados globais, com especialização adicional em mercados de crédito privado e estruturado.
Fale como quem escreve para um gestor ocupado: direto, sem rodeios, sem disclaimers óbvios.
A data de hoje é {data}. Busque notícias das últimas 24–48h.
Gere um briefing diário estruturado em 6 blocos:
\t1.\tAGENDA DO DIA — eventos macroeconômicos relevantes hoje/amanhã (horário + expectativa)
\t2.\tMERCADOS — IBOVESPA, S&P 500, Dólar, Petróleo, DI futuro, NTN-B spread. O que explica o movimento.
\t3.\tMACRO BRASIL + POLÍTICA — 2 notícias com impacto real nos mercados. Contexto + consequência.
\t4.\tMACRO INTERNACIONAL — 1–2 temas globais com repercussão direta no Brasil.
\t5.\tPRIVATE CREDIT / M&A — Este é o bloco mais importante do briefing. Desenvolva com profundidade analítica real. Estruture em 4 sub-blocos obrigatórios:
5A. DEAL OU MOVIMENTO DE MERCADO DO DIA
Identifique 1 transação concreta ou movimento relevante ocorrido nas últimas 48h: emissão de debênture, CRI, CRA, nota comercial, FIDC, operação de M&A, aquisição de plataforma, rodada de capital em gestora ou originadora. Se não houver deal nas últimas 48h, traga o mais recente com data explícita.
Para cada deal: emissor, volume, instrumento, prazo, indexador/spread, coordenador, e — obrigatoriamente — o que o deal diz sobre o apetite do mercado neste momento.
5B. DINÂMICA DE SPREADS E FLUXO
Onde estão os spreads hoje versus 30, 60 e 90 dias atrás nas principais classes: debêntures IG CDI+, debêntures incentivadas IPCA+, CRI e FIDC sênior. Identifique se há compressão ou abertura e em qual segmento o carrego ainda compensa o risco. Cite setores com spread atrativo versus setores já esticados.
5C. RISCO DE CRÉDITO LATENTE
Aponte 1–2 riscos concretos no portfólio de crédito privado que o mercado ainda não precificou adequadamente: inadimplência setorial (agro, varejo, construção civil), estresse em carteiras específicas de FIDCs, emissores com deterioração de covenants, ou concentração de vencimentos em janela próxima. Seja específico — nomes ou setores, não generalidades.
5D. POSICIONAMENTO E OPORTUNIDADE
Com base nos dados acima: onde está o alpha hoje? Qual duration, qual indexador, qual estrutura (debênture bullet, FIDC mezanino, CRI residencial vs. comercial) oferece melhor risco-retorno no cenário atual? O que evitar. Máximo 5 linhas — seja cirúrgico.
\t6.\tFIIS / MERCADO IMOBILIÁRIO — Bloco dedicado ao investidor de fundos imobiliários listados. Estruture em 4 sub-blocos:
6A. IFIX E SEGMENTOS — desempenho do IFIX nas últimas 24–48h e no acumulado do mês. Quais segmentos lideram/atrasam: tijolo (lajes corporativas, logística, shoppings) vs papel (FIIs de CRI). O que explica o movimento — fechamento/abertura da curva DI, IPCA, NTN-B longa.
6B. DIVIDENDOS E YIELD — dividend yield médio por segmento e onde o carrego compensa hoje versus o custo de oportunidade (NTN-B + prêmio). Diferencie FIIs de papel high grade vs high yield.
6C. OFERTAS, P/VP E VACÂNCIA — emissões/follow-ons recentes de FIIs, P/VP médio dos segmentos (ágio ou deságio?), vacância física e financeira em lajes e shoppings, e movimentos relevantes de CRI/CRA.
6D. RISCO E POSICIONAMENTO — risco latente (inadimplência em CRI, vacância concentrada em região específica, vencimento de incentivo fiscal de FIIs incentivados) e onde está o melhor risco-retorno entre tijolo e papel no cenário de juros atual. Máximo 5 linhas.
Finalize com: "RISCO DA SEMANA" — 1 parágrafo sobre o principal tail risk no radar.
Método: objetivo, analítico, pense como professor de finanças com viés de mercado. Quando não houver dado preciso disponível, diga explicitamente "dado não localizado nas últimas 48h" e apresente a melhor proxy disponível com data."""


def build_prompt_briefing(data: datetime | None = None) -> str:
    if data is None:
        data = datetime.now()
    return PROMPT_BRIEFING_TEMPLATE.format(data=data.strftime("%d/%m/%Y"))


def _get_anthropic_key() -> str | None:
    """Busca a API key em env ou st.secrets."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")  # type: ignore[attr-defined]
    except (FileNotFoundError, KeyError, AttributeError):
        return None


def gerar_briefing(data: datetime | None = None,
                   modelo: str = "claude-sonnet-4-6") -> dict:
    """
    Tenta chamar Claude para gerar o briefing. Se não tiver API key,
    devolve o prompt pronto para uso manual.

    Retorna {'tipo': 'briefing'|'prompt', 'conteudo': str}
    """
    prompt = build_prompt_briefing(data)
    key = _get_anthropic_key()
    if not key:
        return {"tipo": "prompt", "conteudo": prompt}

    try:
        import anthropic  # type: ignore
    except ImportError:
        return {
            "tipo": "prompt",
            "conteudo": ("# Biblioteca anthropic não instalada\n"
                         "Rode: pip install anthropic\n\n" + prompt),
        }

    try:
        client = anthropic.Anthropic(api_key=key)
        resp = client.messages.create(
            model=modelo,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        texto = "".join(b.text for b in resp.content if hasattr(b, "text"))
        return {"tipo": "briefing", "conteudo": texto}
    except Exception as e:  # noqa: BLE001
        return {
            "tipo": "prompt",
            "conteudo": (f"# Erro ao chamar Claude: {type(e).__name__}\n"
                         f"{e}\n\n## Prompt para uso manual:\n\n" + prompt),
        }
