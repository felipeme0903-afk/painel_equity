"""
Universo de ações líquidas da B3 (~150 papéis mais negociados).

Fonte: tickers com volume médio relevante, agrupados por setor.
Pode ser estendido. Para "TODA a B3" usaríamos um scraper da B3 ou
um serviço como brapi.dev; aqui mantemos curado para evitar tickers
inativos / sem dados no yfinance.
"""

# Lista plana de todos os papéis líquidos da B3
B3_UNIVERSO = sorted(set([
    # Energia / Saneamento / Utilities
    "AXIA3.SA", "EQTL3.SA", "ENGI11.SA", "SBSP3.SA", "CPFE3.SA", "TAEE11.SA",
    "EGIE3.SA", "CMIG4.SA", "CMIG3.SA", "ELET3.SA", "ELET6.SA", "NEOE3.SA",
    "ENEV3.SA", "AURE3.SA", "ALUP11.SA", "SAPR11.SA", "CSMG3.SA",
    # Petróleo / Combustíveis
    "PETR4.SA", "PETR3.SA", "PRIO3.SA", "RAIZ4.SA", "UGPA3.SA", "CSAN3.SA",
    "RECV3.SA", "VBBR3.SA", "ENAT3.SA", "BRDT3.SA",
    # Mineração / Siderurgia / Metais
    "VALE3.SA", "GGBR4.SA", "GGBR3.SA", "CSNA3.SA", "USIM5.SA", "USIM3.SA",
    "CMIN3.SA", "GOAU4.SA", "GOAU3.SA", "BRAP4.SA", "BRAP3.SA", "FESA4.SA",
    # Agro / Alimentos / Bebidas
    "MBRF3.SA", "JBSS3.SA", "MDIA3.SA", "SLCE3.SA", "SMTO3.SA", "BEEF3.SA",
    "MRFG3.SA", "AGRO3.SA", "CAML3.SA", "ABEV3.SA", "TTEN3.SA", "BRFS3.SA",
    "JALL3.SA", "SOJA3.SA",
    # Varejo / Consumo
    "ASAI3.SA", "LREN3.SA", "CRFB3.SA", "MGLU3.SA", "ARZZ3.SA", "GUAR3.SA",
    "PCAR3.SA", "AMER3.SA", "VIIA3.SA", "SOMA3.SA", "PETZ3.SA", "GRND3.SA",
    "VVAR3.SA", "VULC3.SA", "ALPA4.SA", "HBSA3.SA", "CEAB3.SA", "PNVL3.SA",
    "MELK3.SA", "SBFG3.SA", "ESPA3.SA",
    # Construção / Imobiliário / Shoppings
    "CYRE3.SA", "MRVE3.SA", "EZTC3.SA", "DIRR3.SA", "JHSF3.SA", "TEND3.SA",
    "TRIS3.SA", "EVEN3.SA", "MULT3.SA", "IGTI11.SA", "BRML3.SA", "PLPL3.SA",
    "HBOR3.SA", "MTRE3.SA", "MILS3.SA", "LAVV3.SA",
    # Tecnologia / Telecom
    "TIMS3.SA", "VIVT3.SA", "TOTS3.SA", "INTB3.SA", "POSI3.SA", "LWSA3.SA",
    "CASH3.SA", "TFCO4.SA",
    # Transporte / Logística
    "RAIL3.SA", "MOTV3.SA", "JSLG3.SA", "VAMO3.SA", "ECOR3.SA", "CCRO3.SA",
    "RENT3.SA", "AZUL4.SA", "GOLL4.SA", "STBP3.SA", "POMO4.SA", "POMO3.SA",
    "LOGN3.SA", "TGMA3.SA", "PORT3.SA",
    # Saúde / Farmácia
    "RDOR3.SA", "HAPV3.SA", "FLRY3.SA", "RADL3.SA", "HYPE3.SA", "QUAL3.SA",
    "PARD3.SA", "ONCO3.SA", "BIOM3.SA", "ODPV3.SA", "DASA3.SA", "PNVL3.SA",
    "BLAU3.SA", "AALR3.SA",
    # Educação
    "CSED3.SA", "SEER3.SA", "ANIM3.SA", "YDUQ3.SA", "COGN3.SA",
    # Bancos / Financeiro
    "ITUB4.SA", "ITUB3.SA", "BBDC4.SA", "BBDC3.SA", "BBAS3.SA", "SANB11.SA",
    "B3SA3.SA", "BPAC11.SA", "ITSA4.SA", "ITSA3.SA", "BBSE3.SA", "BRSR6.SA",
    "ABCB4.SA", "BPAN4.SA", "BIDI11.SA", "BMGB4.SA", "PINE4.SA",
    # Seguros / Bolsa
    "CXSE3.SA", "PSSA3.SA", "IRBR3.SA", "WIZS3.SA",
    # Papel e Celulose
    "SUZB3.SA", "KLBN11.SA", "KLBN3.SA", "RANI3.SA",
    # Indústria / Bens de Capital
    "WEGE3.SA", "EMBR3.SA", "ROMI3.SA", "FRAS3.SA", "PRNR3.SA", "TUPY3.SA",
    "MYPK3.SA", "LEVE3.SA", "RAPT4.SA", "EALT4.SA", "RCSL4.SA",
    # Químico / Materiais
    "BRKM5.SA", "UNIP6.SA", "VITT3.SA", "DEXP3.SA",
    # Holdings / Outros
    "SIMH3.SA", "MOAR3.SA", "AERI3.SA", "CSED3.SA",
    # BDRs Big Tech (subset principal)
    "AMZO34.SA", "AAPL34.SA", "MSFT34.SA", "GOGL34.SA", "M1TA34.SA",
    "NVDC34.SA", "TSLA34.SA", "NFLX34.SA", "DISB34.SA", "JPMC34.SA",
    "BERK34.SA", "VISA34.SA", "MCDC34.SA", "COCA34.SA",
]))


# Classificação setorial (yfinance retorna em inglês; mapeamento para PT-BR)
SETOR_YF_PT = {
    "Utilities": "Energia Elétrica e Saneamento",
    "Energy": "Petróleo e Combustíveis",
    "Basic Materials": "Mineração e Siderurgia",
    "Consumer Defensive": "Agronegócio e Alimentos",
    "Consumer Cyclical": "Varejo e Consumo",
    "Real Estate": "Construção e Imobiliário",
    "Industrials": "Indústria e Logística",
    "Communication Services": "Telecom",
    "Technology": "Tecnologia",
    "Healthcare": "Saúde e Farmácia",
    "Financial Services": "Bancos e Financeiro",
}
