"""Gera outputs/slides/apresentacao.pptx (editável; abre no Google Slides/PowerPoint).

Mesmo conteúdo e visual de apresentacao.html. Coordenadas em px de um canvas 1920x1080.
Uso: .venv/bin/python relatorio/gera_pptx.py
"""
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

BASE = Path(__file__).resolve().parent.parent
FIG = BASE / "outputs/figuras"
OUT = BASE / "outputs/slides/apresentacao.pptx"

EMU_PX = 12192000 / 1920  # 13,333 pol de largura
FONT = "Arial"

# paleta do deck HTML
BG, NAVY, ACCENT = "F7F6F2", "14213D", "1D5AA6"
INK, MUTED, BLUE, ORANGE = "2B3445", "4A5568", "1A63B8", "C2531A"
D_TEXT, D_MUTED, D_NUM, D_ORANGE = "C9D3E3", "BFCBE0", "7DB3F2", "F4894F"
WHITE, LIGHT = "FFFFFF", "F7F6F2"


def px(v):
    return Emu(int(v * EMU_PX))


def rgb(h):
    return RGBColor.from_string(h)


def fs(pxsize):
    """px do canvas 1920 -> pt (slide de 960 pt de largura)."""
    return Pt(pxsize * 0.5)


prs = Presentation()
prs.slide_width, prs.slide_height = px(1920), px(1080)
BLANK = prs.slide_layouts[6]


def new_slide(theme="light", notes=""):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb({"light": BG, "dark": NAVY, "accent": ACCENT}[theme])
    s.theme = theme
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def add_runs(p, text, size, color, bold=False, italic=False):
    """Texto com **negrito** inline."""
    for i, part in enumerate(re.split(r"\*\*", text)):
        if not part:
            continue
        r = p.add_run()
        r.text = part
        f = r.font
        f.name, f.size, f.color.rgb = FONT, fs(size), rgb(color)
        f.bold = bold or (i % 2 == 1)
        f.italic = italic


def fill_tf(tf, paras, margin=(0, 0, 0, 0), anchor=MSO_ANCHOR.TOP):
    """paras: lista de dicts {t, size, color, bold, italic, gap, align, bullet}."""
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (px(m) for m in margin)
    tf.vertical_anchor = anchor
    for i, d in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = d.get("align", PP_ALIGN.LEFT)
        p.line_spacing = d.get("ls", 1.15)
        if i and "gap" in d:
            p.space_before = fs(d["gap"])
        if d.get("bullet"):
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(px(36))))
            pPr.set("indent", str(int(-px(36))))
            bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
            pPr.append(bu)
        add_runs(p, d["t"], d["size"], d["color"], d.get("bold", False), d.get("italic", False))


def text(s, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name=None):
    tb = s.shapes.add_textbox(px(x), px(y), px(w), px(h))
    if name:
        tb.name = name
    fill_tf(tb.text_frame, paras if isinstance(paras, list) else [paras], anchor=anchor)
    return tb


def T(t, size, color, **kw):
    return dict(t=t, size=size, color=color, **kw)


def head(s, eyebrow, title):
    dark = s.theme != "light"
    ec = {"light": BLUE, "dark": D_ORANGE, "accent": "FFE1CF"}[s.theme]
    text(s, 128, 128, 1664, 40, T(eyebrow.upper(), 26, ec, bold=True), name="Sobretítulo")
    if title:
        text(s, 128, 176, 1664, 90, T(title, 54, LIGHT if dark else NAVY, bold=True, ls=1.05), name="Título")


