"""Gera o relatório técnico em PDF do trabalho (reportlab)."""
import json
import sys
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path("/home/ndryl/Desktop/Faculdade/trabalho")
FIG = ROOT / "outputs/figuras"
TAB = ROOT / "outputs/tabelas"
SAIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "outputs/relatorio_tecnico.pdf"
M = json.load(open(ROOT / "outputs/metricas.json"))

# ------------------------------------------------------------------ fontes e estilos
FD = "/usr/share/fonts/truetype/dejavu/"
for nome, arq in [("Sans", "DejaVuSans.ttf"), ("Sans-B", "DejaVuSans-Bold.ttf"),
                  ("Sans-I", "DejaVuSans-Oblique.ttf"), ("Sans-BI", "DejaVuSans-BoldOblique.ttf"),
                  ("Serif", "DejaVuSerif.ttf"), ("Serif-B", "DejaVuSerif-Bold.ttf"),
                  ("Serif-I", "DejaVuSerif-Italic.ttf"), ("Serif-BI", "DejaVuSerif-BoldItalic.ttf"),
                  ("Mono", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(nome, FD + arq))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-B", italic="Serif-I", boldItalic="Serif-BI")
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans-I", boldItalic="Sans-BI")

AZUL = colors.HexColor("#257de0")
AZUL_CLARO = colors.HexColor("#eaf2fc")
LARANJA = colors.HexColor("#f47230")
LARANJA_CLARO = colors.HexColor("#fff1e8")
CINZA = colors.HexColor("#bdbdbd")
CINZA_CLARO = colors.HexColor("#f5f5f5")
TEXTO = colors.HexColor("#222222")

S = {}
S["body"] = ParagraphStyle("body", fontName="Serif", fontSize=10, leading=14.5, alignment=TA_JUSTIFY,
                           textColor=TEXTO, spaceAfter=6)
S["esq"] = ParagraphStyle("esq", parent=S["body"], alignment=TA_LEFT)
S["bullet"] = ParagraphStyle("bullet", parent=S["body"], leftIndent=14, bulletIndent=3, spaceAfter=3)
S["h1"] = ParagraphStyle("h1", fontName="Sans-B", fontSize=16, leading=20, textColor=AZUL,
                         spaceBefore=4, spaceAfter=10)
S["h2"] = ParagraphStyle("h2", fontName="Sans-B", fontSize=12, leading=15, textColor=TEXTO,
                         spaceBefore=10, spaceAfter=5)
S["h3"] = ParagraphStyle("h3", fontName="Sans-B", fontSize=10.5, leading=13, textColor=TEXTO,
                         spaceBefore=7, spaceAfter=3)
S["formula"] = ParagraphStyle("formula", fontName="Serif", fontSize=10.5, leading=16, alignment=TA_CENTER,
                              spaceBefore=3, spaceAfter=7)
S["caption"] = ParagraphStyle("caption", fontName="Sans-I", fontSize=8.5, leading=11, alignment=TA_CENTER,
                              textColor=colors.HexColor("#555555"), spaceBefore=2, spaceAfter=10)
S["cell"] = ParagraphStyle("cell", fontName="Sans", fontSize=8.2, leading=10.4, alignment=TA_LEFT)
S["cellh"] = ParagraphStyle("cellh", parent=S["cell"], fontName="Sans-B", textColor=colors.white)
S["box"] = ParagraphStyle("box", parent=S["body"], fontSize=9.5, leading=13.5, spaceAfter=0)
S["code"] = ParagraphStyle("code", fontName="Mono", fontSize=8, leading=10.5, leftIndent=8,
                           backColor=CINZA_CLARO, borderPadding=5, spaceBefore=4, spaceAfter=9)
S["toc1"] = ParagraphStyle("toc1", fontName="Sans-B", fontSize=10.5, leading=15, leftIndent=0)
S["toc2"] = ParagraphStyle("toc2", fontName="Sans", fontSize=9.5, leading=13, leftIndent=16)

story = []


def P(t, s="body"):
    story.append(Paragraph(t, S[s]))


def B(*itens):
    for t in itens:
        story.append(Paragraph(t, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 3))


def F(t):
    story.append(Paragraph(t, S["formula"]))


def H1(t):
    story.append(PageBreak())
    p = Paragraph(t, S["h1"]); p._toc = (0, t)
    story.append(p)


def H2(t):
    story.append(CondPageBreak(3.5 * cm))
    p = Paragraph(t, S["h2"]); p._toc = (1, t)
    story.append(p)


def H3(t):
    story.append(CondPageBreak(2.5 * cm))
    P(t, "h3")


LARG = A4[0] - 4.2 * cm


def FIGURA(arq, legenda, largura=1.0):
    w, h = PILImage.open(FIG / arq).size
    W = LARG * largura
    story.append(KeepTogether([Image(str(FIG / arq), width=W, height=W * h / w),
                               Paragraph(legenda, S["caption"])]))


def TABELA(linhas, larguras=None, legenda=None, destaque=None, junto=True):
    dados = [[Paragraph(str(c), S["cellh"]) for c in linhas[0]]]
    dados += [[Paragraph(str(c), S["cell"]) for c in l] for l in linhas[1:]]
    if larguras:
        larguras = [LARG * x for x in larguras]
    t = Table(dados, colWidths=larguras, repeatRows=1, hAlign="CENTER")
    est = [("BACKGROUND", (0, 0), (-1, 0), AZUL),
           ("VALIGN", (0, 0), (-1, -1), "TOP"),
           ("LINEBELOW", (0, 0), (-1, -1), 0.4, CINZA),
           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CINZA_CLARO]),
           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    for r in destaque or []:
        est.append(("BACKGROUND", (0, r), (-1, r), LARANJA_CLARO))
    t.setStyle(TableStyle(est))
    bloco = [t]
    if legenda:
        bloco.append(Paragraph(legenda, S["caption"]))
    else:
        bloco.append(Spacer(1, 8))
    story.extend(bloco) if not junto else story.append(KeepTogether(bloco))


def CAIXA(t, cor=AZUL_CLARO, borda=AZUL):
    tb = Table([[Paragraph(t, S["box"])]], colWidths=[LARG])
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), cor), ("LINEBEFORE", (0, 0), (0, -1), 3, borda),
                            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.append(tb)
    story.append(Spacer(1, 8))


def CODIGO(t):
    story.append(Paragraph(t.replace("\n", "<br/>").replace("  ", "&nbsp;&nbsp;"), S["code"]))


