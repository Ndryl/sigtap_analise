"""Gera os arquivos do deck (project/deck.json, deck.css e slides)."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent / "deck"
(ROOT / "project/slides").mkdir(parents=True, exist_ok=True)

IMG = {
    "apriori": "/_blob/7755bcf26b8eaf6ff49013f5d8b5c72c",
    "opme": "/_blob/99e01dbd3556c63d9d3b4621aa920f13",
    "emb": "/_blob/5fe0d5dff1e3f84409b9b3b52588c92f",
    "scree": "/_blob/76f4b0db0feaa9c5954d63b807e0d221",
    "proj": "/_blob/6dc89bf96c21f8038874f5976ead4b64",
    "mapa": "/_blob/8cbc3d8933aca03b3bdce40a82ddaae7",
    "hosp": "/_blob/41a383e819d0c529f7995c0b78d1a693",
    "anom": "/_blob/eda7e766999af551b1f354b591d7e7ac",
    "kmeans": "/_blob/c5d2763bd2aa01b9edc55f57046a3054",
    "sigtap": "/_blob/e4e85bc011427fef2f64c2774259932b",
}

CSS = """
section { box-sizing:border-box; padding:128px; background:#F7F6F2; color:#2B3445;
  font-family:'Inter', Arial, sans-serif; display:flex; flex-direction:column; gap:36px; }
