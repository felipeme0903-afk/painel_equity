"""
Configurações globais do dashboard de equity.
"""
from datetime import datetime

# Taxa livre de risco (Selic de referência, anual em decimal)
TAXA_LIVRE_RISCO = 0.1450

# Universo curado por setor (usado como fallback e como "carteira de foco")
SETORES_CURADOS = {
    "1. Energia Elétrica e Saneamento": [
        "AXIA3.SA", "EQTL3.SA", "ENGI11.SA", "SBSP3.SA", "CPFE3.SA",
        "TAEE11.SA", "EGIE3.SA", "CMIG4.SA", "ELET3.SA",
    ],
    "2. Petróleo e Combustíveis": [
        "PETR4.SA", "PETR3.SA", "PRIO3.SA", "RAIZ4.SA", "UGPA3.SA",
        "CSAN3.SA", "RECV3.SA", "VBBR3.SA",
    ],
    "3. Mineração e Siderurgia": [
        "VALE3.SA", "GGBR4.SA", "CSNA3.SA", "USIM5.SA", "CMIN3.SA",
        "GOAU4.SA", "BRAP4.SA",
    ],
    "4. Agronegócio e Alimentos": [
        "MBRF3.SA", "JBSS3.SA", "MDIA3.SA", "SLCE3.SA", "SMTO3.SA",
        "BEEF3.SA", "MRFG3.SA", "AGRO3.SA", "CAML3.SA",
    ],
    "5. Varejo e Bebidas": [
        "ABEV3.SA", "ASAI3.SA", "LREN3.SA", "CRFB3.SA", "MGLU3.SA",
        "ARZZ3.SA", "GUAR3.SA", "PCAR3.SA", "AMER3.SA", "VIIA3.SA",
    ],
    "6. Construção e Imobiliário": [
        "CYRE3.SA", "MRVE3.SA", "EZTC3.SA", "DIRR3.SA", "JHSF3.SA",
        "TEND3.SA", "TRIS3.SA", "EVEN3.SA", "MULT3.SA", "IGTI11.SA",
    ],
    "7. Telecom e Tecnologia": [
        "TIMS3.SA", "VIVT3.SA", "TOTS3.SA", "INTB3.SA", "POSI3.SA",
        "LWSA3.SA", "CASH3.SA",
    ],
    "8. Transporte e Logística": [
        "RAIL3.SA", "MOTV3.SA", "JSLG3.SA", "VAMO3.SA", "ECOR3.SA",
        "CCRO3.SA", "RENT3.SA", "AZUL4.SA", "GOLL4.SA", "STBP3.SA",
    ],
    "9. Saúde e Farmácia": [
        "RDOR3.SA", "HAPV3.SA", "FLRY3.SA", "RADL3.SA", "HYPE3.SA",
        "QUAL3.SA", "PARD3.SA", "ONCO3.SA",
    ],
    "10. Educação": [
        "CSED3.SA", "SEER3.SA", "ANIM3.SA", "YDUQ3.SA", "COGN3.SA",
    ],
    "11. Bancos e Financeiro": [
        "ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "SANB11.SA", "B3SA3.SA",
        "BPAC11.SA", "ITSA4.SA", "BBSE3.SA", "BRSR6.SA",
    ],
    "12. Seguros": [
        "BBSE3.SA", "CXSE3.SA", "PSSA3.SA", "IRBR3.SA",
    ],
    "13. Papel e Celulose": [
        "SUZB3.SA", "KLBN11.SA",
    ],
    "14. Indústria e Bens de Capital": [
        "WEGE3.SA", "EMBR3.SA", "ROMI3.SA", "POMO4.SA", "FRAS3.SA",
        "PRNR3.SA", "RANI3.SA",
    ],
    "15. BDRs Big Tech": [
        "AMZO34.SA", "AAPL34.SA", "MSFT34.SA", "GOGL34.SA", "M1TA34.SA",
        "NVDC34.SA", "TSLA34.SA",
    ],
}

# ───────── Universo de FIIs / Real Estate ─────────
# Segmentos do mercado imobiliário + gestoras + âncoras macro de referência.
FII_SEGMENTOS = {
    "Gestoras (Donos do Mercado)": ["BPAC11.SA", "PAX", "ITSA4.SA"],
    "FIIs — Shoppings":            ["XPML11.SA", "HSML11.SA", "VISC11.SA", "HGBS11.SA"],
    "FIIs — Logística":            ["BTLG11.SA", "HGLG11.SA", "XPLG11.SA", "BRCO11.SA", "PATL11.SA"],
    "FIIs — Crédito (Papel)":      ["KNCR11.SA", "RBRR11.SA", "BTCI11.SA", "CPTS11.SA", "MXRF11.SA"],
    "FIIs — Escritórios (Lajes)":  ["PVBI11.SA", "BRCR11.SA", "HGRE11.SA", "RBRP11.SA", "JSRE11.SA"],
    "FIIs — Híbridos/FOFs":        ["RBRF11.SA", "KFOF11.SA", "HFOF11.SA"],
    "Macroeconomia":               ["IFIX.SA", "^BVSP", "USDBRL=X", "GC=F", "CL=F"],
}

# Tickers que ficam mais legíveis com nome amigável na tabela.
FII_RENOMEAR = {
    "PAX":       "Pátria Investments (USD)",
    "BPAC11.SA": "BTG Pactual",
    "ITSA4.SA":  "Itaúsa",
    "IFIX.SA":   "Índice FIIs (IFIX)",
    "^BVSP":     "IBOVESPA",
    "USDBRL=X":  "Dólar",
    "GC=F":      "Ouro",
    "CL=F":      "Petróleo",
}

# Macro / referências globais
MACRO_TICKERS = {
    "^IXIC": "Nasdaq",
    "^GSPC": "S&P 500",
    "^BVSP": "Ibovespa",
    "^DJI":  "Dow Jones",
    "USDBRL=X": "USD/BRL",
    "EURBRL=X": "EUR/BRL",
    "GC=F": "Ouro",
    "BZ=F": "Petróleo Brent",
    "CL=F": "Petróleo WTI",
    "BTC-USD": "Bitcoin",
    "^TNX": "US 10Y Yield",
}

BENCHMARK = "^BVSP"

# Paleta de cores (consistente com seu painel original)
COR_PRIMARIA   = "#0a2540"
COR_SECUNDARIA = "#1d4ed8"
COR_POSITIVA   = "#16a34a"
COR_NEGATIVA   = "#dc2626"
COR_NEUTRA     = "#6b7280"

PALETA_SETORES = [
    "#1d4ed8", "#dc2626", "#16a34a", "#f59e0b", "#7c3aed",
    "#0891b2", "#db2777", "#65a30d", "#ea580c", "#475569",
    "#0f766e", "#9333ea", "#b91c1c", "#a16207", "#0e7490",
]


def datas_referencia():
    hoje = datetime.now()
    ano = hoje.year
    return {
        "hoje":           hoje,
        "ini_ano_atual":  datetime(ano, 1, 1),
        "ini_ano_ant":    datetime(ano - 1, 1, 1),
        "meio_ano_ant":   datetime(ano - 1, 7, 1),
        "ini_3y":         datetime(ano - 3, 1, 1),
    }
