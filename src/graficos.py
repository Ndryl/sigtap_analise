"""Figuras do trabalho (matplotlib, PNG). Paleta: referência validada da skill dataviz."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AZUL, LARANJA, AQUA = "#257de0", "#f47230", "#00b894"
CINZA, TEXTO, TEXTO2 = "#bdbdbd", "#191919", "#666666"
SERIES = [AZUL, LARANJA, AQUA]

plt.rcParams.update({
    "figure.dpi": 130, "savefig.dpi": 160, "savefig.bbox": "tight",
    "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.edgecolor": CINZA, "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2,
    "ytick.color": TEXTO2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False,
})


def _salvar(fig, caminho):
    fig.savefig(caminho)
    plt.close(fig)


def cotovelo(varr, k_escolhido, caminho):
    """Dois painéis (sem eixo duplo): inércia e silhueta por k."""
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    for a, col, tit, melhor in [(ax[0], "inercia", "Inércia (cotovelo)", None),
                                (ax[1], "silhueta", "Silhueta (maior = melhor)", "max"),
                                (ax[2], "davies_bouldin", "Davies-Bouldin (menor = melhor)", "min")]:
        a.plot(varr.k, varr[col], color=AZUL, lw=2, marker="o", ms=5)
        a.axvline(k_escolhido, color=LARANJA, lw=1.5, ls="--")
        a.set_title(tit, loc="left")
        a.set_xlabel("k (nº de clusters)")
    ax[0].annotate(f"k escolhido = {k_escolhido}", (k_escolhido, varr.inercia.max()),
                   xytext=(6, 0), textcoords="offset points", color=TEXTO, fontsize=9)
    fig.suptitle("K-Means: escolha do número de clusters", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _salvar(fig, caminho)


def sensibilidade_suporte(df, caminho):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for col, cor, nome in [("HitRate@5_geral", AZUL, "Todos os itens"),
                           ("HitRate@5_opme", LARANJA, "Só OPME")]:
        ax.plot(df.suporte, df[col], color=cor, lw=2, marker="o", ms=6, label=nome)
        ax.annotate(nome, (df.suporte.iloc[-1], df[col].iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=TEXTO, fontsize=9)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Suporte mínimo do FP-Growth (escala log, menor →)")
    ax.set_ylabel("HitRate@5 (teste)")
    ax.set_ylim(0, 1)
    ax.set_title("Sensibilidade ao suporte mínimo", loc="left")
    ax.legend(loc="lower left")
    _salvar(fig, caminho)


def comparacao_modelos(df, caminho, titulo):
    """Barras agrupadas: HitRate@k por modelo (3 modelos = 3 slots)."""
    ks = [c for c in df.columns if c.startswith("HitRate@")]
    x = np.arange(len(ks))
    w = 0.26
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for i, (_, r) in enumerate(df.iterrows()):
        b = ax.bar(x + (i - 1) * w, r[ks].astype(float), w - 0.02, color=SERIES[i],
                   label=r.modelo, edgecolor="white", linewidth=1)
        ax.bar_label(b, fmt="%.2f", fontsize=7.5, color=TEXTO2, padding=2)
    ax.set_xticks(x, ks)
    ax.set_ylim(0, 1)
    ax.set_ylabel("HitRate")
    ax.set_title(titulo, loc="left")
    ax.legend(ncol=3, loc="upper left", fontsize=8.5)
    _salvar(fig, caminho)


def dispersao_regras(regras, caminho, n=20000, seed=42):
    r = regras.sample(min(n, len(regras)), random_state=seed)
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    sc = ax.scatter(r.support, r.confidence, c=np.log10(r.lift), cmap="Blues",
                    s=6, alpha=0.7, linewidths=0, vmin=0)
    ax.set_xscale("log")
    ax.set_xlabel("Suporte (log)")
    ax.set_ylabel("Confiança")
    cb = fig.colorbar(sc, ax=ax)
    cb.set_label("log10(lift)")
    cb.outline.set_visible(False)
    ax.set_title(f"Regras de associação (amostra de {len(r):,})".replace(",", "."), loc="left")
    _salvar(fig, caminho)


def mapa_itens(xy, opme, rotulos, caminho, titulo):
    fig, ax = plt.subplots(figsize=(8, 6.4))
    ax.scatter(xy[~opme, 0], xy[~opme, 1], s=12, color=AZUL, alpha=0.75, linewidths=0.4,
               edgecolors="white", label="Procedimento")
    ax.scatter(xy[opme, 0], xy[opme, 1], s=18, color=LARANJA, alpha=0.9, linewidths=0.4,
               edgecolors="white", label="OPME (grupo 07)")
    for c in sorted(set(rotulos) - {-1}):
        m = rotulos == c
        cx, cy = np.median(xy[m, 0]), np.median(xy[m, 1])
        ax.text(cx, cy, str(c), fontsize=7.5, color=TEXTO, ha="center", va="center", clip_on=True,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=CINZA, lw=0.5, alpha=0.85))
    # foca na massa principal; clusters isolados ficam fora da janela e são citados na nota
    lo, hi = np.percentile(xy, 4, axis=0), np.percentile(xy, 96, axis=0)
    pad = (hi - lo) * 0.08
    ax.set_xlim(lo[0] - pad[0], hi[0] + pad[0])
    ax.set_ylim(lo[1] - pad[1], hi[1] + pad[1])
    fora = [c for c in sorted(set(rotulos) - {-1})
            if not (lo[0] - pad[0] <= np.median(xy[rotulos == c, 0]) <= hi[0] + pad[0]
                    and lo[1] - pad[1] <= np.median(xy[rotulos == c, 1]) <= hi[1] + pad[1])]
    if fora:
        ax.text(0.01, 0.01, f"Clusters isolados fora da janela: {', '.join(map(str, fora))}",
                transform=ax.transAxes, fontsize=8, color=TEXTO2)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.set_title(titulo, loc="left")
    ax.legend(loc="upper right")
    _salvar(fig, caminho)


def metricas_externas(df, caminho):
    cols = ["subgrupo_ARI", "subgrupo_NMI", "subgrupo_v_measure"]
    nomes = ["ARI", "NMI", "V-measure"]
    x = np.arange(len(df))
    w = 0.26
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for i, (c, n) in enumerate(zip(cols, nomes)):
        ax.bar(x + (i - 1) * w, df[c].astype(float), w - 0.02, color=SERIES[i], label=n,
               edgecolor="white", linewidth=1)
    ax.set_xticks(x, df.algoritmo, fontsize=8.5)
    ax.set_ylim(0, 1)
    ax.set_title("Concordância dos clusters com o subgrupo SIGTAP", loc="left")
    ax.legend(ncol=3, loc="upper left")
    _salvar(fig, caminho)


def lacunas_hospital(lac, caminho, top=15):
    d = lac[lac.alerta].nlargest(top, "potencial_R$").iloc[::-1]
    rot = [f"{u} · CNES {c} · {str(p)[:50].capitalize()}\n→ {str(i)[:60].capitalize()}"
           for u, c, p, i in zip(d.uf, d.cnes, d.principal_nome, d.item_nome)]
    y = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(11, 0.62 * len(d) + 1.2))
    ax.hlines(y, d.taxa_hospital, d.taxa_referencia, color=CINZA, lw=2)
    ax.scatter(d.taxa_hospital, y, color=LARANJA, s=40, zorder=3, label="Hospital",
               edgecolors="white", linewidths=1)
    ax.scatter(d.taxa_referencia, y, color=AZUL, s=40, zorder=3, label="Referência (hospitais pares)",
               edgecolors="white", linewidths=1)
    ax.set_yticks(y, rot, fontsize=7.5, linespacing=1.15)
    ax.set_xlim(-0.02, 1.05)
    ax.set_xlabel("% das AIHs com o procedimento principal que também faturam o item")
    ax.set_title("Maiores lacunas hospital × mercado (por potencial em R$)", loc="left")
    ax.legend(loc="lower right", fontsize=8.5)
    _salvar(fig, caminho)


# ====================================================================== novos tópicos
def sensibilidade_contagem(df, caminho):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for col, cor, nome in [("HitRate@5_geral", AZUL, "Todos os itens"),
                           ("HitRate@5_opme", LARANJA, "Só OPME")]:
        ax.plot(df.contagem_min, df[col], color=cor, lw=2, marker="o", ms=6, label=nome)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Contagem mínima do par (nº de AIHs, escala log, menor →)")
    ax.set_ylabel("HitRate@5 (teste)")
    ax.set_ylim(0, 1)
    ax.set_title("Sensibilidade à contagem mínima das regras", loc="left")
    ax.legend(loc="lower left")
    _salvar(fig, caminho)


def apriori_vs_fpgrowth(df, caminho):
    """Dois painéis (sem eixo duplo): tempo e pico de memória por nº de transações."""
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, col, tit in ((axs[0], "segundos", "Tempo (s)"),
                         (axs[1], "pico_memoria_MB", "Pico de memória (MB)")):
        for (nome, g), cor in zip(df.groupby("algoritmo", sort=False), SERIES):
            ax.plot(g.n_transacoes, g[col], color=cor, lw=2, marker="o", ms=6, label=nome)
        ax.set_title(tit, loc="left")
        ax.set_xlabel("Nº de transações (AIHs)")
    axs[1].legend(loc="center right", fontsize=8.5)
    est = df[df.observacao.fillna("").str.startswith("estourou")]
    for _, r in est.iterrows():
        axs[1].annotate(f"Apriori padrão: {r.observacao}\ncom {r.n_transacoes:,} AIHs".replace(",", "."),
                        xy=(r.n_transacoes, axs[1].get_ylim()[1] * 0.92), ha="center", fontsize=8,
                        color=TEXTO, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=CINZA))
    fig.suptitle("Apriori × FP-Growth (mesmos itemsets encontrados)", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout()
    _salvar(fig, caminho)


def scree(tab, caminho):
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    ax[0].bar(tab.componente[:40], tab.variancia[:40], color=AZUL, width=0.8)
    ax[0].set_title("Variância explicada por componente (40 primeiras)", loc="left")
    ax[0].set_xlabel("Componente principal")
    ax[1].plot(tab.componente, tab.acumulada, color=AZUL, lw=2)
    for p in (0.5, 0.7, 0.9):
        ax[1].axhline(p, color=CINZA, lw=1, ls="--")
        ax[1].text(tab.componente.iloc[-1], p, f" {p:.0%}", va="center", fontsize=8, color=TEXTO2)
    ax[1].set_ylim(0, 1)
    ax[1].set_title("Variância acumulada", loc="left")
    ax[1].set_xlabel("Nº de componentes")
    fig.suptitle("PCA da matriz PPMI de co-faturamento", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _salvar(fig, caminho)


def projecoes(proj, tabela, opme, caminho):
    fig, axs = plt.subplots(1, len(proj), figsize=(4.6 * len(proj), 4.4))
    tw = tabela.set_index("metodo").trustworthiness
    for ax, (nome, Y) in zip(np.atleast_1d(axs), proj.items()):
        ax.scatter(Y[~opme, 0], Y[~opme, 1], s=6, color=AZUL, alpha=0.6, linewidths=0,
                   label="Procedimento")
        ax.scatter(Y[opme, 0], Y[opme, 1], s=9, color=LARANJA, alpha=0.9, linewidths=0,
                   label="OPME")
        ax.set_title(f"{nome} · trustworthiness {tw[nome]:.3f}", loc="left", fontsize=10.5)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
    np.atleast_1d(axs)[0].legend(loc="lower left", fontsize=8)
    fig.suptitle("Redução para 2D: PCA × t-SNE × UMAP", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _salvar(fig, caminho)


def gmm_bic(df, k_escolhido, caminho):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(df.k, df.BIC, color=AZUL, lw=2, marker="o", ms=5, label="BIC")
    ax.plot(df.k, df.AIC, color=LARANJA, lw=2, marker="o", ms=5, label="AIC")
    ax.axvline(k_escolhido, color=CINZA, lw=1.5, ls="--")
    ax.set_xlabel("Nº de componentes do GMM")
    ax.set_ylabel("Critério (menor = melhor)")
    ax.set_title(f"GMM: BIC/AIC (k escolhido pelo BIC = {k_escolhido})", loc="left")
    ax.legend()
    _salvar(fig, caminho)


def k_dist(kd, eps, caminho, k=5):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(np.arange(len(kd)), kd, color=AZUL, lw=2)
    ax.axhline(eps, color=LARANJA, lw=1.5, ls="--")
    ax.text(len(kd) * 0.02, eps, f" eps = {eps:.3f}", va="bottom", color=TEXTO, fontsize=9)
    ax.set_xlabel("Itens ordenados")
    ax.set_ylabel(f"Distância ao {k}º vizinho")
    ax.set_title("DBSCAN: escolha do eps pelo joelho da curva de k-distâncias", loc="left")
    _salvar(fig, caminho)


def dendrograma(L, k, caminho):
    from scipy.cluster.hierarchy import dendrogram
    fig, ax = plt.subplots(figsize=(11, 4))
    dendrogram(L, truncate_mode="lastp", p=k, ax=ax, color_threshold=0,
               above_threshold_color=AZUL, leaf_font_size=7)
    ax.set_title(f"Dendrograma (Ward), truncado nos {k} últimos agrupamentos", loc="left")
    ax.set_ylabel("Distância de fusão")
    ax.grid(False)
    _salvar(fig, caminho)


def mapa_hospitais(Z2, rotulos, caminho, titulo):
    fig, ax = plt.subplots(figsize=(7.5, 5.6))
    ax.scatter(Z2[:, 0], Z2[:, 1], s=14, color=AZUL, alpha=0.6, linewidths=0.3, edgecolors="white")
    for c in sorted(set(rotulos)):
        m = rotulos == c
        ax.text(np.median(Z2[m, 0]), np.median(Z2[m, 1]), str(c), fontsize=9, color=TEXTO,
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=LARANJA, lw=1))
    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    ax.set_title(titulo, loc="left")
    _salvar(fig, caminho)


def anomalias_auc(df, caminho):
    d = df[df.anomalia != "todas"]
    tipos = list(dict.fromkeys(d.anomalia))
    x = np.arange(len(tipos))
    w = 0.36
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for i, (nome, g) in enumerate(d.groupby("modelo", sort=False)):
        b = ax.bar(x + (i - 0.5) * w, g.set_index("anomalia").ROC_AUC.reindex(tipos), w - 0.03,
                   color=SERIES[i], label=nome, edgecolor="white")
        ax.bar_label(b, fmt="%.2f", fontsize=8, color=TEXTO2, padding=2)
    ax.axhline(0.5, color=CINZA, lw=1, ls="--")
    ax.text(len(tipos) - 0.5, 0.5, "acaso", fontsize=8, color=TEXTO2, va="bottom", ha="right")
    ax.set_xticks(x, tipos)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("ROC-AUC")
    ax.set_title("Detecção de anomalias injetadas", loc="left")
    ax.legend(loc="lower right", fontsize=8.5)
    _salvar(fig, caminho)


def anomalias_variaveis(df, caminho):
    """ROC-AUC (todas as anomalias) por conjunto de variáveis e modelo."""
    d = df[df.anomalia == "todas"]
    conj = list(dict.fromkeys(d.variaveis))
    x = np.arange(len(conj))
    w = 0.36
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for i, (nome, g) in enumerate(d.groupby("modelo", sort=False)):
        b = ax.bar(x + (i - 0.5) * w, g.set_index("variaveis").ROC_AUC.reindex(conj), w - 0.03,
                   color=SERIES[i], label=nome, edgecolor="white")
        ax.bar_label(b, fmt="%.2f", fontsize=8, color=TEXTO2, padding=2)
    ax.axhline(0.5, color=CINZA, lw=1, ls="--")
    ax.set_xticks(x, conj)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("ROC-AUC (todas as anomalias)")
    ax.set_title("Efeito da representação na detecção de anomalias", loc="left")
    ax.legend(loc="lower right", fontsize=8.5)
    _salvar(fig, caminho)


def embedding_dims(df, dim_escolhida, caminho):
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    for col, cor, nome in [("vizinhos_associados", AZUL, "Vizinhos com associação real (PPMI>0)"),
                           ("vizinhos_mesmo_subgrupo", LARANJA, "Vizinhos no mesmo subgrupo SIGTAP"),
                           ("variancia_explicada", AQUA, "Variância explicada (SVD)")]:
        ax.plot(df.dim, df[col], color=cor, lw=2, marker="o", ms=6, label=nome)
    ax.axvline(dim_escolhida, color=CINZA, lw=1.5, ls="--")
    ax.set_xscale("log", base=2)
    ax.set_xticks(df.dim, [str(d) for d in df.dim])
    ax.set_ylim(0, 1)
    ax.set_xlabel("Dimensão do embedding")
    ax.set_title("Qualidade do embedding por dimensão (10 vizinhos)", loc="left")
    ax.legend(loc="lower right", fontsize=8)
    _salvar(fig, caminho)