section.dark { background:#14213D; color:#C9D3E3; }
section.accent { background:#1D5AA6; color:#F7F6F2; }
p { font-size:28px; line-height:1.4; }
h1 { font-family:'Space Grotesk', Arial, sans-serif; font-size:96px; line-height:1.05; font-weight:700; color:#F7F6F2; }
h2 { font-family:'Space Grotesk', Arial, sans-serif; font-size:60px; line-height:1.1; font-weight:600; color:#14213D; }
.dark h2, .accent h2 { color:#F7F6F2; }
h3 { font-family:'Space Grotesk', Arial, sans-serif; font-size:34px; line-height:1.15; font-weight:600; color:#14213D; }
.dark h3 { color:#F7F6F2; }
.eyebrow { font-size:26px; font-weight:600; letter-spacing:2px; text-transform:uppercase; color:#1A63B8; }
.dark .eyebrow { color:#F4894F; }
.accent .eyebrow { color:#FFE1CF; }
.lead { font-size:34px; line-height:1.4; }
.dark .lead { color:#C9D3E3; }
.statement { font-family:'Space Grotesk', Arial, sans-serif; font-size:72px; line-height:1.15; font-weight:600; color:#F7F6F2; }
.row { display:flex; gap:32px; }
.col { display:flex; flex-direction:column; gap:24px; }
.grow { flex:1; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:28px; }
.grid3 { display:grid; grid-template-columns:1fr 1fr 1fr; gap:28px; }
.grid4 { display:grid; grid-template-columns:1fr 1fr 1fr 1fr; gap:28px; }
.grid5 { display:grid; grid-template-columns:1fr 1fr 1fr 1fr 1fr; gap:20px; }
.card { background:#FFFFFF; border:2px solid #E2DED4; border-radius:16px; padding:30px 32px;
  display:flex; flex-direction:column; gap:12px; animation:rise 600ms ease-out both;
  animation-delay:calc(var(--i, 0) * 110ms); }
.card.navy { background:#1E2D4F; border-color:#33476F; }
.card.hl { border-color:#1A63B8; background:#EEF4FC; }
.step { font-size:26px; font-weight:600; color:#C2531A; }
.num { font-family:'Space Grotesk', Arial, sans-serif; font-size:84px; line-height:1; font-weight:700; color:#1A63B8; }
.num.orange { color:#C2531A; }
.dark .num { color:#7DB3F2; }
.dark .num.orange { color:#F4894F; }
.label { font-size:26px; line-height:1.35; color:#4A5568; }
.dark .label { color:#BFCBE0; }
.small { font-size:24px; line-height:1.4; color:#4A5568; }
.dark .small { color:#BFCBE0; }
.note { font-size:26px; line-height:1.4; color:#4A5568; }
.dark .note { color:#BFCBE0; }
.mono { font-family:'Inter', Arial, sans-serif; font-weight:600; color:#14213D; }
.quote { background:#FFFFFF; border-left:8px solid #1A63B8; border-radius:12px; padding:28px 36px; }
.quote-text { font-size:32px; line-height:1.4; font-style:italic; color:#14213D; }
.fig { background:#FFFFFF; border-radius:16px; object-fit:contain; }
.tbl { font-size:26px; color:#2B3445; width:100%; }
ul.list { font-size:30px; line-height:1.45; color:#2B3445; }
.dark ul.list { color:#C9D3E3; }
.pill { font-size:24px; font-weight:600; color:#14213D; background:#FFE1CF; border-radius:999px; padding:6px 18px; }
.grid5 h3 { font-size:30px; }
@keyframes rise { from { opacity:0; transform:translateY(24px); } }
"""

slides = {}


def S(id_, html, cls="", notas=""):
    c = f' class="{cls}"' if cls else ""
    aside = f"\n<aside>{notas}</aside>" if notas else ""
    for k, v in IMG.items():
        html = html.replace(f"%({k})s", v)
    slides[id_] = f'<section id="{id_}"{c} data-transition="fade">\n{html.strip()}{aside}\n</section>\n'


# 1 -------------------------------------------------------------------- capa
S("cover", """
<div class="grow"></div>
<p class="eyebrow">Aprendizado Não Supervisionado · Trabalho final</p>
<h1>Padrões de co-faturamento de procedimentos SIGTAP e OPME no SUS</h1>
<p class="lead">Regras de associação, embedding, redução de dimensionalidade e clusterização para alertar o faturista sobre itens possivelmente não faturados</p>
<p class="note">SIH/SUS · 9 estados do Nordeste · 2024–2025 · 7,4 milhões de internações</p>
""", "dark", "Apresentar o tema: descobrir, sem rótulos, o que costuma ser faturado junto nas internações do SUS e usar isso para alertar o faturista.")

# 2 -------------------------------------------------------------------- problema
S("problema", """
<p class="eyebrow">1 · Problemática</p>
<h2>O faturista monta cada conta à mão, a partir do prontuário</h2>
<div class="grid3">
<div class="card" style="--i:0"><h3>Uma internação, uma AIH</h3><p class="label">O hospital lança o procedimento principal, os secundários, exames, diárias e as OPME (placas, hastes, stents), cada um com um código SIGTAP.</p></div>
<div class="card" style="--i:1"><h3>Item esquecido</h3><p class="label">Uma OPME usada ou um exame que não entra na conta é receita que o hospital simplesmente deixa de receber.</p></div>
<div class="card" style="--i:2"><h3>Conta atípica</h3><p class="label">Uma conta fora do padrão do procedimento aumenta o risco de glosa (recusa do pagamento) e de auditoria.</p></div>
</div>
<div class="quote"><p class="quote-text">A tabela SIGTAP diz o que é <b>permitido</b>. Ninguém diz ao faturista o que é <b>usual</b>.</p></div>
""", "", "A compatibilidade SIGTAP não diz, por exemplo, que a placa aparece em 37% das cirurgias de fêmur. Essa informação está espalhada em milhões de contas públicas.")

# 3 -------------------------------------------------------------------- pergunta
S("pergunta", """
<p class="eyebrow">Pergunta de pesquisa</p>
<div class="grow"></div>
<p class="statement">“Hoje faturo o procedimento X. No mercado, X costuma vir com a OPME Y e o secundário K?”</p>
<div class="grow"></div>
<div class="row">
<p class="lead grow">Se sim, a ausência de Y ou K é um sinal para <b>conferir o prontuário</b>, nunca para incluir o item automaticamente.</p>
<p class="lead grow">Não existe rótulo de “conta incompleta”: o conhecimento tem de ser descoberto na estrutura dos dados. É um problema <b>não supervisionado</b>.</p>
</div>
""", "accent", "Reforçar o uso ético: o alerta é para conferência. E explicar por que é não supervisionado: só temos transações, nenhuma variável-alvo.")

# 4 -------------------------------------------------------------------- dataset
S("dataset", """
<p class="eyebrow">2 · O dataset</p>
<h2>432 arquivos públicos do DATASUS, de 27 GB a 0,44 GB</h2>
<div class="grid4">
<div class="card" style="--i:0"><p class="num">2,4 GB</p><p class="label">dado bruto compactado (.dbc): RD e SP, 9 UFs × 24 meses</p></div>
<div class="card" style="--i:1"><p class="num">27,3 GB</p><p class="label">o mesmo dado descompactado (.dbf), lido um arquivo por vez</p></div>
<div class="card" style="--i:2"><p class="num">95,5 mi</p><p class="label">registros brutos: 7,4 mi internações + 88 mi atos faturados</p></div>
<div class="card hl" style="--i:3"><p class="num orange">0,44 GB</p><p class="label">base limpa em Parquet, 62 vezes menor</p></div>
</div>
<table class="tbl">
<tr><th>Internações (AIHs)</th><th>Pares conta–item</th><th>Hospitais</th><th>Itens modelados</th><th>Treino / teste</th></tr>
<tr><td>7.395.780</td><td>61.862.664</td><td>1.706</td><td>2.572 (237 OPME)</td><td>jan/24–jun/25 · jul–dez/25</td></tr>
</table>
<p class="note">Fontes: SIH/SUS (RD = uma linha por AIH; SP = uma linha por ato faturado) e Tabela SIGTAP 12/2025 (4.957 procedimentos, 12.133 compatibilidades).</p>
""", "", "RD tem 113 colunas, usamos 16; SP tem 36, usamos 4. A divisão é temporal: aprende-se com o passado (5,5 milhões de contas) e avalia-se no segundo semestre de 2025 (1,9 milhão).")

# 5 -------------------------------------------------------------------- espaço amostral
S("espaco", """
<p class="eyebrow">2 · Espaço amostral</p>
<h2>Cada conta é um subconjunto de 2.572 itens possíveis</h2>
<table class="tbl">
<tr><th style="width:38%">Objeto</th><th style="width:28%">Quantidade possível</th><th>Observado nos dados</th></tr>
<tr><td>Contas possíveis, |Ω| = 2<sup>V</sup></td><td>≈ 10<sup>774</sup></td><td>7,4 milhões de contas</td></tr>
<tr><td>Pares de itens</td><td>3,3 milhões</td><td>106 mil pares com lift ≥ 2</td></tr>
<tr><td>Trios de itens</td><td>2,8 bilhões</td><td>676 mil regras de 2 antecedentes</td></tr>
<tr><td>Células da matriz conta × item</td><td>19 bilhões</td><td>62 milhões não nulas (0,33%)</td></tr>
</table>
<div class="grid2">
<div class="card" style="--i:0"><h3>Censo, não amostra</h3><p class="label">Todas as AIHs normais do Nordeste no período entram. A esparsidade (8 itens por conta) é o que torna a busca tratável.</p></div>
<div class="card" style="--i:1"><h3>Amostras só onde o algoritmo é caro</h3><p class="label">FP-Growth: 300 mil contas · avaliação: 100 mil · anomalias: 60 mil · bootstrap: 10 × 1 milhão. Semente fixa 42.</p></div>
</div>
""", "", "Ω é o conjunto das partes do vocabulário de itens. Enumerar tudo é impossível; a propriedade Apriori e a esparsidade permitem podar quase todo o espaço.")

# 6 -------------------------------------------------------------------- mineração
S("mineracao", """
<p class="eyebrow">2 · Processo de mineração (KDD)</p>
<h2>Do arquivo bruto às transações, em cinco etapas</h2>
<div class="grid5">
<div class="card" style="--i:0"><p class="step">1</p><h3>Seleção</h3><p class="small">Download por FTP de 216 pares RD/SP e da SIGTAP; 3 processos em paralelo, retomável.</p></div>
<div class="card" style="--i:1"><p class="step">2</p><h3>Limpeza</h3><p class="small">DBC → DBF com leitor vetorizado (memmap); só AIHs normais; deduplicação; atos sem AIH descartados.</p></div>
<div class="card" style="--i:2"><p class="step">3</p><h3>Transformação</h3><p class="small">Agregação por (AIH, item); itens em ≥ 30 AIHs; tipos compactos; matriz esparsa X e C = XᵀX.</p></div>
<div class="card" style="--i:3"><p class="step">4</p><h3>Mineração</h3><p class="small">Regras, embedding, redução de dimensionalidade, clusterização e anomalias.</p></div>
<div class="card" style="--i:4"><p class="step">5</p><h3>Avaliação</h3><p class="small">Métricas, baselines, comparação com a SIGTAP; alerta, lacunas e contas atípicas.</p></div>
</div>
<p class="note">Pipeline completo a partir dos Parquet: <b>12,6 minutos</b>, pico de <b>3,1 GB de RAM</b>, numa máquina de 7 GB.</p>
""", "", "Cada conta vira uma cesta de compras: os itens são os códigos SIGTAP distintos lançados nela. A conta média tem 8,4 itens.")

# 7 -------------------------------------------------------------------- regras
S("regras", """
<p class="eyebrow">3 · Regras de associação</p>
<h2>702 mil regras sobre o que é faturado junto</h2>
<div class="grid3">
<div class="card" style="--i:0"><p class="num">26 mil</p><p class="label">regras A → C exatas, contadas com XᵀX na base inteira</p></div>
<div class="card" style="--i:1"><p class="num">676 mil</p><p class="label">regras {A, B} → C, FP-Growth em 300 mil contas</p></div>
<div class="card hl" style="--i:2"><p class="num orange">11,5 mil</p><p class="label">apontam uma OPME</p></div>
</div>
<div class="row">
<img class="fig" src="%(apriori)s" alt="Tempo e pico de memória de Apriori padrão, Apriori low_memory e FP-Growth com 10, 25 e 50 mil contas" style="width:1100px; height:381px">
<div class="col grow">
<p class="note">Os três algoritmos acham os mesmos itemsets. O Apriori padrão usou 750 MB com 10 mil contas e estourou 1,5 GB com 25 mil.</p>
<p class="note">Filtros: confiança ≥ 0,3 e lift ≥ 1,5. Métricas: suporte, confiança, lift, leverage, convicção, Zhang, Jaccard, certeza, Kulczynski.</p>
</div>
</div>
""", "", "Lift é a métrica-chave: hemograma tem confiança alta com tudo, mas lift perto de 1; a OPME específica tem lift de centenas.")

# 8 -------------------------------------------------------------------- alerta
S("alerta", """
<p class="eyebrow">3 · O alerta</p>
<h2>O item esquecido aparece no top-5 em 48% das contas</h2>
<div class="quote"><p class="quote-text">“Em 89% das contas com operação cesariana o mercado também fatura anestesia obstétrica. Verifique se foi realizado.”</p></div>
<table class="tbl">
<tr><th style="width:40%">Modelo</th><th>HitRate@5 geral</th><th>HitRate@5 OPME</th><th>MRR geral</th></tr>
<tr><td>Regras (1 e 2 antecedentes)</td><td>0,478</td><td>0,526</td><td>0,389</td></tr>
<tr><td>Co-ocorrência com 1 item</td><td>0,444</td><td>0,532</td><td>0,363</td></tr>
<tr><td>Popularidade (baseline)</td><td>0,298</td><td>0,000</td><td>0,233</td></tr>
</table>
<p class="note">Avaliação leave-one-out: esconder um item em 100 mil contas de jul–dez/2025 (nunca vistas) e ver se o modelo o recupera. Nenhuma sugestão incompatível com a SIGTAP.</p>
""", "", "A popularidade nunca acerta OPME porque nenhuma OPME está entre os itens mais frequentes. Em Sergipe sozinho o acerto era 69%; com 1.706 hospitais a prática varia mais.")

# 9 -------------------------------------------------------------------- embedding
S("embedding", """
<p class="eyebrow">4 · Embedding</p>
<h2>Itens como palavras, contas como frases</h2>
<div class="grid5">
<div class="card navy" style="--i:0"><p class="step">1</p><h3>Incidência</h3><p class="small">X: 7,4 mi contas × 2.572 itens, binária e esparsa</p></div>
<div class="card navy" style="--i:1"><p class="step">2</p><h3>Co-ocorrência</h3><p class="small">C = XᵀX, somada em blocos de contas; diagonal zerada</p></div>
<div class="card navy" style="--i:2"><p class="step">3</p><h3>PPMI</h3><p class="small">log do observado sobre o esperado; negativos viram 0</p></div>
<div class="card navy" style="--i:3"><p class="step">4</p><h3>SVD truncado</h3><p class="small">Z = U<sub>d</sub>Σ<sub>d</sub>, com d = 32: melhor aproximação de posto 32</p></div>
<div class="card navy" style="--i:4"><p class="step">5</p><h3>Normalização</h3><p class="small">vetores unitários: semelhança = cosseno</p></div>
</div>
<div class="grow"></div>
<p class="lead">PMI(i, j) = log [ P(i, j) / P(i)·P(j) ]: mede se dois itens aparecem juntos mais do que o acaso prevê. É o logaritmo do lift.</p>
<p class="note">Equivale ao word2vec: o skip-gram fatora implicitamente a matriz PMI (Levy e Goldberg, 2014). Aqui a fatoração é explícita, determinística e leva menos de 1 segundo.</p>
""", "dark", "Hipótese distribucional: conhece-se um item pela companhia que ele mantém. Uma conta é representada pela média dos vetores dos seus itens, usada na detecção de anomalias.")

# 10 ------------------------------------------------------------------- dimensões
S("dimensoes", """
<p class="eyebrow">4 · Escolha das dimensões</p>
<h2>32 dimensões bastam, e os vizinhos fazem sentido clínico</h2>
<div class="row">
<img class="fig" src="%(emb)s" alt="Variância explicada, vizinhos associados e vizinhos no mesmo subgrupo SIGTAP para 8, 16, 32, 64 e 128 dimensões" style="width:760px; height:497px">
<div class="col grow">
<div class="card" style="--i:0"><h3>Placa com parafuso deslizante</h3><p class="label">→ cirurgia de fratura transtrocanteriana (0,995)<br>→ haste femoral curta (0,986)</p></div>
<div class="card" style="--i:1"><h3>Operação cesariana</h3><p class="label">→ anestesia obstétrica (0,999)<br>→ diária de acompanhante de gestante (0,999)</p></div>
<p class="note">Com d = 32, 67% dos 10 vizinhos têm associação real (PPMI &gt; 0); com 128, 73%. O ganho depois do cotovelo é pequeno.</p>
</div>
</div>
""", "", "Sem informação clínica nenhuma, o embedding reconstrói os pacotes de cuidado. Os vizinhos cruzam grupos SIGTAP: cirurgia, OPME, exame e diária.")

# 11 ------------------------------------------------------------------- redução
S("reducao", """
<p class="eyebrow">5 · Redução de dimensionalidade</p>
<h2>A estrutura existe, mas é não linear</h2>
<div class="grid4">
<div class="card" style="--i:0"><p class="num">52</p><p class="label">componentes do PCA para 50% da variância</p></div>
<div class="card" style="--i:1"><p class="num orange">0,838</p><p class="label">trustworthiness do PCA em 2D</p></div>
<div class="card" style="--i:2"><p class="num">0,995</p><p class="label">trustworthiness do t-SNE</p></div>
<div class="card" style="--i:3"><p class="num">0,991</p><p class="label">trustworthiness do UMAP</p></div>
</div>
<img class="fig" src="%(proj)s" alt="O mesmo embedding projetado em 2D por PCA, t-SNE e UMAP, com as OPME em laranja" style="width:1664px; height:330px">
""", "", "Alta dimensão intrínseca: dezenas de especialidades quase independentes. Clusterizamos no espaço de 32 dimensões; o 2D serve só para ver. Trustworthiness penaliza vizinhanças falsas criadas pela projeção.")

# 12 ------------------------------------------------------------------- clusters
S("clusters", """
<p class="eyebrow">6 · Clusterização dos itens</p>
<h2>Seis algoritmos, um mesmo espaço</h2>
<table class="tbl">
<tr><th style="width:26%">Algoritmo</th><th style="width:10%">Clusters</th><th style="width:9%">% ruído</th><th style="width:10%">Silhueta</th><th style="width:11%">NMI SIGTAP</th><th>Leitura</th></tr>
<tr><td>K-Means</td><td>35</td><td>0</td><td>0,459</td><td>0,519</td><td>escolhido; ARI bootstrap 0,65</td></tr>
<tr><td>Hierárquico (Ward)</td><td>35</td><td>0</td><td>0,381</td><td>0,521</td><td>average: cofenética 0,80</td></tr>
<tr><td>GMM</td><td>75</td><td>0</td><td>0,285</td><td>0,520</td><td>BIC escolhe 75; fragmenta</td></tr>
<tr><td>DBSCAN</td><td>2</td><td>1</td><td>0,187</td><td>0,026</td><td>falha: densidades diferentes</td></tr>
<tr><td>HDBSCAN</td><td>43</td><td>44</td><td>0,620</td><td>0,675</td><td>nítido, mas 44% de ruído</td></tr>
<tr><td>Louvain (grafo de lift)</td><td>11</td><td>6</td><td>0,196</td><td>0,372</td><td>modularidade 0,39</td></tr>
<tr><td>SIGTAP (referência)</td><td>54</td><td>0</td><td>−0,148</td><td>1,000</td><td>classificação oficial</td></tr>
</table>
<p class="note">Métricas internas: silhueta, Davies–Bouldin, Calinski–Harabasz, inércia, BIC/AIC. Externas: ARI, AMI, NMI, homogeneidade, completude, V-measure. Estabilidade: 10 reamostras bootstrap.</p>
""", "", "k = 35 pela silhueta máxima numa varredura de 5 a 80. O DBSCAN falha porque obstetrícia é densíssima e neurocirurgia é esparsa; o HDBSCAN resolve isso, mas só se compromete com os núcleos.")

# 13 ------------------------------------------------------------------- achado
S("achado", """
<p class="eyebrow">6 · O achado central</p>
<h2>A tabela oficial não descreve o uso real</h2>
<div class="row">
<div class="col" style="width:932px">
<div class="grid2">
<div class="card navy" style="--i:0"><p class="num orange">−0,15</p><p class="label">silhueta da classificação SIGTAP</p></div>
<div class="card navy" style="--i:1"><p class="num">0,46</p><p class="label">silhueta do K-Means (k = 35)</p></div>
</div>
<p class="lead">66% dos clusters misturam grupos SIGTAP: cirurgia + OPME + exame + diária.</p>
<ul class="list">
<li>Joelho: prótese, componentes, cimento</li>
<li>Fêmur: cirurgia, haste, placa, radiografia</li>
<li>AVC: angiografia, microcateter, microguia</li>
</ul>
</div>
<img class="fig" src="%(mapa)s" alt="Mapa UMAP dos itens colorido pelos 35 clusters do K-Means, com as OPME destacadas" style="width:700px; height:527px">
</div>
""", "dark", "A tabela classifica o que o item é; os clusters mostram com o que ele é usado. É essa estrutura que o alerta precisa.")

# 14 ------------------------------------------------------------------- hospitais
S("hospitais", """
<p class="eyebrow">7 · Hospitais e lacunas</p>
<h2>Cada hospital é comparado com seus pares</h2>
<div class="row">
<img class="fig" src="%(hosp)s" alt="Hospitais nos dois primeiros componentes principais, com três clusters" style="width:600px; height:467px">
<div class="col grow">
<div class="grid3">
<div class="card" style="--i:0"><p class="num">634</p><p class="label">clínico geral</p></div>
<div class="card" style="--i:1"><p class="num">286</p><p class="label">cirúrgico</p></div>
<div class="card" style="--i:2"><p class="num">479</p><p class="label">materno-infantil</p></div>
</div>
<p class="note">Perfil = proporção das AIHs por subgrupo; transformação de Hellinger; PCA com 11 componentes (90%); K-Means k = 3, silhueta 0,46.</p>
<div class="card hl" style="--i:3"><h3>24.319 alertas em 1.357 hospitais</h3><p class="label">693 de OPME. Alerta quando a taxa do hospital fica 30 pontos abaixo dos pares e z ≤ −3. Potencial bruto: R$ 105 milhões, um teto, não uma estimativa.</p></div>
</div>
</div>
""", "", "Comparar uma maternidade com a média geral é injusto. A referência exclui o próprio hospital (leave-hospital-out).")

# 15 ------------------------------------------------------------------- anomalias
S("anomalias", """
<p class="eyebrow">8 · Contas atípicas</p>
<h2>Cada detector enxerga um tipo de erro</h2>
<div class="row">
<div class="col" style="width:760px">
<table class="tbl">
<tr><th style="width:36%">Anomalia injetada</th><th>Melhor detector</th><th style="width:20%">ROC-AUC</th></tr>
<tr><td>Conta incompleta</td><td>Isolation Forest + embedding</td><td>0,90</td></tr>
<tr><td>Itens estranhos</td><td>LOF + embedding</td><td>0,76</td></tr>
<tr><td>Valor inflado</td><td>Isolation Forest + coerência</td><td>0,75</td></tr>
</table>
<p class="note">Avaliação por injeção sintética: 2,5% de cada tipo em 60 mil contas do teste, com rótulo conhecido. IF e LOF concordam pouco (Spearman 0,2–0,3): o ideal é um comitê.</p>
</div>
<img class="fig" src="%(anom)s" alt="ROC-AUC de Isolation Forest e LOF com três conjuntos de variáveis" style="width:872px; height:510px">
</div>
""", "", "Variáveis de coerência: PMI médio da conta, itens esperados ausentes, valor relativo à mediana do mesmo procedimento.")

# 16 ------------------------------------------------------------------- desafios
S("desafios", """
<p class="eyebrow">9 · Desafios</p>
<h2>7,4 milhões de contas numa máquina de 7 GB</h2>
<div class="grid3">
<div class="card" style="--i:0"><h3>Apriori estourou a RAM</h3><p class="label">Comparação em subprocesso vigiado; FP-Growth e low_memory</p></div>
<div class="card" style="--i:1"><h3>XᵀX não cabia</h3><p class="label">Soma em blocos de 2 milhões de lançamentos</p></div>
<div class="card" style="--i:2"><h3>Contagem duplicada</h3><p class="label">Corte na fronteira entre contas; validado contra o exato (diferença 0)</p></div>
<div class="card" style="--i:3"><h3>27 GB de DBF</h3><p class="label">Leitor memmap, um arquivo por vez; disco liberado para caber</p></div>
<div class="card" style="--i:4"><h3>Hospitais heterogêneos</h3><p class="label">Acerto caiu de 69% (SE) para 48%; comparação com pares</p></div>
<div class="card" style="--i:5"><h3>Alertas genéricos</h3><p class="label">Hemograma no topo; lift mínimo 3 prioriza o específico</p></div>
</div>
""", "", "Boa parte do trabalho foi engenharia: tipos compactos (int32, int16, float32), leitura por row groups e amostras só onde o algoritmo é caro.")

# 17 ------------------------------------------------------------------- limitações
S("limitacoes", """
<p class="eyebrow">10 · Limitações e uso ético</p>
<h2>O alerta pede conferência, nunca inclusão</h2>
<ul class="list">
<li>Associação não é necessidade clínica: só o prontuário confirma o que foi feito.</li>
<li>O mercado também erra; o filtro SIGTAP reduz, mas não elimina, esse risco.</li>
<li>Só SUS e só internação: sem saúde suplementar nem ambulatório (SIA).</li>
<li>Regras de 2 antecedentes vêm de uma amostra de 300 mil contas.</li>
<li>A avaliação simula esquecimentos; o efeito real exige auditoria de prontuários.</li>
<li>Os 3 perfis de hospital são grosseiros; regras por perfil são o próximo passo.</li>
</ul>
""", "", "Insistir que a ferramenta serve para recuperar receita legítima e evitar glosa.")

# 18 ------------------------------------------------------------------- conclusões
S("conclusoes", """
<p class="eyebrow">Conclusões</p>
<h2>Os dados revelam os pacotes de cuidado</h2>
<div class="grid2">
<div class="card navy" style="--i:0"><h3>Regras</h3><p class="label">Alertas explicáveis que recuperam o item esquecido em 48% das contas (53% para OPME), contra 30% do baseline.</p></div>
<div class="card navy" style="--i:1"><h3>Embedding</h3><p class="label">PPMI + SVD, a versão explícita do word2vec, aprende os pacotes em 32 dimensões.</p></div>
<div class="card navy" style="--i:2"><h3>Redução</h3><p class="label">Alta dimensão intrínseca e estrutura não linear: t-SNE e UMAP preservam 99% das vizinhanças.</p></div>
<div class="card navy" style="--i:3"><h3>Clusters</h3><p class="label">35 grupos estáveis que misturam procedimento, OPME, exame e diária; a SIGTAP tem silhueta negativa.</p></div>
</div>
<p class="note">Próximos passos: regras por perfil de hospital, dados ambulatoriais (SIA) e validação com auditores em prontuários reais.</p>
""", "dark", "Fechar com a ideia central: a tabela classifica o que o item é; os dados mostram com o que ele é usado.")

ORDER = ["cover", "problema", "pergunta", "dataset", "espaco", "mineracao", "regras", "alerta", "embedding",
         "dimensoes", "reducao", "clusters", "achado", "hospitais", "anomalias", "desafios", "limitacoes",
         "conclusoes"]
assert set(ORDER) == set(slides)

index = {
    "v": 5,
    "createdOnFiles": {"v": 1, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
    "lists": "css",
    "format": {"v": 1, "shared": ["project/deck.css"]},
    "title": "Co-faturamento SIGTAP e OPME no SUS",
    "cover": "cover",
    "order": ORDER,
    "sections": {
        "s1": {"description": "O problema do faturista e a pergunta de pesquisa", "start": "cover"},
        "s2": {"description": "O dataset, o espaço amostral e o processo de mineração", "start": "dataset"},
        "s3": {"description": "Regras de associação e o alerta", "start": "regras"},
        "s4": {"description": "Embedding, redução de dimensionalidade e clusterização", "start": "embedding"},
        "s5": {"description": "Hospitais, lacunas e anomalias", "start": "hospitais"},
        "s6": {"description": "Desafios, limitações e conclusões", "start": "desafios"},
    },
    "faces": {
        "space-grotesk": {"family": "Space Grotesk",
                          "href": "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap"},
        "inter": {"family": "Inter", "href": "https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap"},
    },
    "designSystems": [],
}
(ROOT / "project/deck.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
(ROOT / "project/deck.css").write_text(CSS.strip() + "\n")
for k, v in slides.items():
    (ROOT / f"project/slides/{k}.html").write_text(v)
print(ROOT)