def br(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def mil(x):
    return f"{int(x):,}".replace(",", ".")


# ------------------------------------------------------------------ tabelas de resultados
dados = M["dados"]
loo = pd.read_csv(TAB / "recomendador_loo_geral.csv")
opme = pd.read_csv(TAB / "recomendador_loo_opme.csv")
sop = pd.read_csv(TAB / "recomendador_so_principal.csv")
apr = pd.read_csv(TAB / "apriori_vs_fpgrowth.csv")
sens = pd.read_csv(TAB / "sensibilidade_contagem.csv")
embd = pd.read_csv(TAB / "embedding_dimensoes.csv")
proj = pd.read_csv(TAB / "projecoes_2d_trustworthiness.csv")
clm = pd.read_csv(TAB / "clusters_metricas.csv")
lnk = pd.read_csv(TAB / "hierarquico_linkages.csv")
est = pd.read_csv(TAB / "clusters_estabilidade.csv")
hcm = pd.read_csv(TAB / "hospitais_clusters_metricas.csv")
ano = pd.read_csv(TAB / "anomalias_injecao.csv")
viz = pd.read_csv(TAB / "embedding_vizinhos_exemplo.csv", dtype=str)
rr = M["regras"]
lac = M["hospitais_lacunas"]
DBF = pd.DataFrame(json.load(open(Path(__file__).parent / "dbf_tamanhos.json")))


def _resumo(t):
    d = DBF[DBF.tipo == t]
    return {"n": len(d), "dbc": d.dbc_bytes.sum(), "dbf": d.dbf_bytes.sum(), "reg": d.registros.sum(),
            "cols": int(d.colunas.mode()[0]), "bytes_reg": int(d.bytes_registro.mode()[0])}


DB_RD, DB_SP = _resumo("RD"), _resumo("SP")


def gb(b, d=1):
    return f"{b / 1e9:.{d}f} GB".replace(".", ",")

# ================================================================== CAPA
story.append(Spacer(1, 3.2 * cm))
story.append(Paragraph("Aprendizado Não Supervisionado · Trabalho final",
                       ParagraphStyle("k", fontName="Sans", fontSize=10.5, textColor=AZUL)))
story.append(Spacer(1, 0.4 * cm))
story.append(Paragraph("Padrões de co-faturamento de procedimentos SIGTAP e OPME no SUS",
                       ParagraphStyle("t", fontName="Sans-B", fontSize=24, leading=30, textColor=TEXTO)))
story.append(Spacer(1, 0.4 * cm))
story.append(Paragraph("Regras de associação, embedding, redução de dimensionalidade e clusterização "
                       "para alertar o faturista hospitalar sobre itens possivelmente não faturados",
                       ParagraphStyle("st", fontName="Sans", fontSize=13, leading=18,
                                      textColor=colors.HexColor("#555555"))))
story.append(Spacer(1, 1.2 * cm))
TABELA([["Base de dados", "Escala"],
        ["SIH/SUS (RD + SP), 9 estados do Nordeste, jan/2024 – dez/2025",
         f"{mil(dados['aihs'])} internações (AIHs)"],
        ["Lançamentos (AIH × procedimento/OPME)", f"{mil(dados['pares_aih_item'])}"],
        ["Hospitais", f"{mil(dados['hospitais'])}"],
        ["Itens distintos / modelados / OPME modeladas",
         f"{mil(dados['itens_distintos'])} / {mil(dados['itens_modelo'])} / {dados['itens_opme_modelo']}"],
        ["Tabela de referência", "SIGTAP, competência 12/2025"]], larguras=[0.62, 0.38])
story.append(Spacer(1, 1.6 * cm))
story.append(Paragraph("Dezembro de 2026", ParagraphStyle("d", fontName="Sans", fontSize=10,
                                                         textColor=colors.HexColor("#555555"))))

# ================================================================== SUMÁRIO
story.append(PageBreak())
story.append(Paragraph("Sumário", S["h1"]))
toc = TableOfContents()
toc.levelStyles = [S["toc1"], S["toc2"]]
story.append(toc)

# ================================================================== RESUMO
H1("Resumo")
P(f"Este trabalho investiga, sem nenhum rótulo, <b>quais procedimentos e materiais especiais (OPME) "
  f"costumam ser faturados juntos</b> nas internações do SUS. A partir de {mil(dados['aihs'])} contas "
  f"hospitalares (AIHs) de {mil(dados['hospitais'])} hospitais do Nordeste em 2024–2025, foram "
  "aplicadas as principais famílias de técnicas não supervisionadas:")
B("<b>regras de associação</b> (Apriori e FP-Growth), para descobrir combinações frequentes;",
  "<b>embedding</b> dos itens por fatoração da matriz PPMI com SVD, a versão explícita do word2vec;",
  "<b>redução de dimensionalidade</b> (PCA, SVD truncado, t-SNE e UMAP);",
  "<b>clusterização</b> de itens e de hospitais (K-Means, hierárquico, GMM, DBSCAN, HDBSCAN e Louvain);",
  "<b>detecção de anomalias</b> (Isolation Forest e LOF).")
P("O resultado prático é um <b>alerta explicável para o faturista</b>: dado o que já foi lançado numa "
  "conta, o sistema mostra o que o mercado costuma faturar junto, com a evidência (\"em 41% das contas "
  "com esta cirurgia também se fatura esta haste femoral\"). Avaliado em contas do segundo semestre de "
  f"2025, nunca vistas no treino, o alerta recupera o item escondido entre as 5 primeiras sugestões em "
  f"<b>{br(loo.iloc[0]['HitRate@5']*100,0)}%</b> dos casos, contra {br(loo.iloc[2]['HitRate@5']*100,0)}% "
  f"de um baseline de popularidade. Para OPME, o acerto é de {br(opme.iloc[0]['HitRate@5']*100,0)}%, "
  "e o baseline nunca acerta.")
P("O achado central da clusterização é que <b>a hierarquia oficial do SIGTAP não descreve como os itens "
  "são usados</b>: no espaço do embedding ela tem silhueta negativa (−0,15), enquanto o K-Means atinge "
  "0,46. Os grupos descobertos são \"pacotes de cuidado\" que misturam cirurgia, OPME, exames e diárias, "
  "que é justamente a informação de que o faturista precisa.")
CAIXA("<b>Uso ético.</b> Os alertas indicam o que <i>costuma</i> ser faturado junto. Só o prontuário "
      "confirma se o item foi realizado. A ferramenta serve para recuperar receita legítima e evitar glosa, "
      "nunca para incluir na conta itens não realizados.", LARANJA_CLARO, LARANJA)

# ================================================================== 1. PROBLEMÁTICA
H1("1. Problemática")
H2("1.1 Como um hospital fatura uma internação no SUS")
P("Cada internação no SUS gera uma <b>AIH</b> (Autorização de Internação Hospitalar). Nela, o hospital "
  "lança um <b>procedimento principal</b> (por exemplo, \"tratamento cirúrgico de fratura "
  "transtrocanteriana\") e uma série de <b>itens secundários</b>: outros procedimentos, exames, diárias, "
  "anestesia e, quando há implante, as <b>OPME</b> (Órteses, Próteses e Materiais Especiais: placas, "
  "parafusos, hastes, stents, cateteres). Cada item é identificado por um código de 10 dígitos da "
  "<b>Tabela SIGTAP</b>, que tem milhares de códigos e define valores e regras de compatibilidade.")
P("Quem monta a conta é o <b>faturista</b>, a partir do prontuário. É um trabalho manual, repetitivo e "
  "sujeito a dois tipos de erro:")
B("<b>sub-faturamento:</b> um item realizado não é lançado (uma OPME usada, um exame, a anestesia). "
  "O hospital simplesmente deixa de receber;",
  "<b>inconsistência:</b> a conta fica atípica para aquele procedimento, o que aumenta o risco de "
  "glosa (recusa do pagamento) e de auditoria.")
H2("1.2 Por que a tabela oficial não resolve")
P("O SIGTAP diz o que é <b>permitido</b> (compatibilidades entre principal e secundários), mas não o que "
  "é <b>usual</b>. Saber que uma placa \"é compatível\" com uma cirurgia de fêmur não diz que, na prática, "
  "ela aparece em 37% dessas contas, e que a sua ausência merece uma conferência. Essa informação existe, "
  "mas está espalhada em milhões de contas públicas.")
H2("1.3 Pergunta de pesquisa")
CAIXA("<b>Hoje faturo o procedimento X. Comparado com o mercado, o procedimento X geralmente é faturado "
      "com a OPME Y e o procedimento secundário K?</b> Se sim, a ausência de Y ou K na minha conta é um "
      "sinal para conferir o prontuário.")
H2("1.4 Por que é um problema não supervisionado")
P("Não existe uma base rotulada dizendo \"esta conta está incompleta\" ou \"este item foi esquecido\". "
  "O que existe são <b>transações</b>: conjuntos de itens que aparecem juntos. O conhecimento precisa "
  "ser <b>descoberto na estrutura dos dados</b>, sem variável-alvo. É o cenário clássico de "
  "aprendizado não supervisionado:")
B("descobrir <b>associações</b> (o que vem com o quê);",
  "aprender uma <b>representação</b> dos itens (embedding) a partir do contexto em que aparecem;",
  "<b>agrupar</b> itens e hospitais semelhantes;",
  "detectar contas <b>atípicas</b> (anomalias).")
P("A ausência de rótulos também muda a forma de avaliar. Sem acurácia contra uma resposta conhecida, a "
  "avaliação usa <b>métricas internas</b> (coesão e separação), <b>referências externas</b> (a própria "
  "hierarquia SIGTAP), <b>protocolos de esconder e recuperar</b> (leave-one-out) e <b>anomalias "
  "sintéticas injetadas</b>. A seção 9 detalha cada método.")

# ================================================================== 2. SOLUÇÃO
H1("2. Solução proposta")
P("A solução é um pipeline em Python que vai do dado bruto do DATASUS até um protótipo de alerta. "
  "Cada etapa responde a uma pergunta e usa uma família de técnicas da disciplina:")
TABELA([["Etapa", "Pergunta respondida", "Técnicas"],
        ["1. Dados", "Quais itens estão em cada conta?", "SIH/SUS RD+SP, SIGTAP, matriz esparsa AIH × item"],
        ["2. Regras de associação", "O que costuma ser faturado junto?", "contagem exata XᵀX, FP-Growth, Apriori"],
        ["3. Alerta (recomendador)", "O que falta nesta conta?", "ranking por regras, avaliação leave-one-out"],
        ["4. Embedding", "Que itens são \"parecidos\" no uso?", "PPMI + SVD truncado (≈ word2vec)"],
        ["5. Redução de dimensionalidade", "Quantas dimensões o problema tem? Como visualizar?",
         "PCA, SVD, t-SNE, UMAP"],
        ["6. Clusterização de itens", "Quais são os \"pacotes de cuidado\"?",
         "K-Means, hierárquico, GMM, DBSCAN, HDBSCAN, Louvain"],
        ["7. Clusterização de hospitais", "Com quem comparar cada hospital?", "Hellinger + PCA + K-Means/Ward/GMM"],
        ["8. Lacunas hospital × pares", "Que itens este hospital fatura menos que os pares?",
         "taxas, escore-z, potencial em R$"],
        ["9. Anomalias", "Que contas são atípicas?", "Isolation Forest, LOF, injeção sintética"]],
       larguras=[0.25, 0.37, 0.38], legenda="Tabela 1. Etapas do pipeline.")
P("O código está organizado em módulos (<font name='Mono' size='8.5'>src/dados.py</font>, "
  "<font name='Mono' size='8.5'>cestas.py</font>, <font name='Mono' size='8.5'>regras.py</font>, "
  "<font name='Mono' size='8.5'>recomendador.py</font>, <font name='Mono' size='8.5'>clusters.py</font>, "
  "<font name='Mono' size='8.5'>hospital.py</font>, <font name='Mono' size='8.5'>anomalias.py</font>, "
  "<font name='Mono' size='8.5'>alerta.py</font>) e roda de ponta a ponta com um comando, em cerca de 13 "
  "minutos depois que os dados estão preparados. Os resultados ficam no notebook "
  "<font name='Mono' size='8.5'>trabalho_nao_supervisionado.ipynb</font>, e o alerta tem um protótipo "
  "interativo em Streamlit (<font name='Mono' size='8.5'>app.py</font>) com duas telas: a conta "
  "individual e o hospital comparado ao mercado.")

# ================================================================== 3. DATASET E MINERAÇÃO DOS DADOS
H1("3. O dataset e o processo de mineração dos dados")
P("Esta seção descreve a base em detalhe: de onde vem, quanto ocupa, quantos registros tem, qual é o "
  "espaço amostral e como os dados brutos foram transformados, passo a passo, até as transações "
  "usadas pelos algoritmos.")
H2("3.1 Fontes")
B("<b>SIH/SUS – RD</b> (AIH Reduzida): uma linha por AIH, com hospital (CNES), procedimento principal, "
  "diagnóstico (CID), competência (mês de faturamento), idade, sexo, dias de permanência, óbito, "
  "complexidade e valores (total, serviços hospitalares, serviços profissionais e OPME).",
  "<b>SIH/SUS – SP</b> (Serviços Profissionais): uma linha por ato faturado dentro da AIH, com o código "
  "SIGTAP do item, a quantidade e o valor. É daqui que sai o conteúdo de cada conta.",
  "<b>SIGTAP</b> (Tabela Unificada, competências 12/2024 e 12/2025): nomes dos procedimentos, hierarquia "
  "grupo → subgrupo → forma de organização e a tabela de compatibilidades entre principal e "
  "secundários (1 = compatível, 2 = incompatível/excludente, 3 = concomitante).")
P("Tudo é público e foi baixado do FTP do DATASUS: <font name='Mono' size='8.5'>ftp.datasus.gov.br/"
  "dissemin/publicos/SIHSUS/200801_/Dados</font> (SIH) e <font name='Mono' size='8.5'>ftp2.datasus.gov.br/"
  "pub/sistemas/tup/downloads</font> (SIGTAP). Cada arquivo do SIH corresponde a um tipo (RD ou SP), uma "
  "UF e um mês: RDBA2403.dbc é o arquivo RD da Bahia de março de 2024.", "esq")

H2("3.2 Tamanho do dataset")
TABELA([["Camada", "Arquivos", "Tamanho", "Registros"],
        ["SIH bruto compactado (.dbc), RD", mil(DB_RD["n"]), gb(DB_RD["dbc"]), mil(DB_RD["reg"]) + " linhas (AIHs)"],
        ["SIH bruto compactado (.dbc), SP", mil(DB_SP["n"]), gb(DB_SP["dbc"]), mil(DB_SP["reg"]) + " linhas (atos)"],
        ["<b>SIH bruto total, compactado</b>", mil(DB_RD["n"] + DB_SP["n"]), "<b>" + gb(DB_RD["dbc"] + DB_SP["dbc"]) + "</b>",
         mil(DB_RD["reg"] + DB_SP["reg"]) + " linhas"],
        ["<b>SIH bruto total, descompactado (.dbf)</b>", mil(DB_RD["n"] + DB_SP["n"]),
         "<b>" + gb(DB_RD["dbf"] + DB_SP["dbf"]) + "</b>", "idem"],
        ["SIGTAP (2 competências)", "2 zips, ~50 tabelas", "4,1 MB zip / 64 MB texto",
         "4.957 procedimentos; 12.133 compatibilidades"],
        ["Processado: aih.parquet", "1", gb(150971374, 2), f"{mil(dados['aihs'])} AIHs × 15 colunas"],
        ["Processado: itens.parquet", "1", gb(290373655, 2), f"{mil(dados['pares_aih_item'])} pares AIH–item × 5 colunas"],
        ["Resultado: regras_uteis.parquet", "1", gb(55483319, 2), f"{mil(rr['regras_uteis'])} regras × 22 colunas"]],
       larguras=[0.33, 0.14, 0.2, 0.33], destaque=[4],
       legenda="Tabela 2. Tamanho da base em cada camada (1 GB = 10<super>9</super> bytes). "
       "Os DBF descompactados nunca ficam todos no disco: cada um é lido e apagado em seguida.")
P(f"O dado bruto soma <b>{gb(DB_RD['dbc'] + DB_SP['dbc'])} compactados e {gb(DB_RD['dbf'] + DB_SP['dbf'])} "
  f"descompactados</b>, com <b>{mil(DB_RD['reg'] + DB_SP['reg'])} registros</b>, sendo "
  f"{mil(DB_SP['reg'])} atos faturados. O formato DBF tem largura fixa: cada linha do SP ocupa "
  f"{DB_SP['bytes_reg']} bytes em {DB_SP['cols']} colunas, e cada linha do RD ocupa {DB_RD['bytes_reg']} bytes "
  f"em {DB_RD['cols']} colunas, das quais o projeto usa 16 do RD e 4 do SP. Depois da limpeza e da "
  "conversão para Parquet (colunar e comprimido), a base de trabalho cai para <b>cerca de 0,44 GB</b>, "
  f"uma redução de ~{br((DB_RD['dbf'] + DB_SP['dbf']) / (150971374 + 290373655), 0)} vezes.")
P(f"Das {mil(DB_RD['reg'])} linhas brutas do RD, {mil(dados['aihs'])} são AIHs normais e únicas: "
  f"{mil(DB_RD['reg'] - dados['aihs'])} eram AIHs de continuação (IDENT 5) ou reapresentações. Dos "
  f"{mil(DB_SP['reg'])} atos do SP, a agregação por (AIH, item) resulta em {mil(dados['pares_aih_item'])} "
  "pares distintos (3.5).")
uf = dados["aihs_por_uf"]
TABELA([["UF"] + list(uf.keys()) + ["Total"],
        ["AIHs (mil)"] + [mil(v / 1000) for v in uf.values()] + [mil(dados["aihs"] / 1000)]],
       legenda="Tabela 3. Internações por estado no período (jan/2024 – dez/2025).")
H3("Estatísticas descritivas das internações")
TABELA([["Variável", "Média", "Mediana", "P25", "P75", "Máximo"],
        ["Valor total da AIH (R$)", "1.510", "610", "339", "1.084", "262.028"],
        ["Dias de permanência", "5,0", "3", "1", "6", "358"],
        ["Idade (anos)", "40,7", "38", "22", "60", "99"],
        ["Itens distintos por AIH", br(dados["itens_por_aih_media"], 1), "—", "—", "—", "—"]],
       larguras=[0.3, 0.14, 0.14, 0.14, 0.14, 0.14],
       legenda="Tabela 4. Perfil das 7,4 milhões de internações. O valor total faturado no período foi de "
       "R$ 11,2 bilhões.")

H2("3.3 Espaço amostral")
P("No vocabulário da estatística, o <b>espaço amostral</b> é o conjunto de todos os resultados possíveis "
  "do experimento. Aqui o \"experimento\" é observar uma internação e anotar quais itens foram "
  "faturados nela. Formalmente:")
B(f"<b>População / unidade de observação:</b> as AIHs normais (IDENT = 1) do SUS nos 9 estados do "
  f"Nordeste, competências 01/2024 a 12/2025. Foram observadas <b>todas</b> elas, n = {mil(dados['aihs'])}: "
  "um censo do período, e não uma amostra.",
  f"<b>Universo de itens:</b> I = {{i<sub>1</sub>, …, i<sub>V</sub>}}, com V = {mil(dados['itens_modelo'])} "
  f"códigos SIGTAP após o filtro de frequência ({mil(dados['itens_distintos'])} antes do filtro).",
  "<b>Espaço amostral de cada transação:</b> Ω = <i>P</i>(I), o conjunto das partes de I (todos os seus subconjuntos). Cada "
  "conta é um ponto de Ω, ou, de forma equivalente, um vetor binário em {0, 1}<super>V</super>.")
P("O tamanho desse espaço explica por que a mineração precisa de algoritmos cuidadosos:")
TABELA([["Objeto", "Quantidade possível", "Quantidade observada"],
        ["Contas possíveis (|Ω| = 2<super>V</super>)", "2<super>2.572</super> ≈ 10<super>774</super>",
         f"{mil(dados['aihs'])} contas"],
        ["Pares de itens", "V(V−1)/2 = 3.306.306", "106.534 pares com lift ≥ 2 e ≥ 30 contas"],
        ["Trios de itens", "≈ 2,8 bilhões", f"{mil(rr['regras_uteis_2_antecedentes'])} regras de 2 antecedentes"],
        ["Regras A → C com |A| ≤ 2", "≈ 8,5 bilhões", f"{mil(rr['regras_uteis'])} regras úteis"],
        ["Células da matriz AIH × item", "19,0 bilhões", f"{mil(dados['pares_aih_item'])} não nulas (0,33%)"]],
       larguras=[0.33, 0.3, 0.37],
       legenda="Tabela 5. O espaço de busca e o que de fato aparece nos dados.")
P("Enumerar todas as combinações é impossível. O que torna o problema tratável é a <b>esparsidade</b>: "
  "uma conta tem em média 8 itens entre 2.572, e a propriedade Apriori garante que, se um conjunto é "
  "raro, todos os que o contêm também são. Isso permite podar quase todo o espaço.")
H3("Amostras usadas em cada etapa")
P("A base inteira foi usada sempre que o cálculo era exato e cabia em memória. Amostras aleatórias "
  "(semente fixa 42, reprodutíveis) só foram usadas onde o algoritmo é caro e a amostra não "
  "compromete o resultado:")
TABELA([["Etapa", "Base usada", "Tamanho", "Por quê"],
        ["Regras de 1 antecedente", "treino inteiro", f"{mil(dados['aihs_treino'])} AIHs", "contagem exata via XᵀX em blocos"],
        ["Regras de 2 antecedentes (FP-Growth)", "amostra do treino", "300.000 AIHs", "FP-Growth em 1 milhão esgotou a RAM"],
        ["Apriori × FP-Growth", "amostras do treino", "10, 25 e 50 mil AIHs", "o Apriori padrão estoura acima disso"],
        ["Avaliação do alerta", "amostra do teste", "100.000 AIHs", "custo do ranking conta a conta"],
        ["Embedding, PCA, clusters de itens", "base inteira", f"{mil(dados['aihs'])} AIHs", "co-ocorrência exata"],
        ["Estabilidade (bootstrap)", "amostra + 10 reamostras", "1.000.000 AIHs cada", "refazer o embedding 10 vezes"],
        ["Hospitais e lacunas", "base inteira", "1.399 hospitais com ≥ 300 AIHs", "contagens exatas por hospital"],
        ["Anomalias", "amostra do teste", "60.000 AIHs", "LOF tem custo quadrático em vizinhos"]],
       larguras=[0.27, 0.19, 0.22, 0.32], legenda="Tabela 6. Base ou amostra usada em cada etapa.")

H2("3.4 Divisão temporal treino × teste")
P(f"As regras são aprendidas com as competências até junho/2025 (<b>treino</b>: {mil(dados['aihs_treino'])} "
  f"AIHs, 74%) e avaliadas em julho–dezembro/2025 (<b>teste</b>: {mil(dados['aihs_teste'])} AIHs, 26%). "
  "A divisão temporal, e não aleatória, simula o uso real: aprende-se com o passado e alerta-se sobre "
  "contas futuras. Ela também expõe o modelo a mudanças de prática e de tabela ao longo do tempo.")

H2("3.5 O processo de mineração de dados")
P("O trabalho segue as etapas clássicas do processo de descoberta de conhecimento em bases de dados "
  "(KDD, Fayyad et al., 1996): seleção, pré-processamento, transformação, mineração e "
  "interpretação/avaliação.")
TABELA([["Etapa KDD", "O que foi feito", "Saída"],
        ["1. Seleção", "recorte Nordeste 2024–2025; download dos 432 arquivos RD/SP e da SIGTAP",
         f"{gb(DB_RD['dbc'] + DB_SP['dbc'])} de DBC"],
        ["2. Pré-processamento", "descompactação, leitura vetorizada, limpeza, filtros e deduplicação",
         "AIHs válidas e seus itens"],
        ["3. Transformação", "agregação AIH × item, vocabulário, codificação compacta, matriz esparsa, PPMI",
         "transações, X, C = XᵀX, PPMI"],
        ["4. Mineração", "regras, embedding, redução, clusterização, anomalias", "regras, vetores, clusters, escores"],
        ["5. Interpretação e avaliação", "métricas, baselines, comparação com SIGTAP, alerta", "notebook, relatório, app"]],
       larguras=[0.2, 0.55, 0.25], legenda="Tabela 7. O pipeline nas etapas do KDD.")
H3("Etapa 1: seleção e extração")
P("Um script baixa por FTP os 216 pares RD/SP (9 UFs × 24 meses). Cada par é processado de forma "
  "independente, em 3 processos paralelos, e o resultado parcial é gravado em disco. Se o processo "
  "for interrompido, ele recomeça do ponto onde parou (o processamento é <i>idempotente</i>).")
H3("Etapa 2: pré-processamento e limpeza")
B("<b>Descompactação</b> DBC → DBF (biblioteca datasus-dbc). O DBF temporário é apagado logo após a "
  f"leitura, então o disco nunca guarda os {gb(DB_RD['dbf'] + DB_SP['dbf'])} descompactados de uma vez.",
  "<b>Leitura vetorizada:</b> o DBF é um arquivo de registros de largura fixa. O leitor próprio mapeia o "
  "arquivo em memória (<i>numpy.memmap</i>) como uma matriz n × bytes_por_registro e recorta só as "
  "colunas necessárias, sem criar um objeto Python por linha. Isso foi muito mais rápido e econômico "
  "que as bibliotecas usuais.",
  "<b>Filtro de tipo de AIH:</b> só AIHs com IDENT = 1 (normais). As de tipo 5 (continuação de longa "
  "permanência) repetiriam a mesma internação.",
  "<b>Conversão de tipos:</b> textos em latin-1 decodificados; códigos para inteiros; valores para números, "
  "com ausentes tratados.",
  "<b>Integridade referencial:</b> atos do SP sem código válido ou cuja AIH não está no RD filtrado são "
  "descartados.",
  "<b>Deduplicação:</b> AIHs repetidas entre competências (reapresentação) são mantidas só na primeira "
  "ocorrência.")
H3("Etapa 3: transformação")
B("<b>Agregação AIH × item:</b> um mesmo código pode ser lançado várias vezes na mesma conta (por "
  f"exemplo, várias diárias). As linhas são somadas por par (AIH, item), resultando em {mil(dados['pares_aih_item'])} "
  "pares, com quantidade e valor somados. Para as transações importa só a <b>presença</b> do item.",
  "<b>Marcação do principal:</b> cada par recebe a indicação de se o item é o procedimento principal "
  "da AIH.",
  "<b>Consolidação:</b> as 432 partes viram dois arquivos Parquet (aih e itens), escritos em "
  "<i>row groups</i> para permitir leitura em partes.",
  f"<b>Vocabulário:</b> só entram itens presentes em pelo menos 30 AIHs (de {mil(dados['itens_distintos'])} "
  f"para {mil(dados['itens_modelo'])} códigos).",
  "<b>Codificação compacta:</b> na memória, a posição da AIH vira int32, o código do item vira categoria "
  "int16 e o valor vira float32 (11 bytes por par). Com isso, os 62 milhões de pares ocupam ~0,7 GB, contra vários GB com os tipos padrão.",
  "<b>Matriz esparsa e co-ocorrência:</b> as transações viram a matriz binária X (CSR) e a matriz de "
  "co-ocorrência C = XᵀX, calculada em blocos (seção 6.3). C é a base comum das regras de 1 "
  "antecedente, do PMI do embedding e do grafo do Louvain.",
  "<b>Junção com o SIGTAP:</b> nomes, grupo/subgrupo, marcação de OPME (grupo 07) e status de "
  "compatibilidade para cada par principal–item.")
H3("Etapa 4: mineração")
P("Sobre as transações e a matriz de co-ocorrência rodam as cinco famílias de técnicas, descritas nas "
  "próximas seções:")
B("<b>regras de associação</b> (seção 4): pares exatos por XᵀX + FP-Growth para trios;",
  "<b>embedding</b> (seção 6): PPMI + SVD truncado;",
  "<b>redução de dimensionalidade</b> (seção 7): PCA, t-SNE e UMAP;",
  "<b>clusterização</b> (seções 8 e 10): itens e hospitais;",
  "<b>anomalias</b> (seção 11): Isolation Forest e LOF.")
H3("Etapa 5: interpretação e avaliação")
P("Cada resultado é avaliado com métricas próprias (seção 9), comparado a baselines e à hierarquia "
  "SIGTAP e traduzido em artefatos de uso: o alerta explicável por conta, a tabela de lacunas por "
  "hospital e a lista de contas atípicas. O pipeline completo, a partir dos Parquet, roda em "
  "<b>12,6 minutos</b> com pico de <b>3,1 GB de RAM</b>.")

# ================================================================== 4. REGRAS
H1("4. Regras de associação")
H2("4.1 Conceito")
P("Uma regra <b>A → C</b> diz que contas que contêm o conjunto de itens A (o <i>antecedente</i>) "
  "tendem a conter também o item C (o <i>consequente</i>). Exemplo: {cirurgia de fratura "
  "transtrocanteriana} → {placa com parafuso deslizante}. Com N contas, a força da regra é medida por "
  "várias métricas, todas calculadas a partir de três contagens: N(A), N(C) e N(A∪C).")
H2("4.2 Métricas calculadas")
TABELA([["Métrica", "Fórmula", "Interpretação"],
        ["Suporte", "s(A→C) = N(A∪C) / N", "Fração das contas em que a regra aparece. Mede relevância."],
        ["Confiança", "conf = s(A∪C) / s(A)", "P(C | A): das contas com A, quantas têm C. É o \"em X% das contas\" do alerta."],
        ["Lift", "lift = conf / s(C)", "Quanto A aumenta a chance de C em relação ao acaso. 1 = independência."],
        ["Leverage", "s(A∪C) − s(A)·s(C)", "Diferença absoluta entre o observado e o esperado sob independência."],
        ["Convicção", "(1 − s(C)) / (1 − conf)", "Quanto a regra erraria menos que o acaso; ∞ para regras sem exceção."],
        ["Zhang", "(conf(A→C) − conf(¬A→C)) / máx(·)", "Associação normalizada em [−1, 1], robusta a itens muito frequentes."],
        ["Jaccard", "s(A∪C) / (s(A) + s(C) − s(A∪C))", "Sobreposição entre as contas com A e as contas com C."],
        ["Certeza", "(conf − s(C)) / (1 − s(C))", "Ganho relativo de confiança sobre o acaso."],
        ["Kulczynski", "½ [P(C|A) + P(A|C)]", "Média das duas confianças; neutra ao número de contas sem A nem C."]],
       larguras=[0.14, 0.33, 0.53], legenda="Tabela 8. As nove métricas de regras implementadas. "
       "Os valores foram conferidos contra a biblioteca mlxtend, com diferença zero.")
P("O <b>lift</b> é a métrica mais importante para o alerta. Itens genéricos, como hemograma e diárias, "
  "têm confiança alta com quase tudo, porque aparecem em quase toda conta, mas lift próximo de 1. "
  "Uma OPME específica tem confiança menor, mas lift de centenas: é exatamente ela que o faturista "
  "pode esquecer.")
H2("4.3 Apriori × FP-Growth")
P("Os dois algoritmos clássicos encontram os mesmos <b>itemsets frequentes</b> (conjuntos com suporte "
  "acima de um mínimo); a diferença está em como fazem isso:")
B("<b>Apriori</b> gera candidatos nível a nível. Os itemsets de tamanho k+1 são formados juntando os "
  "frequentes de tamanho k, e cada candidato é contado na base. Usa a <i>propriedade Apriori</i>: se "
  "um conjunto é infrequente, todos os seus superconjuntos também são, o que permite podar a busca. "
  "O custo está na explosão de candidatos e nas várias passagens pela base. A implementação padrão "
  "materializa uma matriz booleana transações × candidatos.",
  "<b>FP-Growth</b> comprime a base numa árvore de prefixos (FP-tree), em que contas com itens em comum "
  "compartilham ramos. Depois minera essa árvore recursivamente, sem gerar candidatos. Faz duas "
  "passagens pela base.")
P("Os três algoritmos foram comparados em amostras de 10, 25 e 50 mil contas, cada um num subprocesso "
  "separado e vigiado por um \"cão de guarda\" que media a memória (RSS) e encerrava o processo acima "
  "de 1,5 GB:")
linhas = [["Algoritmo", "AIHs", "Itemsets", "Tempo (s)", "Pico de memória (MB)", "Observação"]]
for _, r in apr.iterrows():
    linhas.append([r.algoritmo, mil(r.n_transacoes), "—" if pd.isna(r.itemsets) else mil(r.itemsets),
                   "—" if pd.isna(r.segundos) else br(r.segundos, 1),
                   "—" if pd.isna(r.pico_memoria_MB) else br(r.pico_memoria_MB, 0),
                   "" if pd.isna(r.observacao) else r.observacao])
TABELA(linhas, larguras=[0.2, 0.09, 0.1, 0.1, 0.17, 0.34], destaque=[4, 7],
       legenda="Tabela 9. Apriori × FP-Growth (suporte mínimo 0,5%). Os três encontram exatamente os "
       "mesmos itemsets.")
FIGURA("02b_apriori_vs_fpgrowth.png", "Figura 1. Tempo e memória dos três algoritmos.")
P("O <b>Apriori padrão</b> usou 750 MB com só 10 mil contas e estourou o teto com 25 mil: é inviável "
  "nesta escala. A versão <i>low_memory</i>, que conta os candidatos sem materializar a matriz, foi a "
  "mais rápida e econômica neste suporte. O FP-Growth fica no meio, mas escala melhor quando o "
  "suporte mínimo é baixo (muitos candidatos), que é o caso das regras com OPME, raras por natureza.")
H2("4.4 Estratégia adotada: contagem exata + FP-Growth")
P("Rodar qualquer dos algoritmos nos 5,5 milhões de contas de treino não cabe em 7 GB de RAM. A solução "
  "foi dividir o problema:")
B("<b>Regras com 1 antecedente (A → C): contagem exata na base inteira.</b> Com a matriz binária X "
  "(contas × itens), o produto <b>XᵀX</b> dá, numa única operação esparsa, N(A∪C) para todos os pares "
  "de itens, e a diagonal dá N(A). O produto é somado em blocos de 2 milhões de contas, então a "
  "memória fica constante.",
  "<b>Regras com 2 antecedentes ({A, B} → C): FP-Growth numa amostra de 300 mil contas</b> do treino, "
  "com contagem mínima de 30 contas por trio.")
P("Filtros finais: confiança ≥ 0,3 e lift ≥ 1,5. Cada regra também é anotada com o status SIGTAP "
  "(compatível, incompatível ou sem regra explícita); regras que o SIGTAP declara incompatíveis nunca "
  "são sugeridas.")
H2("4.5 Resultados")
TABELA([["Indicador", "Valor"],
        ["Itemsets frequentes na amostra (FP-Growth)", mil(rr["itemsets_frequentes_amostra"])],
        ["Regras úteis (confiança ≥ 0,3 e lift ≥ 1,5)", mil(rr["regras_uteis"])],
        ["… com 1 antecedente (exatas)", mil(rr["regras_uteis_1_antecedente"])],
        ["… com 2 antecedentes", mil(rr["regras_uteis_2_antecedentes"])],
        ["… cujo consequente é uma OPME", mil(rr["regras_uteis_consequente_opme"])],
        ["Lift mediano / confiança mediana", "6,8 / 0,58"]],
       larguras=[0.7, 0.3], legenda="Tabela 10. Regras mineradas.")
FIGURA("02_regras_suporte_confianca.png", "Figura 2. Suporte × confiança das regras; a cor indica o lift. "
       "As regras mais úteis para o alerta têm suporte baixo e lift alto.", 0.62)
P("<b>Análise de sensibilidade.</b> A contagem mínima de co-ocorrência do par variou de 1.000 a 30 contas. "
  "Reduzir o limite aumenta o número de regras e a cobertura, com ganho pequeno mas consistente de "
  "acerto, principalmente para OPME (de 49% para 53%). O limite de 30 foi mantido.")
TABELA([["Contagem mínima", "Nº de regras", "HitRate@5 geral", "MRR geral", "HitRate@5 OPME", "MRR OPME"]] +
       [[mil(r.contagem_min), mil(r.n_regras), br(r["HitRate@5_geral"]), br(r.MRR_geral),
         br(r["HitRate@5_opme"]), br(r.MRR_opme)] for _, r in sens.iterrows()],
       legenda="Tabela 11. Sensibilidade à contagem mínima (regras de 1 antecedente).")

# ================================================================== 5. ALERTA
H1("5. O alerta e sua avaliação")
H2("5.1 Como o alerta funciona")
P("Dada uma conta com itens {i<sub>1</sub>, …, i<sub>m</sub>}, o sistema busca todas as regras cujo "
  "antecedente está contido na conta (subconjuntos de 1 ou 2 itens) e cujo consequente ainda não "
  "foi lançado. Descarta as incompatíveis segundo o SIGTAP e as pouco específicas (lift abaixo de 3, "
  "ajustável na tela). Depois ordena por confiança e lift e mostra uma frase explicável:")
CAIXA("<i>Em 89% das contas com 0411010034 (operação cesariana) o mercado também fatura 0417010010 "
      "(anestesia obstétrica p/ cesariana). Verifique se foi realizado/utilizado.</i>")
P("Exemplo para a cirurgia de fratura transtrocanteriana: o alerta sugere a diária de acompanhante "
  "de idoso, a radiografia de bacia e, em seguida, a <b>haste femoral curta</b> (OPME, lift 420) e a "
  "<b>placa com parafuso deslizante</b> (OPME, lift 398), ambas compatíveis segundo o SIGTAP.")
H2("5.2 Protocolos de avaliação")
P("Como não há rótulo de \"item esquecido\", o esquecimento é <b>simulado</b> em contas reais do período "
  "de teste (100 mil contas):")
B("<b>Leave-one-out geral:</b> remove-se um item aleatório da conta, e o modelo, vendo o resto, precisa "
  "recuperá-lo.",
  "<b>Leave-one-out OPME:</b> o item removido é sempre uma OPME. É o caso de maior valor financeiro.",
  "<b>Só o principal:</b> o modelo vê apenas o procedimento principal e tenta reconstruir todos os "
  "secundários. É o cenário mais difícil, de conta \"em branco\".")
P("Dois <b>baselines</b> servem de comparação: a <b>popularidade</b> (sugere sempre os itens mais "
  "frequentes) e a <b>co-ocorrência com 1 item</b> (só regras de 1 antecedente).")
H2("5.3 Métricas de ranking")
P("Seja R<sub>k</sub> a lista com as k primeiras sugestões e T o conjunto de itens escondidos:")
TABELA([["Métrica", "Definição", "Leitura"],
        ["HitRate@k", "1 se algum item de T está em R<sub>k</sub>, média nas contas",
         "\"O item certo apareceu entre as k primeiras sugestões?\""],
        ["Precision@k", "|R<sub>k</sub> ∩ T| / k", "Fração das sugestões que estavam certas."],
        ["Recall@k", "|R<sub>k</sub> ∩ T| / |T|", "Fração dos itens escondidos que foram recuperados."],
        ["F1@k", "2·P·R / (P + R)", "Média harmônica de precisão e revocação."],
        ["MRR", "média de 1 / posição do 1º acerto", "Premia acertar no topo: 1ª posição vale 1; 2ª vale 0,5."],
        ["NDCG@k", "Σ rel<sub>i</sub> / log<sub>2</sub>(i+1), normalizado pelo ideal",
         "Qualidade do ordenamento, com desconto logarítmico pela posição."],
        ["Cobertura", "itens distintos sugeridos / vocabulário", "Diversidade: o modelo usa o catálogo ou repete sempre os mesmos?"],
        ["% compatível SIGTAP", "sugestões com compatibilidade explícita", "Sanidade: nenhuma sugestão pode ser incompatível."]],
       larguras=[0.16, 0.38, 0.46], legenda="Tabela 12. Métricas de avaliação do alerta.")
H2("5.4 Resultados")
linhas = [["Modelo", "HitRate@1", "HitRate@5", "HitRate@10", "MRR", "NDCG@5", "Cobertura"]]
for _, r in loo.iterrows():
    linhas.append([r.modelo, br(r["HitRate@1"]), br(r["HitRate@5"]), br(r["HitRate@10"]), br(r.MRR),
                   br(r["NDCG@5"]), br(r.cobertura_catalogo)])
TABELA(linhas, larguras=[0.31, 0.11, 0.11, 0.12, 0.1, 0.11, 0.14], destaque=[1],
       legenda=f"Tabela 13. Leave-one-out geral ({mil(loo.iloc[0].n_casos)} contas de teste).")
linhas = [["Modelo", "HitRate@1", "HitRate@5", "HitRate@10", "MRR"]]
for _, r in opme.iterrows():
    linhas.append([r.modelo, br(r["HitRate@1"]), br(r["HitRate@5"]), br(r["HitRate@10"]), br(r.MRR)])
TABELA(linhas, larguras=[0.4, 0.15, 0.15, 0.15, 0.15], destaque=[1],
       legenda=f"Tabela 14. Leave-one-out OPME ({mil(opme.iloc[0].n_casos)} contas com OPME).")
FIGURA("03_recomendador_geral.png", "Figura 3. HitRate@k no leave-one-out geral.", 0.68)
FIGURA("04_recomendador_opme.png", "Figura 4. HitRate@k no leave-one-out de OPME. A popularidade nunca "
       "sugere OPME, porque nenhuma está entre os itens mais frequentes.", 0.68)
linhas = [["Modelo", "Precision@5", "Recall@5", "F1@5", "Precision@10", "Recall@10"]]
for _, r in sop.iterrows():
    linhas.append([r.modelo, br(r["Precision@5"]), br(r["Recall@5"]), br(r["F1@5"]), br(r["Precision@10"]),
                   br(r["Recall@10"])])
TABELA(linhas, larguras=[0.35, 0.13, 0.13, 0.13, 0.13, 0.13],
       legenda="Tabela 15. Cenário \"só o principal\".")
H3("Interpretação")
B(f"No <b>leave-one-out geral</b> as regras acertam o item escondido no top-5 em "
  f"{br(loo.iloc[0]['HitRate@5']*100,0)}% das contas, contra {br(loo.iloc[2]['HitRate@5']*100,0)}% da "
  f"popularidade, com MRR de {br(loo.iloc[0].MRR,2)} contra {br(loo.iloc[2].MRR,2)}. As regras de 2 "
  "antecedentes acrescentam cerca de 3 pontos sobre a co-ocorrência simples.",
  "Para <b>OPME</b>, as regras acertam em ~53%; a popularidade, nunca. A OPME certa aparece em 1º lugar "
  "em 39% dos casos.",
  "No cenário <b>só o principal</b>, a popularidade é ligeiramente melhor (Precision@5 0,36 contra 0,32). "
  "Isso é esperado: o filtro de lift elimina de propósito os itens onipresentes (diárias, exames de "
  "rotina), que reaparecem em qualquer conta e inflam a precisão. Para achar o item <i>específico</i> "
  "esquecido, que é o objetivo do alerta, as regras são claramente melhores.",
  "Nenhuma sugestão foi incompatível segundo o SIGTAP. Apenas ~2,5% tinham compatibilidade explícita; "
  "o restante não tem regra na tabela, o que reforça que o SIGTAP não descreve o uso real.",
  "Em Sergipe sozinho o HitRate@5 era 69%. No Nordeste inteiro, com 1.706 hospitais, as práticas "
  "variam muito mais. Isso motivou a clusterização de hospitais (seção 10).")

# ================================================================== 6. EMBEDDING
H1("6. Embedding dos itens")
P("Regras de associação tratam cada item como um símbolo isolado: sabem que a placa vem com a cirurgia, "
  "mas não sabem que a placa e a haste são \"parecidas\". Um <b>embedding</b> resolve isso: representa "
  "cada item como um <b>vetor de números reais</b> num espaço de poucas dimensões, de modo que itens "
  "usados em contextos semelhantes fiquem <b>próximos</b>. Esse espaço é a base da clusterização, da "
  "visualização e da detecção de anomalias.")
H2("6.1 A ideia: hipótese distribucional")
P("Em processamento de linguagem vale a <b>hipótese distribucional</b> (Harris, 1954; Firth, 1957): "
  "<i>\"conhece-se uma palavra pela companhia que ela mantém\"</i>. Palavras que aparecem rodeadas das "
  "mesmas palavras têm significados parecidos. O word2vec aprende vetores de palavras com essa ideia.")
P("A analogia com o faturamento é direta:")
TABELA([["Linguagem", "Faturamento hospitalar"],
        ["palavra", "item SIGTAP (procedimento, exame, OPME, diária)"],
        ["frase / janela de contexto", "conta (AIH)"],
        ["vocabulário", f"{mil(dados['itens_modelo'])} itens com ≥ 30 AIHs"],
        ["corpus", f"{mil(dados['aihs'])} contas"],
        ["\"rei\" e \"rainha\" aparecem com as mesmas palavras", "placa e haste femoral aparecem com as mesmas cirurgias e exames"]],
       larguras=[0.45, 0.55], legenda="Tabela 16. Itens como palavras, contas como frases.")
P("Uma diferença importante: numa conta a ordem dos itens não importa. Por isso o contexto de um item é "
  "<b>a conta inteira</b>, e não uma janela de palavras vizinhas.")
H2("6.2 Passo 1: matriz de incidência")
P(f"Monta-se a matriz binária esparsa <b>X</b>, de dimensão n<sub>AIH</sub> × V = "
  f"{mil(dados['aihs'])} × {mil(dados['itens_modelo'])}, em que X<sub>a,i</sub> = 1 se o item i foi "
  "faturado na conta a. Ela tem cerca de 62 milhões de valores 1 entre 19 bilhões de células "
  "(densidade de 0,3%), por isso é guardada em formato esparso (CSR), que armazena só as posições "
  "não nulas.")
H2("6.3 Passo 2: matriz de co-ocorrência")
F("<b>C</b> = <b>X</b><super>T</super><b>X</b>  (V × V)")
P("C<sub>ij</sub> é o número de contas em que os itens i e j aparecem juntos, e a diagonal C<sub>ii</sub> "
  "é a frequência do item i. Para o embedding a diagonal é zerada: um item não é contexto de si mesmo. "
  "Uma matriz V × V com 2.572 itens tem 6,6 milhões de células, pequena o bastante para caber em "
  "memória mesmo densa.")
P("<b>Cálculo em blocos.</b> Montar X inteira e multiplicar de uma vez não cabia na RAM. O produto é "
  "decomposto como soma sobre blocos de contas, já que cada conta contribui independentemente:")
F("<b>X</b><super>T</super><b>X</b> = Σ<sub>b</sub> <b>X</b><sub>b</sub><super>T</super> <b>X</b><sub>b</sub>")
P("São blocos de 2 milhões de lançamentos, sempre cortados <b>na fronteira entre contas</b>. Se uma "
  "conta fosse partida entre dois blocos, os pares entre as duas metades se perderiam e os pares "
  "dentro de cada metade seriam contados duas vezes. Esse erro de fato ocorreu numa versão "
  "intermediária e foi detectado comparando o resultado com o produto exato numa amostra de 200 mil "
  "contas (seção 12). Na versão final, a diferença máxima é zero.")
H2("6.4 Passo 3: PMI e PPMI")
P("Contagens brutas são uma péssima medida de semelhança. O hemograma co-ocorre com quase tudo porque "
  "está em quase toda conta, não porque tenha relação especial com algum item. É preciso comparar o "
  "observado com o <b>esperado sob independência</b>. É o que faz a <b>informação mútua pontual (PMI)</b>:")
F("PMI(i, j) = log [ P(i, j) / ( P(i) · P(j) ) ] = log [ C<sub>ij</sub> · T / ( C<sub>i·</sub> · C<sub>·j</sub> ) ]")
P("onde C<sub>i·</sub> = Σ<sub>j</sub> C<sub>ij</sub> é a soma da linha (quantas co-ocorrências o item i "
  "tem no total), C<sub>·j</sub> é a soma da coluna e T = Σ<sub>ij</sub> C<sub>ij</sub> é o total de "
  "pares. A leitura é simples:")
B("<b>PMI &gt; 0:</b> i e j aparecem juntos mais do que o acaso prevê (associação);",
  "<b>PMI = 0:</b> independência;",
  "<b>PMI &lt; 0:</b> aparecem juntos menos do que o acaso (exclusão).")
P("O PMI é o <b>logaritmo do lift</b> da seção 4, calculado sobre os pares e não sobre as contas. "
  "O embedding e as regras olham para a mesma grandeza, com propósitos diferentes.")
P("Usa-se a <b>PPMI</b> (PMI positiva):")
F("PPMI(i, j) = máx( PMI(i, j), 0 )")
P("Há dois motivos. Primeiro, valores negativos são pouco confiáveis com contagens pequenas: a ausência "
  "de um par raro pode ser acaso, e o log de contagens próximas de zero tende a −∞. Segundo, zerar os "
  "negativos e os pares nunca observados mantém a matriz <b>esparsa</b>. A matriz PPMI final tem "
  "2.572 × 2.572 e só guarda as associações positivas.")
H2("6.5 Passo 4: fatoração por SVD truncado")
P("Cada linha da PPMI já é uma representação do item: um vetor de 2.572 dimensões que diz a força da "
  "associação com cada outro item. Mas esses vetores são longos, esparsos e ruidosos. Itens "
  "parecidos podem nem compartilhar colunas não nulas: duas placas diferentes associadas a cirurgias "
  "\"irmãs\" podem não ter um único parceiro em comum. A <b>decomposição em valores singulares (SVD)</b> "
  "resolve isso:")
F("<b>M</b><sub>PPMI</sub> = <b>U Σ V</b><super>T</super>   ≈   <b>U</b><sub>d</sub> <b>Σ</b><sub>d</sub> "
  "<b>V</b><sub>d</sub><super>T</super>")
P("<b>U</b> e <b>V</b> têm colunas ortonormais, e <b>Σ</b> é diagonal com os valores singulares em ordem "
  "decrescente. O SVD <b>truncado</b> mantém só os d maiores. Pelo <b>teorema de Eckart–Young</b>, essa é a "
  "melhor aproximação de posto d da matriz original no sentido dos mínimos quadrados (norma de "
  "Frobenius): nenhuma outra matriz de posto d fica mais perto da PPMI. O embedding dos itens é:")
F("<b>Z</b> = <b>U</b><sub>d</sub> <b>Σ</b><sub>d</sub>   (V × d)   com d = 32")
P("Na prática, cada um dos 2.572 itens passa a ser um vetor de 32 números. Cada dimensão é um "
  "\"padrão latente de co-faturamento\", uma combinação de associações que se repete em muitos itens "
  "(por exemplo, \"contexto ortopédico de quadril\" ou \"contexto obstétrico\"). Dois itens que nunca "
  "co-ocorrem diretamente, mas que se associam aos mesmos parceiros, acabam com vetores parecidos. "
  "É isso que permite generalizar.")
P("Foi usado o <font name='Mono' size='8.5'>TruncatedSVD</font> do scikit-learn, e não o PCA, porque "
  "ele trabalha direto na matriz esparsa e <b>não centraliza</b> os dados. Centralizar subtrairia a "
  "média de cada coluna, tornaria a matriz densa e mudaria o significado do zero (\"sem associação\").")
H2("6.6 Passo 5: normalização L2 e similaridade de cosseno")
F("<b>z</b><sub>i</sub> ← <b>z</b><sub>i</sub> / ‖<b>z</b><sub>i</sub>‖<sub>2</sub>     ⇒     "
  "cos(<b>z</b><sub>i</sub>, <b>z</b><sub>j</sub>) = <b>z</b><sub>i</sub> · <b>z</b><sub>j</sub>")
P("Cada vetor é dividido pelo seu comprimento. Sem isso, itens muito frequentes teriam vetores mais "
  "longos, e a distância euclidiana mediria \"popularidade\" em vez de \"tipo de uso\". Com vetores "
  "unitários:")
B("a semelhança entre itens é medida pelo <b>cosseno</b> (o ângulo entre os vetores), que varia de −1 "
  "a 1;",
  "a distância euclidiana passa a ser função monotônica do cosseno (‖a − b‖² = 2 − 2 cos), então o "
  "K-Means e os outros algoritmos baseados em distância euclidiana passam a agrupar por ângulo. É "
  "o chamado <i>K-Means esférico</i>.")
H2("6.7 Relação com o word2vec")
P("O word2vec (skip-gram com amostragem negativa, SGNS) treina uma rede neural rasa para prever "
  "palavras de contexto. Levy e Goldberg (2014) provaram que, no ótimo, o SGNS está <b>fatorando "
  "implicitamente</b> a matriz de PMI deslocada:")
F("<b>w</b><sub>i</sub> · <b>c</b><sub>j</sub> = PMI(i, j) − log k")
P("onde k é o número de amostras negativas. O método PPMI + SVD faz <b>explicitamente</b> o que o "
  "word2vec faz implicitamente. Para este problema a versão explícita tem vantagens:")
B("é <b>determinística e reprodutível</b>: não há épocas de treino, taxa de aprendizado nem "
  "inicialização aleatória a ajustar;",
  "é <b>rápida</b>: com um vocabulário de 2.572 itens, a fatoração leva menos de 1 segundo;",
  "é <b>interpretável</b>: cada etapa (contagem, PMI, fatoração) pode ser inspecionada;",
  "em vocabulários pequenos, os estudos de Levy, Goldberg e Dagan (2015) mostram desempenho "
  "equivalente ao do word2vec.")
H2("6.8 Embedding de contas")
P("Uma conta (AIH) é representada pela <b>média dos vetores dos seus itens</b>:")
F("<b>e</b><sub>a</sub> = (1 / |a|) Σ<sub>i ∈ a</sub> <b>z</b><sub>i</sub>")
P("É o mesmo princípio de representar uma frase pela média dos vetores das palavras. Contas coerentes "
  "(itens que costumam andar juntos) geram médias \"firmes\", numa região típica do espaço. Contas "
  "incompletas ou com itens estranhos caem em regiões incomuns. Essa representação alimenta a detecção "
  "de anomalias (seção 11).")
H2("6.9 Escolha do número de dimensões")
P("A dimensão d é um hiperparâmetro. Com poucas dimensões, padrões distintos são forçados a "
  "compartilhar eixos; com muitas, o embedding volta a reproduzir o ruído da PPMI. Cinco valores de d "
  "foram comparados com três critérios:")
B("<b>variância explicada:</b> fração da \"energia\" da PPMI (soma dos quadrados dos valores singulares) "
  "retida pelos d componentes;",
  "<b>vizinhos associados (fidelidade):</b> para cada item, entre os 10 vizinhos mais próximos por "
  "cosseno, a fração que tem PPMI &gt; 0 com ele, isto é, associação real nos dados;",
  "<b>vizinhos no mesmo subgrupo SIGTAP:</b> a fração dos 10 vizinhos que pertence ao mesmo subgrupo "
  "oficial. É uma referência externa, não um gabarito.")
TABELA([["Dimensões (d)", "Variância explicada", "Vizinhos associados", "Vizinhos no mesmo subgrupo", "Tempo (s)"]] +
       [[int(r.dim), br(r.variancia_explicada), br(r.vizinhos_associados), br(r.vizinhos_mesmo_subgrupo),
         br(r.segundos, 2)] for _, r in embd.iterrows()],
       larguras=[0.16, 0.2, 0.2, 0.26, 0.18], destaque=[3],
       legenda="Tabela 17. Comparação de dimensões do embedding. d = 32 foi a escolha.")
FIGURA("05f_embedding_dimensoes.png", "Figura 5. Qualidade do embedding por número de dimensões.", 0.62)
P("A escolha foi <b>d = 32</b>, no \"cotovelo\" das curvas. De 8 para 32 dimensões, a fidelidade sobe de "
  "53% para 67%. De 32 para 128, quadruplicando o tamanho, sobe só mais 6 pontos. Vetores menores "
  "também tornam a clusterização mais estável e a busca de vizinhos mais rápida.")
P("A variância explicada de 43% pode parecer baixa, mas não é um problema. A PPMI tem muito ruído "
  "espalhado em milhares de direções fracas, e o objetivo é justamente descartar essa cauda e reter "
  "os padrões fortes. O critério que importa é a fidelidade dos vizinhos.")
H2("6.10 O que o embedding aprendeu")
linhas = [["Item de referência", "Vizinho mais próximo", "Cosseno"]]
for _, r in viz.head(12).iterrows():
    linhas.append([r.item_nome.title()[:48], r.vizinho_nome.capitalize()[:80], br(float(r.similaridade_cosseno))])
TABELA(linhas, larguras=[0.3, 0.58, 0.12], legenda="Tabela 18. Vizinhos mais próximos de dois itens.")
P("Sem nenhuma informação clínica, só a partir de quais itens aparecem juntos nas contas, o embedding "
  "reconstrói os <b>pacotes de cuidado</b>. A placa de quadril fica ao lado da cirurgia de fratura "
  "transtrocanteriana e das hastes femorais (a alternativa de implante para a mesma fratura). A "
  "cesariana fica ao lado da anestesia obstétrica, da diária de acompanhante de gestante e dos testes "
  "rápidos do pré-natal. Note que os vizinhos cruzam grupos SIGTAP: cirurgia, OPME, exame e diária "
  "ficam juntos porque são <b>usados</b> juntos.")

# ================================================================== 7. DIMENSIONALIDADE
H1("7. Dimensionalidade e sua redução")
H2("7.1 Por que reduzir")
P(f"Cada item, na representação PPMI, vive num espaço de {mil(dados['itens_modelo'])} dimensões. Isso "
  "causa três problemas:")
B("<b>Maldição da dimensionalidade:</b> em muitas dimensões as distâncias entre pontos se concentram. "
  "O vizinho mais próximo e o mais distante ficam quase à mesma distância, e algoritmos baseados em "
  "distância (K-Means, DBSCAN, LOF) perdem poder de discriminação.",
  "<b>Esparsidade e ruído:</b> a maioria das coordenadas é zero ou ruído de contagem; a informação útil "
  "está concentrada em poucas direções.",
  "<b>Visualização:</b> humanos só enxergam 2 ou 3 dimensões.")
P("A redução foi usada com <b>dois papéis distintos</b>, que é importante não confundir:")
TABELA([["Papel", "De → para", "Método", "Usado em"],
        ["Compressão para modelagem", "2.572 → 32", "SVD truncado sobre a PPMI", "clusterização, vizinhos, anomalias"],
        ["Diagnóstico", "2.572 → até 150", "PCA (scree plot)", "medir a dimensão intrínseca"],
        ["Visualização", "32 → 2", "PCA, t-SNE, UMAP", "mapas; nunca para clusterizar"]],
       larguras=[0.25, 0.15, 0.27, 0.33], legenda="Tabela 19. Os papéis da redução de dimensionalidade.")
H2("7.2 PCA e a dimensão intrínseca dos dados")
P("A <b>Análise de Componentes Principais (PCA)</b> encontra as direções ortogonais de maior variância. "
  "Ela centraliza os dados e decompõe a matriz de covariância:")
F("<b>Σ</b><sub>cov</sub> = (1/n) <b>X</b><sub>c</sub><super>T</super><b>X</b><sub>c</sub> = <b>W Λ W</b><super>T</super>")
P("As colunas de <b>W</b> são os componentes principais, e os autovalores λ<sub>k</sub> em <b>Λ</b> são a "
  "variância em cada direção (X<sub>c</sub> é a matriz com as colunas centralizadas). A fração de variância explicada pelo componente k é "
  "λ<sub>k</sub> / Σ λ. O PCA é equivalente ao SVD da matriz centralizada, por isso os dois métodos "
  "aparecem juntos aqui.")
P("O PCA foi aplicado à matriz PPMI densa (2.572 × 2.572) para responder: <b>quantas dimensões o "
  "co-faturamento realmente tem?</b>")
FIGURA("05a_pca_scree.png", "Figura 6. Scree plot: variância explicada por componente (esq.) e acumulada (dir.).")
P("Não há um cotovelo nítido. São necessários <b>52 componentes para explicar 50%</b> da variância, e "
  "mais de 150 não chegam a 70%. O co-faturamento tem <b>alta dimensão intrínseca</b>: há dezenas de "
  "\"especialidades\" de faturamento quase independentes (ortopedia, obstetrícia, cardiologia, "
  "neurologia, oftalmologia…), e cada uma ocupa suas próprias direções. Duas consequências:")
B("nenhuma projeção <b>linear</b> em 2D pode ser fiel. Os dois primeiros componentes explicam só uma "
  "pequena fração da estrutura;",
  "a clusterização deve ser feita no espaço de 32 dimensões, e não numa projeção 2D.")
H2("7.3 t-SNE")
P("O <b>t-SNE</b> (t-distributed Stochastic Neighbor Embedding) é um método não linear que preserva "
  "<b>vizinhanças locais</b>:")
B("no espaço original, converte distâncias em probabilidades de vizinhança p<sub>ij</sub> com "
  "gaussianas cuja largura se ajusta à densidade local (controlada pela <i>perplexidade</i>, aqui 30, "
  "aproximadamente o número efetivo de vizinhos);",
  "no plano 2D, define probabilidades q<sub>ij</sub> com uma distribuição t de Student de cauda pesada, "
  "que afasta pontos moderadamente distantes e evita que tudo se amontoe no centro;",
  "posiciona os pontos no plano minimizando a divergência de Kullback–Leibler: "
  "KL(P‖Q) = Σ p<sub>ij</sub> log(p<sub>ij</sub>/q<sub>ij</sub>).")
P("Foi usada a métrica de cosseno, coerente com o embedding, e inicialização por PCA. <b>Cuidado de "
  "leitura:</b> no t-SNE, o tamanho dos grupos e a distância entre grupos no mapa <b>não têm "
  "significado</b>; só a vizinhança local é confiável.")
H2("7.4 UMAP")
P("O <b>UMAP</b> (Uniform Manifold Approximation and Projection) também é não linear, mas parte de "
  "topologia:")
B("constrói um grafo ponderado de k vizinhos mais próximos no espaço original (aqui k = 15, cosseno), "
  "em que o peso de cada aresta é a \"probabilidade\" de os dois pontos estarem conectados;",
  "procura um grafo em 2D com a mesma estrutura, minimizando a entropia cruzada entre os dois grafos;",
  "o parâmetro <i>min_dist</i> (0,1) controla o quanto os pontos podem se aglomerar.")
P("Em relação ao t-SNE, o UMAP costuma ser mais rápido em bases grandes e preservar melhor a estrutura "
  "global, ou seja, a posição relativa dos grupos.")
H2("7.5 Avaliação das projeções: trustworthiness")
P("Para saber se uma projeção 2D é fiel, usa-se a <b>trustworthiness</b> (Venna e Kaski, 2001). Ela "
  "penaliza pontos que aparecem como vizinhos no mapa 2D mas <b>não</b> eram vizinhos no espaço original, "
  "ou seja, vizinhanças falsas criadas pela projeção:")
F("T(k) = 1 − [ 2 / (n k (2n − 3k − 1)) ] · Σ<sub>i</sub> Σ<sub>j ∈ U<sub>k</sub>(i)</sub> (r(i, j) − k)")
P("Aqui U<sub>k</sub>(i) são os pontos que estão entre os k vizinhos de i em 2D mas não no espaço "
  "original, e r(i, j) é o posto de j entre os vizinhos de i no espaço original. T vale 1 quando a "
  "projeção não inventa nenhuma vizinhança. Foi usado k = 10.")
TABELA([["Método", "Tipo", "Trustworthiness (k = 10)", "Tempo (s)"]] +
       [[r.metodo, "linear" if r.metodo == "PCA" else "não linear", br(r.trustworthiness), br(r.segundos, 1)]
        for _, r in proj.iterrows()],
       larguras=[0.2, 0.2, 0.35, 0.25], legenda="Tabela 20. Fidelidade das projeções 2D do embedding de 32 dimensões.")
FIGURA("05b_projecoes_2d.png", "Figura 7. O mesmo embedding projetado por PCA, t-SNE e UMAP. Em laranja, as OPME.")
P("Os métodos não lineares preservam quase perfeitamente a vizinhança (0,99), contra 0,84 do PCA. No "
  "PCA os itens formam um contínuo em forma de \"V\" com grande sobreposição; no t-SNE e no UMAP "
  "aparecem dezenas de ilhas bem separadas, muitas com OPME misturadas a procedimentos. Isso é "
  "coerente com a alta dimensão intrínseca (7.2): a estrutura existe, mas é <b>não linear</b> e "
  "<b>local</b>, e não cabe em dois eixos lineares.")

# ================================================================== 8. CLUSTERIZAÇÃO
H1("8. Clusterização dos itens")
P("O objetivo é encontrar os <b>pacotes de cuidado</b>: grupos de procedimentos, exames, diárias e "
  "OPME que costumam ser faturados juntos. Todos os algoritmos trabalham sobre o mesmo espaço, o "
  f"embedding Z de 32 dimensões normalizado (seção 6), com {mil(dados['itens_modelo'])} itens. A única "
  "exceção é o Louvain, que trabalha num grafo.")
H2("8.1 Como avaliar um agrupamento sem gabarito")
H3("Métricas internas (só olham a geometria)")
P("<b>Silhueta.</b> Para cada ponto i, seja a(i) a distância média aos pontos do próprio cluster e b(i) "
  "a distância média aos pontos do cluster vizinho mais próximo:")
F("s(i) = ( b(i) − a(i) ) / máx( a(i), b(i) )")
P("Ela vale de −1 a 1. Perto de 1, o ponto está bem dentro do seu cluster; perto de 0, está na "
  "fronteira; negativo, estaria melhor no cluster vizinho. A silhueta do agrupamento é a média de "
  "todos os pontos.")
B("<b>Davies–Bouldin (DB):</b> média, para cada cluster, da pior razão (dispersão<sub>i</sub> + "
  "dispersão<sub>j</sub>) / distância entre centróides. <b>Menor é melhor.</b>",
  "<b>Calinski–Harabasz (CH):</b> razão entre a dispersão entre clusters e a dispersão dentro deles, "
  "corrigida pelos graus de liberdade. <b>Maior é melhor.</b>",
  "<b>Inércia:</b> soma das distâncias quadradas de cada ponto ao seu centróide, a função que o "
  "K-Means minimiza. Sempre cai quando k aumenta, por isso só é útil no \"método do cotovelo\".")
H3("Métricas externas (comparação com a hierarquia SIGTAP)")
P("O SIGTAP classifica os itens em <b>grupos</b> (ex.: 04 Procedimentos cirúrgicos, 07 OPME) e "
  "<b>subgrupos</b> (54 entre os itens do modelo). Comparar os clusters com essa hierarquia mede o "
  "quanto o agrupamento por <i>uso</i> coincide com a classificação por <i>natureza</i>. Não é um "
  "gabarito: discordar do SIGTAP pode ser exatamente o achado.")
TABELA([["Métrica", "O que mede", "Escala"],
        ["ARI (Adjusted Rand Index)", "concordância entre pares de pontos (juntos/separados nas duas partições), corrigida pelo acaso", "≈0 = acaso; 1 = idênticas"],
        ["AMI (Adjusted Mutual Information)", "informação compartilhada entre as partições, corrigida pelo acaso", "≈0 = acaso; 1 = idênticas"],
        ["NMI", "informação mútua normalizada (sem correção pelo acaso)", "0 a 1"],
        ["Homogeneidade", "cada cluster contém só itens de uma mesma classe SIGTAP?", "0 a 1"],
        ["Completude", "todos os itens de uma classe SIGTAP caem no mesmo cluster?", "0 a 1"],
        ["V-measure", "média harmônica de homogeneidade e completude (= NMI)", "0 a 1"]],
       larguras=[0.27, 0.53, 0.2], legenda="Tabela 21. Métricas externas.")
H3("Estabilidade")
P("Um bom agrupamento não deve mudar muito quando os dados variam um pouco. Foram feitas 10 reamostragens "
  "<i>bootstrap</i> de 1 milhão de contas (sorteio com reposição). Em cada uma, o embedding e o "
  "agrupamento foram refeitos do zero e comparados com a solução original pelo ARI.")
H2("8.2 Algoritmos")
H3("K-Means")
P("Particiona os pontos em k grupos minimizando a inércia: alterna entre atribuir cada ponto ao "
  "centróide mais próximo e recalcular os centróides como a média dos pontos. Assume clusters "
  "aproximadamente esféricos e de tamanho parecido, e exige escolher k. Foi usado k-means++ com 10 "
  "inicializações.")
P("<b>Escolha de k.</b> Foi feita uma varredura de k = 5 a 80, de 5 em 5, registrando inércia e "
  "silhueta. A silhueta atinge o máximo em <b>k = 35</b> (0,459). Acima disso os clusters começam a "
  "ser partidos sem ganho de separação.")
FIGURA("05_kmeans_escolha_k.png", "Figura 8. Escolha de k: inércia (método do cotovelo) e silhueta.")
H3("Hierárquico aglomerativo")
P("Começa com cada item num cluster e, a cada passo, funde os dois clusters mais próximos, formando "
  "uma árvore (<b>dendrograma</b>). Cortar a árvore numa altura dá uma partição. O resultado depende do "
  "<b>critério de ligação</b> (<i>linkage</i>), que define a distância entre dois clusters:")
B("<b>Ward:</b> funde o par que menos aumenta a variância interna; produz clusters compactos, "
  "parecidos com os do K-Means;",
  "<b>Average:</b> distância média entre todos os pares de pontos dos dois clusters;",
  "<b>Complete:</b> a maior distância entre pontos dos dois clusters (clusters compactos);",
  "<b>Single:</b> a menor distância. Sofre <i>encadeamento</i>: uma corrente de pontos próximos une "
  "grupos distintos.")
P("A <b>correlação cofenética</b> mede o quanto o dendrograma preserva as distâncias originais: é a "
  "correlação entre a distância real de dois itens e a altura em que eles se fundem na árvore.")
TABELA([["Linkage", "Correlação cofenética", "Maior cluster (%)", "Silhueta", "Davies–Bouldin"]] +
       [[r.linkage, br(r.correlacao_cofenetica), br(r.maior_cluster_pct * 100, 1), br(r.silhueta), br(r.davies_bouldin)]
        for _, r in lnk.iterrows()],
       larguras=[0.18, 0.24, 0.2, 0.18, 0.2], legenda="Tabela 22. Comparação de critérios de ligação (k = 35).")
P("O <i>average</i> preserva melhor as distâncias (0,80). O <i>single</i> ilustra o encadeamento: "
  "98% dos itens caem num único cluster, com silhueta negativa.")
FIGURA("05d_dendrograma_ward.png", "Figura 9. Dendrograma (Ward), truncado nos 35 últimos agrupamentos; "
       "entre parênteses, o número de itens de cada ramo.")
H3("Modelo de mistura gaussiana (GMM)")
P("Supõe que os dados vêm de uma mistura de k distribuições normais, cada uma com média e covariância "
  "próprias, e estima os parâmetros pelo algoritmo EM (Expectation–Maximization). Diferente do K-Means, "
  "dá uma <b>atribuição probabilística</b> (\"70% no cluster A, 30% no B\") e aceita clusters "
  "elípticos. O número de componentes foi escolhido pelos critérios de informação:")
F("BIC = −2 ln L + p ln n          AIC = −2 ln L + 2p")
P("Ambos premiam o ajuste (L é a verossimilhança máxima do modelo) e penalizam a complexidade (p parâmetros). O BIC penaliza "
  "mais. O menor BIC ocorreu em <b>75 componentes</b>. A probabilidade média de atribuição foi 0,995: "
  "quase todos os itens pertencem claramente a um componente, mas a silhueta é baixa (0,29), sinal "
  "de que o GMM fragmentou grupos que geometricamente seriam um só.")
FIGURA("05c_gmm_bic_aic.png", "Figura 10. BIC e AIC por número de componentes do GMM.", 0.62)
H3("DBSCAN")
P("Algoritmo baseado em <b>densidade</b>: um ponto é \"núcleo\" se tem pelo menos <i>min_samples</i> "
  "vizinhos num raio <i>eps</i>. Clusters são regiões conectadas de núcleos, e pontos isolados viram "
  "<b>ruído</b>. Não exige k e acha clusters de qualquer forma. O <i>eps</i> foi escolhido pelo "
  "\"joelho\" da curva das distâncias ao k-ésimo vizinho, em 0,625.")
FIGURA("05e_dbscan_k_distancias.png", "Figura 11. Curva de k-distâncias usada para escolher o eps do DBSCAN.", 0.62)
P("O DBSCAN <b>fracassou</b>: encontrou apenas 2 clusters, um deles gigante. Os pacotes de cuidado têm "
  "<b>densidades muito diferentes</b> (obstetrícia é densíssima; neurocirurgia é esparsa), e um único "
  "raio não serve para todos. Esse é exatamente o problema que o HDBSCAN resolve.")
H3("HDBSCAN")
P("Versão hierárquica do DBSCAN. Em vez de um único <i>eps</i>, constrói a hierarquia de clusters para "
  "todos os raios possíveis e escolhe os mais <b>persistentes</b> (os que sobrevivem num intervalo "
  "maior de densidades). Encontrou 43 clusters com a melhor silhueta de todos (0,62) e a maior "
  "concordância com o SIGTAP, mas classificou <b>44% dos itens como ruído</b>: ele só se compromete com "
  "os núcleos densos.")
H3("Louvain (comunidades em grafo)")
P(f"Abordagem diferente: monta-se um <b>grafo</b> em que cada item é um nó e há uma aresta entre dois "
  f"itens quando eles co-ocorrem em pelo menos 30 contas com lift ≥ 2, com peso log(lift). São "
  f"{mil(M['clusters_itens']['grafo_nos'])} nós e {mil(M['clusters_itens']['grafo_arestas'])} arestas. "
  "O algoritmo de Louvain procura a partição que maximiza a <b>modularidade</b>:")
F("Q = (1/2m) Σ<sub>ij</sub> [ A<sub>ij</sub> − k<sub>i</sub>k<sub>j</sub> / 2m ] δ(c<sub>i</sub>, c<sub>j</sub>)")
P("A modularidade compara o peso das arestas dentro das comunidades com o esperado num grafo aleatório "
  "com os mesmos graus. Valores acima de ~0,3 indicam estrutura de comunidades real. O parâmetro de "
  "<i>resolução</i> controla o tamanho das comunidades: com resolução 1 obteve-se Q = 0,39 e 11 "
  "comunidades; com 2, Q = 0,31 e 31 comunidades.")
H2("8.3 Comparação dos algoritmos")
cols = ["algoritmo", "n_clusters", "pct_ruido", "silhueta", "davies_bouldin", "calinski_harabasz",
        "subgrupo_ARI", "subgrupo_AMI", "subgrupo_NMI"]
linhas = [["Algoritmo", "Clusters", "% ruído", "Silhueta ↑", "DB ↓", "CH ↑", "ARI sub.", "AMI sub.", "NMI sub."]]
for _, r in clm[cols].iterrows():
    linhas.append([r.algoritmo, int(r.n_clusters), br(r.pct_ruido * 100, 0), br(r.silhueta), br(r.davies_bouldin, 2),
                   br(r.calinski_harabasz, 0), br(r.subgrupo_ARI), br(r.subgrupo_AMI), br(r.subgrupo_NMI)])
TABELA(linhas, larguras=[0.22, 0.08, 0.08, 0.1, 0.08, 0.08, 0.12, 0.12, 0.12], destaque=[1, 9],
       legenda="Tabela 23. Todos os algoritmos no mesmo embedding. As métricas externas usam os subgrupos "
       "SIGTAP como referência. A última linha trata a própria classificação SIGTAP como se fosse um "
       "agrupamento.")
FIGURA("06_clusters_vs_sigtap.png", "Figura 12. Concordância de cada algoritmo com a hierarquia SIGTAP.", 0.75)
TABELA([["Algoritmo", "ARI bootstrap (média)", "Desvio-padrão", "Reamostragens", "Contas por reamostra"]] +
       [[r.algoritmo, br(r.ARI_bootstrap_medio), br(r.ARI_bootstrap_dp), int(r.n_bootstrap), mil(r.aihs_por_reamostra)]
        for _, r in est.iterrows()],
       larguras=[0.24, 0.22, 0.16, 0.16, 0.22], legenda="Tabela 24. Estabilidade sob reamostragem bootstrap.")
H3("Leitura dos resultados")
B("<b>K-Means (k = 35)</b> é a melhor solução que classifica todos os itens: silhueta 0,46, melhor "
  "Calinski–Harabasz entre os completos e estabilidade alta (ARI 0,65 ± 0,02). Foi o escolhido para "
  "interpretação e para o mapa.",
  "<b>HDBSCAN</b> tem os clusters mais nítidos, mas deixa 44% dos itens de fora. É útil para identificar os "
  "pacotes \"núcleo\", mas não serve como classificação completa.",
  "<b>Hierárquico</b> fica perto do K-Means, um pouco menos estável. O <i>average</i> preserva melhor a "
  "estrutura de distâncias.",
  "<b>GMM</b> e <b>Louvain</b> produziram partições mais fragmentadas ou com silhueta menor, mas "
  "confirmam por caminhos diferentes (probabilístico e de grafo) que existe estrutura.",
  "<b>DBSCAN</b> falhou por causa das densidades heterogêneas.")
H2("8.4 O achado central: uso × classificação oficial")
CAIXA("A própria classificação SIGTAP, tratada como agrupamento, tem <b>silhueta negativa (−0,15)</b> e "
      "o pior Davies–Bouldin (3,07). No espaço de co-faturamento, os subgrupos oficiais misturam itens "
      "usados em contextos totalmente diferentes e separam itens que andam juntos. "
      f"{br(M['clusters_itens']['clusters_mistos_pct']*100,0)}% dos clusters do K-Means misturam grupos "
      f"SIGTAP diferentes, e {M['clusters_itens']['clusters_com_opme']} dos 35 contêm OPME.")
P("A tabela oficial classifica <b>o que o item é</b> (cirurgia, exame, material). Os clusters revelam "
  "<b>com o que ele é usado</b>. Exemplos de clusters encontrados:")
B("<b>Artroplastia de joelho</b> (60% OPME): artroplastia total primária do joelho + componente femoral "
  "+ componente tibial + cimento ortopédico + pré-operatório;",
  "<b>Fratura de fêmur proximal</b>: cirurgia de fratura transtrocanteriana + haste femoral curta + placa "
  "com parafuso deslizante + radiografia de articulação coxofemoral + artroplastia de quadril;",
  "<b>Neurointervenção / AVC</b>: tratamento de AVC + angiografia cerebral + arteriografia de carótida + "
  "microcateter + microguia + introdutor;",
  "<b>Fratura de punho e mão</b>: cirurgia da extremidade distal do rádio + fio de Kirschner + "
  "radiografias de punho e mão + tempos de coagulação.")
P("É essa estrutura, e não a tabela oficial, que o alerta usa.")
FIGURA("07_mapa_itens_umap.png", "Figura 13. Mapa dos itens (UMAP) colorido pelos clusters do K-Means; "
       "os maiores pontos são OPME.", 0.8)

# ================================================================== 9. MÉTODOS DE AVALIAÇÃO (síntese)
H1("9. Síntese dos métodos de avaliação")
P("Num problema sem rótulos não existe uma métrica única de \"acerto\". Cada parte do trabalho foi "
  "avaliada com uma estratégia própria:")
TABELA([["Componente", "Estratégia de avaliação", "Métricas"],
        ["Regras de associação", "métricas de interesse + validação contra mlxtend + sensibilidade a limites",
         "suporte, confiança, lift, leverage, convicção, Zhang, Jaccard, certeza, Kulczynski"],
        ["Algoritmos de mineração", "mesma base e suporte, subprocesso isolado", "itemsets encontrados, tempo, pico de memória"],
        ["Alerta", "esconder e recuperar em contas futuras (divisão temporal); baselines",
         "HitRate@k, Precision@k, Recall@k, F1@k, MRR, NDCG@k, cobertura, % compatível SIGTAP"],
        ["Embedding", "fidelidade dos vizinhos aos dados + referência externa", "variância retida, vizinhos associados, vizinhos no mesmo subgrupo"],
        ["Redução 2D", "preservação de vizinhança", "trustworthiness, scree (variância acumulada)"],
        ["Clusterização", "geometria + referência externa + reamostragem",
         "silhueta, DB, CH, inércia, BIC/AIC, cofenética, modularidade, ARI, AMI, NMI, homogeneidade, completude, V-measure, ARI bootstrap"],
        ["Hospitais", "geometria + concordância entre algoritmos", "silhueta, DB, CH, ARI entre algoritmos"],
        ["Anomalias", "injeção de anomalias sintéticas com rótulo conhecido", "ROC-AUC, Average Precision, Precision@k, concordância IF × LOF"]],
       larguras=[0.18, 0.37, 0.45], legenda="Tabela 25. Como cada parte foi avaliada.")
P("Dois princípios atravessam todas as avaliações:")
B("<b>Sempre comparar com um baseline ou referência.</b> Um HitRate de 48% só tem significado ao lado "
  "dos 30% da popularidade; uma silhueta de 0,46, ao lado dos −0,15 do SIGTAP.",
  "<b>Testar em dados não vistos.</b> As regras aprendidas até junho/2025 são avaliadas no segundo "
  "semestre; a estabilidade é medida com reamostragem; as anomalias são detectadas em contas do teste.")

# ================================================================== 10. HOSPITAIS
H1("10. Clusterização de hospitais e lacunas")
H2("10.1 Por que agrupar hospitais")
P("Comparar uma maternidade com a média de todos os hospitais é injusto: ela nunca vai faturar "
  "artroplastia. Para que a comparação \"hospital × mercado\" faça sentido, cada hospital precisa ser "
  "comparado com <b>pares</b> de perfil semelhante.")
H2("10.2 Perfil, transformação de Hellinger e PCA")
P(f"O perfil de cada hospital é a <b>proporção das suas AIHs em cada subgrupo</b> do procedimento "
  f"principal (30 subgrupos). Entraram os {mil(M['clusters_hospitais']['hospitais_com_>=300_aihs'])} "
  "hospitais com pelo menos 300 AIHs no período. Por serem proporções que somam 1 (dados "
  "<i>composicionais</i>), aplicou-se a <b>transformação de Hellinger</b>:")
F("h<sub>s</sub> = √p<sub>s</sub>")
P("A raiz quadrada reduz o peso das categorias dominantes e faz a distância euclidiana entre perfis "
  "corresponder à distância de Hellinger entre distribuições. Em seguida o PCA reduziu as 30 "
  f"dimensões a <b>{M['clusters_hospitais']['componentes_pca_90%']} componentes</b>, que explicam 90% "
  "da variância. Os dois primeiros sozinhos explicam 49%.")
H2("10.3 Resultados")
TABELA([["Algoritmo", "k", "Silhueta", "Davies–Bouldin", "Calinski–Harabasz", "ARI vs K-Means"]] +
       [[r.algoritmo, int(r.k), br(r.silhueta), br(r.davies_bouldin, 2), br(r.calinski_harabasz, 0), br(r.ARI_vs_KMeans)]
        for _, r in hcm.iterrows()],
       larguras=[0.22, 0.08, 0.14, 0.18, 0.2, 0.18], destaque=[1],
       legenda="Tabela 26. Clusterização de hospitais (k escolhido pela silhueta entre 2 e 20).")
P("O K-Means com <b>k = 3</b> deu a melhor silhueta (0,46), e o Ward concorda com ele (ARI 0,78). Os três "
  "perfis são: <b>clínico geral</b> (634 hospitais), <b>cirúrgico</b> (286) e <b>materno-infantil</b> "
  "(479).")
FIGURA("08a_hospitais_pca.png", "Figura 14. Hospitais nos dois primeiros componentes principais; os "
       "rótulos marcam os centróides.", 0.6)
H2("10.4 Lacunas: o hospital contra seus pares")
P("Para cada hospital h, procedimento principal p e item i fortemente associado a p no mercado:")
F("taxa<sub>h</sub> = (AIHs de h com p que têm i) / (AIHs de h com p)")
P("A <b>taxa de referência</b> é a mesma proporção entre os <b>hospitais do mesmo cluster</b>, "
  "excluindo o próprio h (<i>leave-hospital-out</i>, para que o hospital não influencie a própria "
  "referência). Quando os pares têm volume insuficiente, usa-se o mercado geral. A diferença é "
  "testada com um escore-z de proporções:")
F("z = ( taxa<sub>h</sub> − taxa<sub>ref</sub> ) / √[ taxa<sub>ref</sub> (1 − taxa<sub>ref</sub>) / n<sub>h</sub> ]")
P("Um alerta é gerado quando a lacuna é grande (taxa<sub>ref</sub> − taxa<sub>h</sub> ≥ 0,3) e "
  "estatisticamente clara (z ≤ −3). O <b>potencial</b> é o número de AIHs sem o item esperado "
  "multiplicado pelo valor médio do item.")
TABELA([["Indicador", "Valor"],
        ["Combinações hospital × principal × item avaliadas", mil(lac["pares_avaliados"])],
        ["Alertas", mil(lac["alertas"])],
        ["… de OPME", mil(lac["alertas_opme"])],
        ["… com referência nos pares / no mercado geral",
         f"{mil(lac['alertas_por_referencia']['pares (mesmo perfil)'])} / {mil(lac['alertas_por_referencia']['mercado geral'])}"],
        ["Hospitais com ao menos um alerta", mil(lac["hospitais_com_alerta"])],
        ["Potencial bruto (teto)", f"R$ {br(lac['potencial_total_R$']/1e6,1)} milhões"]],
       larguras=[0.65, 0.35], legenda="Tabela 27. Lacunas hospital × pares.")
FIGURA("08_lacunas_hospital.png", "Figura 15. Maiores lacunas: taxa do hospital × taxa de referência.", 1.0)
CAIXA("O potencial de R$ 105 milhões é um <b>teto</b>, não uma estimativa de receita: parte das lacunas "
      "reflete diferenças legítimas de prática clínica, de perfil de paciente ou de registro. A lista "
      "serve para <b>priorizar auditorias internas</b>, por potencial e escore-z.", LARANJA_CLARO, LARANJA)

# ================================================================== 11. ANOMALIAS
H1("11. Detecção de contas atípicas")
H2("11.1 Algoritmos")
B("<b>Isolation Forest (IF):</b> constrói árvores que isolam pontos com cortes aleatórios. Pontos anômalos, "
  "por estarem em regiões pouco povoadas, são isolados com <b>poucos cortes</b>. O escore é baseado no "
  "comprimento médio do caminho até o isolamento.",
  "<b>Local Outlier Factor (LOF):</b> compara a densidade local de um ponto com a dos seus vizinhos. "
  "Um ponto numa região bem menos densa que a de seus vizinhos tem LOF alto. É sensível a anomalias "
  "<i>locais</i>, que estão perto de um grupo mas fora do seu padrão.")
H2("11.2 Representações testadas")
B("<b>Embedding:</b> média dos vetores dos itens da conta (6.8), mais valor total, dias de permanência, "
  "número de itens e idade;",
  "<b>Coerência:</b> PMI médio entre os itens da conta, fração de itens incoerentes com o principal, "
  "número de itens esperados ausentes, valor relativo à mediana do mesmo principal, dias e número de "
  "secundários;",
  "<b>Embedding + coerência:</b> as duas juntas.")
H2("11.3 Avaliação por injeção sintética")
P("Como não se sabe quais contas reais são anômalas, anomalias com rótulo conhecido foram "
  "<b>injetadas</b> numa amostra de 60 mil contas do teste, 2,5% de cada tipo:")
B("<b>conta incompleta:</b> mantém só o procedimento principal e desconta do valor o que foi removido;",
  "<b>itens estranhos:</b> acrescenta 3 itens sorteados ao acaso do vocabulário;",
  "<b>valor inflado:</b> multiplica o valor total por 5.")
P("Os detectores, sem saber quais contas foram alteradas, devem colocá-las no topo do ranking. As "
  "métricas são a <b>ROC-AUC</b> (probabilidade de uma anomalia receber escore maior que uma conta "
  "normal; 0,5 = acaso), a <b>Average Precision</b> (área sob a curva precisão × revocação, comparável "
  "à taxa base de 7,5%) e a <b>Precision@k</b>.")
piv = ano.pivot_table(index=["variaveis", "modelo"], columns="anomalia", values="ROC_AUC").reset_index()
linhas = [["Variáveis", "Modelo", "Conta incompleta", "Itens estranhos", "Valor inflado", "Todas"]]
for _, r in piv.iterrows():
    linhas.append([r.variaveis, r.modelo, br(r["conta incompleta"]), br(r["itens estranhos"]),
                   br(r["valor inflado"]), br(r["todas"])])
TABELA(linhas, larguras=[0.22, 0.2, 0.15, 0.15, 0.14, 0.14],
       legenda="Tabela 28. ROC-AUC por tipo de anomalia injetada.")
FIGURA("09b_anomalias_por_variaveis.png", "Figura 16. ROC-AUC por representação e tipo de anomalia.", 0.68)
P("<b>Nenhuma combinação vence em tudo.</b> O Isolation Forest sobre o embedding detecta muito bem "
  "contas incompletas (0,90): uma conta só com o principal tem uma média de vetores muito diferente "
  "das contas completas. Para itens estranhos, o LOF no embedding (0,76) e o IF nas variáveis de "
  "coerência (0,75) funcionam. Valor inflado é captado pelas variáveis de coerência, que comparam o "
  "valor com a mediana do mesmo procedimento. A concordância entre IF e LOF é baixa (Spearman de 0,2 "
  "a 0,3): eles enxergam anomalias diferentes. Na prática convém um <b>comitê de detectores</b>, um "
  "por tipo de problema.")

# ================================================================== 12. DESAFIOS
H1("12. Desafios e como foram resolvidos")
P("Boa parte do esforço do trabalho foi de <b>engenharia</b>: fazer 7,4 milhões de contas e 62 milhões "
  "de lançamentos caberem numa máquina com 7 GB de RAM, já disputada com navegador e editor.")
TABELA([["Desafio", "Sintoma", "Solução"],
        ["Leitura de 432 arquivos DBF", "bibliotecas linha a linha lentas e com muita memória",
         "leitor próprio com numpy.memmap; processamento paralelo por arquivo; Parquet"],
        ["Volume em memória", "carregar os lançamentos estourava a RAM",
         "posições em int32, códigos em int16 (categorias), valores em float32; leitura por row groups"],
        ["Apriori padrão", "processo morto pelo sistema (OOM) derrubando o pipeline",
         "comparação em subprocesso com cão de guarda de memória (RSS); versão low_memory"],
        ["XᵀX em 7,4 milhões de contas", "matriz completa não cabia",
         "soma em blocos de 2 milhões de lançamentos, cortados na fronteira entre contas"],
        ["Contagem duplicada", "52 mil contas partidas entre blocos geravam pares duplicados",
         "ordenação por conta dentro de cada bloco; validação contra o produto exato (diferença zero)"],
        ["FP-Growth em 1 milhão de contas", "swap 100% cheio, processo parado",
         "amostra de 300 mil contas para trios; pares continuam exatos na base inteira"],
        ["Disco cheio (748 MB livres)", "impossível baixar e processar 2 anos de dados",
         "limpeza de arquivos pessoais grandes, liberando 39 GB; partes intermediárias apagadas após consolidar"],
        ["Heterogeneidade dos hospitais", "acerto caiu de 69% (SE) para 48% (NE)",
         "clusterização de hospitais e comparação com pares"],
        ["Alertas pouco úteis", "topo da lista dominado por hemograma e creatinina",
         "filtro de lift mínimo (3, ajustável), priorizando associações específicas"],
        ["Anomalias com embedding apenas", "AUC 0,47 para itens estranhos no IF",
         "variáveis de coerência (PMI, valor relativo) e comparação de 3 representações"],
        ["Códigos ausentes no SIGTAP 12/2025", "métricas externas com valores ausentes",
         "uso do prefixo do código (grupo/subgrupo) como referência"]],
       larguras=[0.22, 0.33, 0.45], legenda="Tabela 29. Principais desafios.")

# ================================================================== 13. LIMITAÇÕES
H1("13. Limitações e cuidados")
B("<b>Associação não é causalidade nem necessidade clínica.</b> Uma regra diz o que costuma ser "
  "faturado, não o que deveria ter sido feito. Só o prontuário confirma.",
  "<b>O mercado também erra.</b> Se a prática dominante é faturar algo indevidamente, as regras aprendem "
  "isso. O filtro de compatibilidade SIGTAP reduz, mas não elimina, esse risco.",
  "<b>Só SUS e só internação.</b> Saúde suplementar (TUSS) e procedimentos ambulatoriais (SIA) não "
  "estão na base.",
  "<b>Regras com 2 antecedentes vêm de amostra</b> de 300 mil contas; combinações raras podem ter "
  "ficado de fora. As de 1 antecedente são exatas.",
  "<b>Avaliação por simulação.</b> O leave-one-out e a injeção de anomalias simulam erros; o desempenho "
  "contra esquecimentos reais exigiria auditoria de prontuários.",
  "<b>Potencial financeiro é um teto</b> e não deve ser lido como receita perdida.",
  "<b>O cluster de hospital é grosseiro</b> (3 perfis). Regras específicas por perfil ou por porte "
  "poderiam recuperar parte do acerto perdido na escala regional.")

# ================================================================== 14. CONCLUSÕES
H1("14. Conclusões")
P("O trabalho mostrou que técnicas não supervisionadas, aplicadas a dados públicos de faturamento, "
  "conseguem extrair conhecimento útil e verificável sem nenhum rótulo:")
B("<b>Regras de associação</b> geram alertas explicáveis que recuperam o item esquecido no top-5 em quase "
  "metade das contas, e em mais da metade quando é uma OPME, superando com folga os baselines.",
  "O <b>embedding PPMI + SVD</b>, a versão explícita do word2vec, aprende sozinho os pacotes de cuidado. "
  "32 dimensões bastam: mais que isso rende pouco.",
  "A <b>redução de dimensionalidade</b> revelou que o co-faturamento tem alta dimensão intrínseca e "
  "estrutura não linear: o PCA não o resume em 2D, enquanto t-SNE e UMAP preservam 99% das vizinhanças.",
  "A <b>clusterização</b> encontrou 35 grupos estáveis que misturam procedimento, OPME, exame e diária. "
  "A classificação oficial SIGTAP, no mesmo espaço, tem silhueta negativa. A tabela classifica o que o "
  "item é; os dados mostram com o que ele é usado.",
  "Agrupar <b>hospitais</b> por perfil permite uma comparação justa com pares, e a <b>detecção de "
  "anomalias</b> funciona melhor como comitê de detectores especializados.")
P("Como próximos passos, propõe-se minerar regras por perfil de hospital, incluir dados ambulatoriais "
  "(SIA) e validar os alertas com auditores de faturamento em prontuários reais.")

# ================================================================== GLOSSÁRIO
H1("Apêndice A. Glossário de termos técnicos")
glos = [
    ("AIH", "Autorização de Internação Hospitalar: o documento/conta de cada internação no SUS. É a transação do trabalho."),
    ("ARI", "Adjusted Rand Index: concordância entre duas partições, corrigida pelo acaso (0 ≈ acaso, 1 = idênticas)."),
    ("AMI / NMI", "Informação mútua (ajustada / normalizada) entre duas partições."),
    ("Apriori", "Algoritmo de itemsets frequentes que gera candidatos nível a nível e poda pela propriedade de antimonotonia."),
    ("Average Precision", "Área sob a curva precisão × revocação; resume a qualidade de um ranking de anomalias."),
    ("BIC / AIC", "Critérios de informação: equilibram ajuste e complexidade para escolher o número de componentes."),
    ("Bootstrap", "Reamostragem com reposição para medir a variabilidade/estabilidade de um resultado."),
    ("CNES", "Cadastro Nacional de Estabelecimentos de Saúde: identifica o hospital."),
    ("Co-ocorrência", "Número de contas em que dois itens aparecem juntos (C = XᵀX)."),
    ("Competência", "Mês/ano a que se refere o faturamento da AIH."),
    ("Confiança", "P(C | A): fração das contas com A que também têm C."),
    ("Correlação cofenética", "Correlação entre as distâncias originais e as alturas de fusão no dendrograma."),
    ("Cosseno (similaridade)", "Cosseno do ângulo entre dois vetores; mede semelhança de direção, independentemente do tamanho."),
    ("Davies–Bouldin", "Índice de separação de clusters; menor é melhor."),
    ("Calinski–Harabasz", "Razão entre a dispersão entre clusters e dentro deles; maior é melhor."),
    ("DBSCAN / HDBSCAN", "Clusterização por densidade; o HDBSCAN dispensa o raio fixo e lida com densidades variadas."),
    ("Dendrograma", "Árvore que registra a ordem e a altura das fusões no agrupamento hierárquico."),
    ("Dimensão intrínseca", "Número de direções realmente necessárias para descrever os dados."),
    ("Embedding", "Representação de um objeto discreto (item) como vetor denso de poucas dimensões, em que proximidade = semelhança."),
    ("FP-Growth", "Algoritmo de itemsets frequentes que comprime as transações numa árvore de prefixos e minera sem gerar candidatos."),
    ("Glosa", "Recusa, total ou parcial, do pagamento de uma conta pelo gestor."),
    ("GMM", "Gaussian Mixture Model: clusterização probabilística por mistura de normais, ajustada pelo algoritmo EM."),
    ("Hellinger", "Transformação raiz quadrada de proporções; torna a distância euclidiana adequada a perfis composicionais."),
    ("HitRate@k", "Fração dos casos em que o item correto aparece entre as k primeiras sugestões."),
    ("Isolation Forest", "Detector de anomalias que mede quantos cortes aleatórios são precisos para isolar um ponto."),
    ("Itemset frequente", "Conjunto de itens que aparece junto em pelo menos uma fração mínima (suporte) das transações."),
    ("K-Means", "Clusterização que minimiza a soma das distâncias quadradas aos centróides."),
    ("Leave-one-out", "Protocolo de avaliação: esconder um item e verificar se o modelo o recupera."),
    ("Lift", "Confiança dividida pelo suporte do consequente; quanto A aumenta a chance de C em relação ao acaso."),
    ("LOF", "Local Outlier Factor: detector que compara a densidade local de um ponto com a de seus vizinhos."),
    ("Louvain", "Algoritmo de detecção de comunidades em grafos que maximiza a modularidade."),
    ("Modularidade", "Quanto as arestas dentro das comunidades excedem o esperado num grafo aleatório."),
    ("MRR", "Mean Reciprocal Rank: média de 1/posição do primeiro acerto."),
    ("NDCG", "Normalized Discounted Cumulative Gain: qualidade de um ranking com desconto logarítmico pela posição."),
    ("OPME", "Órteses, Próteses e Materiais Especiais (placas, parafusos, hastes, stents, cateteres…). Grupo 07 do SIGTAP."),
    ("PCA", "Análise de Componentes Principais: projeção linear nas direções de maior variância."),
    ("PMI / PPMI", "Informação mútua pontual: log da razão entre a co-ocorrência observada e a esperada; PPMI zera os negativos."),
    ("Procedimento principal", "Procedimento que motivou a internação; os demais são secundários."),
    ("ROC-AUC", "Probabilidade de um caso positivo receber escore maior que um negativo; 0,5 = acaso."),
    ("Scree plot", "Gráfico da variância explicada por componente, usado para escolher quantos manter."),
    ("SIGTAP", "Sistema de Gerenciamento da Tabela de Procedimentos, Medicamentos e OPM do SUS."),
    ("SIH/SUS", "Sistema de Informações Hospitalares do SUS; arquivos RD (por AIH) e SP (por ato faturado)."),
    ("Silhueta", "Medida de coesão e separação de cada ponto, de −1 a 1; a média resume o agrupamento."),
    ("Suporte", "Fração das transações que contêm um itemset."),
    ("SVD truncado", "Decomposição em valores singulares mantendo só os d maiores; melhor aproximação de posto d."),
    ("t-SNE", "Projeção não linear que preserva vizinhanças locais minimizando a divergência KL."),
    ("Trustworthiness", "Fração de vizinhanças da projeção que existiam de fato no espaço original."),
    ("UMAP", "Projeção não linear baseada em grafos de vizinhos e topologia; preserva estrutura local e parte da global."),
    ("Word2vec", "Família de modelos neurais de embedding de palavras; o skip-gram com amostragem negativa fatora implicitamente a PMI."),
]
TABELA([["Termo", "Definição"]] + [[f"<b>{a}</b>", b] for a, b in glos], larguras=[0.22, 0.78], junto=False)

# ================================================================== REFERÊNCIAS
H1("Referências")
refs = [
    "AGRAWAL, R.; SRIKANT, R. Fast algorithms for mining association rules. <i>VLDB</i>, 1994.",
    "HAN, J.; PEI, J.; YIN, Y. Mining frequent patterns without candidate generation. <i>ACM SIGMOD</i>, 2000.",
    "LEVY, O.; GOLDBERG, Y. Neural word embedding as implicit matrix factorization. <i>NeurIPS</i>, 2014.",
    "LEVY, O.; GOLDBERG, Y.; DAGAN, I. Improving distributional similarity with lessons learned from word embeddings. <i>TACL</i>, v. 3, 2015.",
    "MIKOLOV, T. et al. Distributed representations of words and phrases and their compositionality. <i>NeurIPS</i>, 2013.",
    "ECKART, C.; YOUNG, G. The approximation of one matrix by another of lower rank. <i>Psychometrika</i>, 1936.",
    "VAN DER MAATEN, L.; HINTON, G. Visualizing data using t-SNE. <i>JMLR</i>, 2008.",
    "McINNES, L.; HEALY, J.; MELVILLE, J. UMAP: Uniform Manifold Approximation and Projection. arXiv:1802.03426, 2018.",
    "VENNA, J.; KASKI, S. Neighborhood preservation in nonlinear projection methods. <i>ICANN</i>, 2001.",
    "ROUSSEEUW, P. Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. <i>J. Comput. Appl. Math.</i>, 1987.",
    "ESTER, M. et al. A density-based algorithm for discovering clusters (DBSCAN). <i>KDD</i>, 1996.",
    "CAMPELLO, R.; MOULAVI, D.; SANDER, J. Density-based clustering based on hierarchical density estimates. <i>PAKDD</i>, 2013.",
    "BLONDEL, V. et al. Fast unfolding of communities in large networks. <i>J. Stat. Mech.</i>, 2008.",
    "LIU, F. T.; TING, K. M.; ZHOU, Z. Isolation Forest. <i>ICDM</i>, 2008.",
    "BREUNIG, M. et al. LOF: identifying density-based local outliers. <i>ACM SIGMOD</i>, 2000.",
    "HUBERT, L.; ARABIE, P. Comparing partitions. <i>Journal of Classification</i>, 1985.",
    "LEGENDRE, P.; GALLAGHER, E. Ecologically meaningful transformations for ordination of species data (Hellinger). <i>Oecologia</i>, 2001.",
    "RASCHKA, S. MLxtend. <i>Journal of Open Source Software</i>, 2018.",
    "BRASIL. Ministério da Saúde. DATASUS. SIH/SUS – arquivos RD e SP. ftp.datasus.gov.br/dissemin/publicos/SIHSUS.",
    "BRASIL. Ministério da Saúde. SIGTAP – Tabela Unificada, competência 12/2025. ftp2.datasus.gov.br/pub/sistemas/tup.",
]
for r in refs:
    P(r)


# ------------------------------------------------------------------ montagem
class Doc(BaseDocTemplate):
    def __init__(self, f, **kw):
        super().__init__(f, **kw)
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate("p", [fr], onPage=self.rodape)])

    def rodape(self, c, doc):
        if doc.page == 1:
            return
        c.saveState()
        c.setFont("Sans", 8)
        c.setFillColor(colors.HexColor("#777777"))
        c.drawString(doc.leftMargin, 1.2 * cm, "Co-faturamento SIGTAP/OPME no SUS · Aprendizado Não Supervisionado")
        c.drawRightString(A4[0] - doc.rightMargin, 1.2 * cm, str(doc.page))
        c.setStrokeColor(CINZA)
        c.line(doc.leftMargin, 1.55 * cm, A4[0] - doc.rightMargin, 1.55 * cm)
        c.restoreState()

    def afterFlowable(self, f):
        if hasattr(f, "_toc"):
            nivel, texto = f._toc
            self.notify("TOCEntry", (nivel, texto, self.page))


doc = Doc(str(SAIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
          bottomMargin=2.2 * cm, title="Padrões de co-faturamento SIGTAP e OPME no SUS",
          subject="Aprendizado Não Supervisionado")
doc.multiBuild(story)
print("ok", SAIDA)