def card(s, x, y, w, h, paras, kind="card"):
    styles = {"card": (WHITE, "E2DED4"), "hl": ("EEF4FC", BLUE), "navy": ("1E2D4F", "33476F")}
    fill, line = styles[kind]
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
    sh.adjustments[0] = min(0.5, 16 / min(w, h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.line.color.rgb = rgb(line)
    sh.line.width = px(2)
    sh.shadow.inherit = False
    fill_tf(sh.text_frame, paras, margin=(32, 28, 32, 28))
    return sh


def card_content(s, kind, step=None, num=None, num_orange=False, h3=None, label=None, small=False):
    dark = kind == "navy" or (s.theme == "dark")
    out = []
    if step:
        out.append(T(step, 26, ORANGE if not dark else D_ORANGE, bold=True))
    if num:
        c = (D_ORANGE if num_orange else D_NUM) if dark else (ORANGE if num_orange else BLUE)
        out.append(T(num, 84, c, bold=True, ls=1.0, gap=4))
    if h3:
        out.append(T(h3, 32 if not small else 28, LIGHT if dark else NAVY, bold=True, ls=1.1, gap=6))
    if label:
        sz = 24 if small else 26
        for k, ln in enumerate(label.split("\n")):
            out.append(T(ln, sz, D_MUTED if dark else MUTED, ls=1.3, gap=10 if k == 0 else 2))
    return out


def grid(s, y, h, items, cols, kind="card", x0=128, width=1664, gap=28, small=False):
    w = (width - gap * (cols - 1)) / cols
    for i, it in enumerate(items):
        r, c = divmod(i, cols)
        k = it.pop("kind", kind)
        card(s, x0 + c * (w + gap), y + r * (h + gap), w, h, card_content(s, k, small=small, **it), k)


def quote(s, x, y, w, h, t):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
    sh.adjustments[0] = 12 / h
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(WHITE)
    sh.line.color.rgb = rgb(BLUE)
    sh.line.width = px(3)
    sh.shadow.inherit = False
    fill_tf(sh.text_frame, [T(t, 32, NAVY, italic=True, ls=1.3)], margin=(40, 24, 40, 24), anchor=MSO_ANCHOR.MIDDLE)


def table(s, x, y, w, rows, colw=None, row_h=58, size=24):
    nr, nc = len(rows), len(rows[0])
    gs = s.shapes.add_table(nr, nc, px(x), px(y), px(w), px(row_h * nr))
    tb = gs.table
    colw = colw or [1 / nc] * nc
    for j, f in enumerate(colw):
        tb.columns[j].width = px(w * f)
    for i, row in enumerate(rows):
        tb.rows[i].height = px(row_h)
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if i == 0 else (WHITE if i % 2 else "EFEDE7"))
            fill_tf(cell.text_frame, [T(val, size, WHITE if i == 0 else INK, bold=(i == 0))],
                    margin=(14, 8, 14, 8), anchor=MSO_ANCHOR.MIDDLE)
    return gs


def image(s, name, x, y, w, h, alt):
    """Imagem com 'object-fit: contain' dentro da caixa, centralizada."""
    iw, ih = Image.open(FIG / name).size
    sc = min(w / iw, h / ih)
    dw, dh = iw * sc, ih * sc
    pic = s.shapes.add_picture(str(FIG / name), px(x + (w - dw) / 2), px(y + (h - dh) / 2), px(dw), px(dh))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def note(s, x, y, w, h, t, size=26):
    c = D_MUTED if s.theme == "dark" else MUTED
    return text(s, x, y, w, h, T(t, size, c, ls=1.3))


def lead(s, x, y, w, h, t):
    c = {"light": INK, "dark": D_TEXT, "accent": LIGHT}[s.theme]
    return text(s, x, y, w, h, T(t, 34, c, ls=1.3))


def bullets(s, x, y, w, h, items, size=30):
    c = D_TEXT if s.theme == "dark" else INK
    text(s, x, y, w, h, [T(it, size, c, bullet=True, ls=1.3, gap=10) for it in items])


# 1 ---------------------------------------------------------------- capa
s = new_slide("dark", "Apresentar o tema: descobrir, sem rótulos, o que costuma ser faturado junto nas internações do SUS e usar isso para alertar o faturista.")
text(s, 128, 330, 1664, 40, T("APRENDIZADO NÃO SUPERVISIONADO · TRABALHO FINAL", 26, D_ORANGE, bold=True))
text(s, 128, 386, 1664, 330, T("Padrões de co-faturamento de procedimentos SIGTAP e OPME no SUS", 88, LIGHT, bold=True, ls=1.0), name="Título")
lead(s, 128, 750, 1500, 120, "Regras de associação, embedding, redução de dimensionalidade e clusterização para alertar o faturista sobre itens possivelmente não faturados")
note(s, 128, 900, 1664, 44, "SIH/SUS · 9 estados do Nordeste · 2024–2025 · 7,4 milhões de internações")

# 2 ---------------------------------------------------------------- problema
s = new_slide("light", "A compatibilidade SIGTAP não diz, por exemplo, que a placa aparece em 37% das cirurgias de fêmur. Essa informação está espalhada em milhões de contas públicas.")
head(s, "1 · Problemática", "O faturista monta cada conta à mão, a partir do prontuário")
grid(s, 310, 340, [
    dict(h3="Uma internação, uma AIH", label="O hospital lança o procedimento principal, os secundários, exames, diárias e as OPME (placas, hastes, stents), cada um com um código SIGTAP."),
    dict(h3="Item esquecido", label="Uma OPME usada ou um exame que não entra na conta é receita que o hospital simplesmente deixa de receber."),
    dict(h3="Conta atípica", label="Uma conta fora do padrão do procedimento aumenta o risco de glosa (recusa do pagamento) e de auditoria."),
], 3)
quote(s, 128, 700, 1664, 130, "A tabela SIGTAP diz o que é **permitido**. Ninguém diz ao faturista o que é **usual**.")

# 3 ---------------------------------------------------------------- pergunta
s = new_slide("accent", "Reforçar o uso ético: o alerta é para conferência. E explicar por que é não supervisionado: só temos transações, nenhuma variável-alvo.")
head(s, "Pergunta de pesquisa", None)
text(s, 128, 300, 1664, 300, T("“Hoje faturo o procedimento X. No mercado, X costuma vir com a OPME Y e o secundário K?”", 72, LIGHT, bold=True, ls=1.1), anchor=MSO_ANCHOR.MIDDLE, name="Título")
lead(s, 128, 700, 800, 230, "Se sim, a ausência de Y ou K é um sinal para **conferir o prontuário**, nunca para incluir o item automaticamente.")
lead(s, 992, 700, 800, 230, "Não existe rótulo de “conta incompleta”: o conhecimento tem de ser descoberto na estrutura dos dados. É um problema **não supervisionado**.")

# 4 ---------------------------------------------------------------- dataset
s = new_slide("light", "RD tem 113 colunas, usamos 16; SP tem 36, usamos 4. A divisão é temporal: aprende-se com o passado (5,5 milhões de contas) e avalia-se no segundo semestre de 2025 (1,9 milhão).")
head(s, "2 · O dataset", "432 arquivos públicos do DATASUS, de 27 GB a 0,44 GB")
grid(s, 300, 290, [
    dict(num="2,4 GB", label="dado bruto compactado (.dbc): RD e SP, 9 UFs × 24 meses"),
    dict(num="27,3 GB", label="o mesmo dado descompactado (.dbf), lido um arquivo por vez"),
    dict(num="95,5 mi", label="registros brutos: 7,4 mi internações + 88 mi atos faturados"),
    dict(num="0,44 GB", num_orange=True, label="base limpa em Parquet, 62 vezes menor", kind="hl"),
], 4)
table(s, 128, 630, 1664, [
    ["Internações (AIHs)", "Pares conta–item", "Hospitais", "Itens modelados", "Treino / teste"],
    ["7.395.780", "61.862.664", "1.706", "2.572 (237 OPME)", "jan/24–jun/25 · jul–dez/25"],
], colw=[.18, .18, .12, .2, .32], row_h=60, size=26)
note(s, 128, 800, 1664, 90, "Fontes: SIH/SUS (RD = uma linha por AIH; SP = uma linha por ato faturado) e Tabela SIGTAP 12/2025 (4.957 procedimentos, 12.133 compatibilidades).")

# 5 ---------------------------------------------------------------- espaço amostral
s = new_slide("light", "Ω é o conjunto das partes do vocabulário de itens. Enumerar tudo é impossível; a propriedade Apriori e a esparsidade permitem podar quase todo o espaço.")
head(s, "2 · Espaço amostral", "Cada conta é um subconjunto de 2.572 itens possíveis")
table(s, 128, 300, 1664, [
    ["Objeto", "Quantidade possível", "Observado nos dados"],
    ["Contas possíveis, |Ω| = 2^V", "≈ 10⁷⁷⁴", "7,4 milhões de contas"],
    ["Pares de itens", "3,3 milhões", "106 mil pares com lift ≥ 2"],
    ["Trios de itens", "2,8 bilhões", "676 mil regras de 2 antecedentes"],
    ["Células da matriz conta × item", "19 bilhões", "62 milhões não nulas (0,33%)"],
], colw=[.38, .28, .34], row_h=58, size=26)
grid(s, 640, 240, [
    dict(h3="Censo, não amostra", label="Todas as AIHs normais do Nordeste no período entram. A esparsidade (8 itens por conta) é o que torna a busca tratável."),
    dict(h3="Amostras só onde o algoritmo é caro", label="FP-Growth: 300 mil contas · avaliação: 100 mil · anomalias: 60 mil · bootstrap: 10 × 1 milhão. Semente fixa 42."),
], 2)

# 6 ---------------------------------------------------------------- mineração
s = new_slide("light", "Cada conta vira uma cesta de compras: os itens são os códigos SIGTAP distintos lançados nela. A conta média tem 8,4 itens.")
head(s, "2 · Processo de mineração (KDD)", "Do arquivo bruto às transações, em cinco etapas")
grid(s, 310, 440, [
    dict(step="1", h3="Seleção", label="Download por FTP de 216 pares RD/SP e da SIGTAP; 3 processos em paralelo, retomável."),
    dict(step="2", h3="Limpeza", label="DBC → DBF com leitor vetorizado (memmap); só AIHs normais; deduplicação; atos sem AIH descartados."),
    dict(step="3", h3="Transformação", label="Agregação por (AIH, item); itens em ≥ 30 AIHs; tipos compactos; matriz esparsa X e C = XᵀX."),
    dict(step="4", h3="Mineração", label="Regras, embedding, redução de dimensionalidade, clusterização e anomalias."),
    dict(step="5", h3="Avaliação", label="Métricas, baselines, comparação com a SIGTAP; alerta, lacunas e contas atípicas."),
], 5, gap=20, small=True)
note(s, 128, 800, 1664, 50, "Pipeline completo a partir dos Parquet: **12,6 minutos**, pico de **3,1 GB de RAM**, numa máquina de 7 GB.")

# 7 ---------------------------------------------------------------- regras
s = new_slide("light", "Lift é a métrica-chave: hemograma tem confiança alta com tudo, mas lift perto de 1; a OPME específica tem lift de centenas.")
head(s, "3 · Regras de associação", "702 mil regras sobre o que é faturado junto")
grid(s, 300, 240, [
    dict(num="26 mil", label="regras A → C exatas, contadas com XᵀX na base inteira"),
    dict(num="676 mil", label="regras {A, B} → C, FP-Growth em 300 mil contas"),
    dict(num="11,5 mil", num_orange=True, label="apontam uma OPME", kind="hl"),
], 3)
image(s, "02b_apriori_vs_fpgrowth.png", 128, 572, 1100, 381, "Tempo e pico de memória de Apriori padrão, Apriori low_memory e FP-Growth com 10, 25 e 50 mil contas")
text(s, 1260, 572, 532, 380, [
    T("Os três algoritmos acham os mesmos itemsets. O Apriori padrão usou 750 MB com 10 mil contas e estourou 1,5 GB com 25 mil.", 26, MUTED, ls=1.3),
    T("Filtros: confiança ≥ 0,3 e lift ≥ 1,5. Métricas: suporte, confiança, lift, leverage, convicção, Zhang, Jaccard, certeza, Kulczynski.", 26, MUTED, ls=1.3, gap=24),
])

# 8 ---------------------------------------------------------------- alerta
s = new_slide("light", "A popularidade nunca acerta OPME porque nenhuma OPME está entre os itens mais frequentes. Em Sergipe sozinho o acerto era 69%; com 1.706 hospitais a prática varia mais.")
head(s, "3 · O alerta", "O item esquecido aparece no top-5 em 48% das contas")
quote(s, 128, 300, 1664, 130, "“Em 89% das contas com operação cesariana o mercado também fatura anestesia obstétrica. Verifique se foi realizado.”")
table(s, 128, 470, 1664, [
    ["Modelo", "HitRate@5 geral", "HitRate@5 OPME", "MRR geral"],
    ["Regras (1 e 2 antecedentes)", "0,478", "0,526", "0,389"],
    ["Co-ocorrência com 1 item", "0,444", "0,532", "0,363"],
    ["Popularidade (baseline)", "0,298", "0,000", "0,233"],
], colw=[.4, .2, .2, .2], row_h=60, size=26)
note(s, 128, 740, 1664, 100, "Avaliação leave-one-out: esconder um item em 100 mil contas de jul–dez/2025 (nunca vistas) e ver se o modelo o recupera. Nenhuma sugestão incompatível com a SIGTAP.")

# 9 ---------------------------------------------------------------- embedding
s = new_slide("dark", "Hipótese distribucional: conhece-se um item pela companhia que ele mantém. Uma conta é representada pela média dos vetores dos seus itens, usada na detecção de anomalias.")
head(s, "4 · Embedding", "Itens como palavras, contas como frases")
grid(s, 300, 300, [
    dict(step="1", h3="Incidência", label="X: 7,4 mi contas × 2.572 itens, binária e esparsa"),
    dict(step="2", h3="Co-ocorrência", label="C = XᵀX, somada em blocos de contas; diagonal zerada"),
    dict(step="3", h3="PPMI", label="log do observado sobre o esperado; negativos viram 0"),
    dict(step="4", h3="SVD truncado", label="Z = U·Σ truncados em d = 32: melhor aproximação de posto 32"),
    dict(step="5", h3="Normalização", label="vetores unitários: semelhança = cosseno"),
], 5, kind="navy", gap=20, small=True)
lead(s, 128, 660, 1664, 110, "PMI(i, j) = log [ P(i, j) / P(i)·P(j) ]: mede se dois itens aparecem juntos mais do que o acaso prevê. É o logaritmo do lift.")
note(s, 128, 810, 1664, 100, "Equivale ao word2vec: o skip-gram fatora implicitamente a matriz PMI (Levy e Goldberg, 2014). Aqui a fatoração é explícita, determinística e leva menos de 1 segundo.")

# 10 --------------------------------------------------------------- dimensões
s = new_slide("light", "Sem informação clínica nenhuma, o embedding reconstrói os pacotes de cuidado. Os vizinhos cruzam grupos SIGTAP: cirurgia, OPME, exame e diária.")
head(s, "4 · Escolha das dimensões", "32 dimensões bastam, e os vizinhos fazem sentido clínico")
image(s, "05f_embedding_dimensoes.png", 128, 310, 760, 497, "Variância explicada, vizinhos associados e vizinhos no mesmo subgrupo SIGTAP para 8, 16, 32, 64 e 128 dimensões")
card(s, 920, 310, 872, 180, card_content(s, "card", h3="Placa com parafuso deslizante", label="→ cirurgia de fratura transtrocanteriana (0,995)\n→ haste femoral curta (0,986)"))
card(s, 920, 514, 872, 180, card_content(s, "card", h3="Operação cesariana", label="→ anestesia obstétrica (0,999)\n→ diária de acompanhante de gestante (0,999)"))
note(s, 920, 720, 872, 150, "Com d = 32, 67% dos 10 vizinhos têm associação real (PPMI > 0); com 128, 73%. O ganho depois do cotovelo é pequeno.")

# 11 --------------------------------------------------------------- redução
s = new_slide("light", "Alta dimensão intrínseca: dezenas de especialidades quase independentes. Clusterizamos no espaço de 32 dimensões; o 2D serve só para ver. Trustworthiness penaliza vizinhanças falsas criadas pela projeção.")
head(s, "5 · Redução de dimensionalidade", "A estrutura existe, mas é não linear")
grid(s, 300, 260, [
    dict(num="52", label="componentes do PCA para 50% da variância"),
    dict(num="0,838", num_orange=True, label="trustworthiness do PCA em 2D"),
    dict(num="0,995", label="trustworthiness do t-SNE"),
    dict(num="0,991", label="trustworthiness do UMAP"),
], 4)
image(s, "05b_projecoes_2d.png", 128, 590, 1664, 370, "O mesmo embedding projetado em 2D por PCA, t-SNE e UMAP, com as OPME em laranja")

# 12 --------------------------------------------------------------- clusters
s = new_slide("light", "k = 35 pela silhueta máxima numa varredura de 5 a 80. O DBSCAN falha porque obstetrícia é densíssima e neurocirurgia é esparsa; o HDBSCAN resolve isso, mas só se compromete com os núcleos.")
head(s, "6 · Clusterização dos itens", "Seis algoritmos, um mesmo espaço")
table(s, 128, 290, 1664, [
    ["Algoritmo", "Clusters", "% ruído", "Silhueta", "NMI SIGTAP", "Leitura"],
    ["K-Means", "35", "0", "0,459", "0,519", "escolhido; ARI bootstrap 0,65"],
    ["Hierárquico (Ward)", "35", "0", "0,381", "0,521", "average: cofenética 0,80"],
    ["GMM", "75", "0", "0,285", "0,520", "BIC escolhe 75; fragmenta"],
    ["DBSCAN", "2", "1", "0,187", "0,026", "falha: densidades diferentes"],
    ["HDBSCAN", "43", "44", "0,620", "0,675", "nítido, mas 44% de ruído"],
    ["Louvain (grafo de lift)", "11", "6", "0,196", "0,372", "modularidade 0,39"],
    ["SIGTAP (referência)", "54", "0", "−0,148", "1,000", "classificação oficial"],
], colw=[.26, .1, .09, .1, .11, .34], row_h=60, size=25)
note(s, 128, 800, 1664, 120, "Métricas internas: silhueta, Davies–Bouldin, Calinski–Harabasz, inércia, BIC/AIC. Externas: ARI, AMI, NMI, homogeneidade, completude, V-measure. Estabilidade: 10 reamostras bootstrap.")

# 13 --------------------------------------------------------------- achado
s = new_slide("dark", "A tabela classifica o que o item é; os clusters mostram com o que ele é usado. É essa estrutura que o alerta precisa.")
head(s, "6 · O achado central", "A tabela oficial não descreve o uso real")
grid(s, 300, 250, [
    dict(num="−0,15", num_orange=True, label="silhueta da classificação SIGTAP"),
    dict(num="0,46", label="silhueta do K-Means (k = 35)"),
], 2, kind="navy", width=900)
lead(s, 128, 590, 900, 110, "66% dos clusters misturam grupos SIGTAP: cirurgia + OPME + exame + diária.")
bullets(s, 128, 720, 900, 220, [
    "Joelho: prótese, componentes, cimento",
    "Fêmur: cirurgia, haste, placa, radiografia",
    "AVC: angiografia, microcateter, microguia",
])
image(s, "07_mapa_itens_umap.png", 1092, 300, 700, 527, "Mapa UMAP dos itens colorido pelos 35 clusters do K-Means, com as OPME destacadas")

# 14 --------------------------------------------------------------- hospitais
s = new_slide("light", "Comparar uma maternidade com a média geral é injusto. A referência exclui o próprio hospital (leave-hospital-out).")
head(s, "7 · Hospitais e lacunas", "Cada hospital é comparado com seus pares")
image(s, "08a_hospitais_pca.png", 128, 300, 600, 467, "Hospitais nos dois primeiros componentes principais, com três clusters")
grid(s, 300, 220, [
    dict(num="634", label="clínico geral"),
    dict(num="286", label="cirúrgico"),
    dict(num="479", label="materno-infantil"),
], 3, x0=768, width=1024)
note(s, 768, 545, 1024, 90, "Perfil = proporção das AIHs por subgrupo; transformação de Hellinger; PCA com 11 componentes (90%); K-Means k = 3, silhueta 0,46.")
card(s, 768, 660, 1024, 260, card_content(s, "hl", h3="24.319 alertas em 1.357 hospitais", label="693 de OPME. Alerta quando a taxa do hospital fica 30 pontos abaixo dos pares e z ≤ −3. Potencial bruto: R$ 105 milhões, um teto, não uma estimativa."), "hl")

# 15 --------------------------------------------------------------- anomalias
s = new_slide("light", "Variáveis de coerência: PMI médio da conta, itens esperados ausentes, valor relativo à mediana do mesmo procedimento.")
head(s, "8 · Contas atípicas", "Cada detector enxerga um tipo de erro")
table(s, 128, 300, 760, [
    ["Anomalia injetada", "Melhor detector", "ROC-AUC"],
    ["Conta incompleta", "Isolation Forest + embedding", "0,90"],
    ["Itens estranhos", "LOF + embedding", "0,76"],
    ["Valor inflado", "Isolation Forest + coerência", "0,75"],
], colw=[.34, .46, .2], row_h=78, size=25)
note(s, 128, 650, 760, 280, "Avaliação por injeção sintética: 2,5% de cada tipo em 60 mil contas do teste, com rótulo conhecido. IF e LOF concordam pouco (Spearman 0,2–0,3): o ideal é um comitê.")
image(s, "09b_anomalias_por_variaveis.png", 920, 300, 872, 510, "ROC-AUC de Isolation Forest e LOF com três conjuntos de variáveis")

# 16 --------------------------------------------------------------- desafios
s = new_slide("light", "Boa parte do trabalho foi engenharia: tipos compactos (int32, int16, float32), leitura por row groups e amostras só onde o algoritmo é caro.")
head(s, "9 · Desafios", "7,4 milhões de contas numa máquina de 7 GB")
grid(s, 310, 280, [
    dict(h3="Apriori estourou a RAM", label="Comparação em subprocesso vigiado; FP-Growth e low_memory"),
    dict(h3="XᵀX não cabia", label="Soma em blocos de 2 milhões de lançamentos"),
    dict(h3="Contagem duplicada", label="Corte na fronteira entre contas; validado contra o exato (diferença 0)"),
    dict(h3="27 GB de DBF", label="Leitor memmap, um arquivo por vez; disco liberado para caber"),
    dict(h3="Hospitais heterogêneos", label="Acerto caiu de 69% (SE) para 48%; comparação com pares"),
    dict(h3="Alertas genéricos", label="Hemograma no topo; lift mínimo 3 prioriza o específico"),
], 3)

# 17 --------------------------------------------------------------- limitações
s = new_slide("light", "Insistir que a ferramenta serve para recuperar receita legítima e evitar glosa.")
head(s, "10 · Limitações e uso ético", "O alerta pede conferência, nunca inclusão")
bullets(s, 128, 310, 1664, 620, [
    "Associação não é necessidade clínica: só o prontuário confirma o que foi feito.",
    "O mercado também erra; o filtro SIGTAP reduz, mas não elimina, esse risco.",
    "Só SUS e só internação: sem saúde suplementar nem ambulatório (SIA).",
    "Regras de 2 antecedentes vêm de uma amostra de 300 mil contas.",
    "A avaliação simula esquecimentos; o efeito real exige auditoria de prontuários.",
    "Os 3 perfis de hospital são grosseiros; regras por perfil são o próximo passo.",
], size=32)

# 18 --------------------------------------------------------------- conclusões
s = new_slide("dark", "Fechar com a ideia central: a tabela classifica o que o item é; os dados mostram com o que ele é usado.")
head(s, "Conclusões", "Os dados revelam os pacotes de cuidado")
grid(s, 300, 210, [
    dict(h3="Regras", label="Alertas explicáveis que recuperam o item esquecido em 48% das contas (53% para OPME), contra 30% do baseline."),
    dict(h3="Embedding", label="PPMI + SVD, a versão explícita do word2vec, aprende os pacotes em 32 dimensões."),
    dict(h3="Redução", label="Alta dimensão intrínseca e estrutura não linear: t-SNE e UMAP preservam 99% das vizinhanças."),
    dict(h3="Clusters", label="35 grupos estáveis que misturam procedimento, OPME, exame e diária; a SIGTAP tem silhueta negativa."),
], 2, kind="navy")
note(s, 128, 800, 1664, 100, "Próximos passos: regras por perfil de hospital, dados ambulatoriais (SIA) e validação com auditores em prontuários reais.")

prs.core_properties.title = "Co-faturamento SIGTAP e OPME no SUS"
prs.save(OUT)
print(OUT, len(prs.slides), "slides")
