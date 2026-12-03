"""Redução de dimensionalidade e clusterização dos itens (procedimentos + OPME).

Representação: cada item é descrito por com quem ele aparece nas AIHs.
  1. Co-ocorrência item x item (C = Xᵀ X)
  2. PPMI (Positive Pointwise Mutual Information): remove o viés dos itens muito frequentes
  3. Redução: PCA (análise de variância explicada) e SVD truncado (embedding usado nos clusters)
  4. Visualização 2D: PCA vs t-SNE vs UMAP, comparados por trustworthiness

Algoritmos: K-Means, Hierárquico (Ward/average/complete/single), GMM, DBSCAN, HDBSCAN, Louvain.
Métricas internas : Inércia, Silhueta, Davies-Bouldin, Calinski-Harabasz, BIC/AIC (GMM),
                    correlação cofenética (hierárquico), Modularidade (Louvain).
Métricas externas : ARI, AMI, NMI, Homogeneidade, Completude, V-measure vs hierarquia SIGTAP.
Estabilidade      : ARI entre soluções com reamostragem bootstrap das AIHs.
"""
import time

import networkx as nx
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.cluster.hierarchy import cophenet, fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.cluster import DBSCAN, HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import (adjusted_mutual_info_score, adjusted_rand_score,
                             calinski_harabasz_score, davies_bouldin_score,
                             homogeneity_completeness_v_measure,
                             normalized_mutual_info_score, silhouette_score)
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize

from . import config as C


# ================================================================ representação
def coocorrencia(X):
    return sem_diagonal(X.T @ X)


def sem_diagonal(Co):
    Co = Co.tocsr().astype(np.float64, copy=True)
    Co.setdiag(0)
    Co.eliminate_zeros()
    return Co


def ppmi(Co):
    total = Co.sum()
    linhas = np.asarray(Co.sum(1)).ravel()
    colunas = np.asarray(Co.sum(0)).ravel()
    Co = Co.tocoo()
    pmi = np.log((Co.data * total) / (linhas[Co.row] * colunas[Co.col]))
    pmi[pmi < 0] = 0
    M = sparse.csr_matrix((pmi, (Co.row, Co.col)), shape=Co.shape)
    M.eliminate_zeros()
    return M


def embedding(X, dim=32, seed=C.SEED, M=None):
    if M is None:
        M = ppmi(coocorrencia(X))
    svd = TruncatedSVD(n_components=dim, random_state=seed)
    Z = svd.fit_transform(M)
    return normalize(Z), svd.explained_variance_ratio_.sum()


# ================================================================ redução de dimensionalidade
def analise_pca(M, n_max=150, seed=C.SEED):
    """PCA na matriz PPMI densa: variância explicada por componente e acumulada."""
    D = M.toarray()
    pca = PCA(n_components=min(n_max, min(D.shape) - 1), random_state=seed).fit(D)
    ev = pca.explained_variance_ratio_
    tab = pd.DataFrame({"componente": np.arange(1, len(ev) + 1), "variancia": ev,
                        "acumulada": np.cumsum(ev)})
    resumo = {f"componentes_p/_{int(p*100)}%": int(np.searchsorted(tab.acumulada, p) + 1)
              if tab.acumulada.iloc[-1] >= p else f">{n_max}" for p in (0.5, 0.7, 0.8, 0.9)}
    return tab, resumo


def projecoes_2d(Z, seed=C.SEED, k_vizinhos=10):
    """PCA vs t-SNE vs UMAP em 2D, com trustworthiness (preservação de vizinhança, 0–1)."""
    out, tabela = {}, []
    metodos = {"PCA": lambda: PCA(2, random_state=seed).fit_transform(Z),
               "t-SNE": lambda: TSNE(2, random_state=seed, metric="cosine",
                                     init="pca", perplexity=30).fit_transform(Z)}
    try:
        import umap
        metodos["UMAP"] = lambda: umap.UMAP(n_neighbors=15, min_dist=0.1, metric="cosine",
                                            random_state=seed).fit_transform(Z)
    except ImportError:
        pass
    for nome, fn in metodos.items():
        t = time.perf_counter()
        Y = fn()
        seg = time.perf_counter() - t
        out[nome] = Y
        tabela.append({"metodo": nome, "trustworthiness": trustworthiness(Z, Y, n_neighbors=k_vizinhos),
                       "segundos": seg})
    return out, pd.DataFrame(tabela)


# ================================================================ métricas
def metricas_internas(Z, rotulos):
    mask = rotulos >= 0  # ruído (-1) fora
    z, r = Z[mask], rotulos[mask]
    if len(set(r)) < 2:
        return {"silhueta": np.nan, "davies_bouldin": np.nan, "calinski_harabasz": np.nan}
    return {"silhueta": silhouette_score(z, r, metric="cosine"),
            "davies_bouldin": davies_bouldin_score(z, r),
            "calinski_harabasz": calinski_harabasz_score(z, r)}


def metricas_externas(rotulos, referencia, prefixo):
    mask = rotulos >= 0
    r, ref = rotulos[mask], referencia[mask]
    h, c, v = homogeneity_completeness_v_measure(ref, r)
    return {f"{prefixo}_ARI": adjusted_rand_score(ref, r),
            f"{prefixo}_AMI": adjusted_mutual_info_score(ref, r),
            f"{prefixo}_NMI": normalized_mutual_info_score(ref, r),
            f"{prefixo}_homogeneidade": h,
            f"{prefixo}_completude": c,
            f"{prefixo}_v_measure": v}


def avaliar(Z, rotulos, ref_grupo, ref_sub, nome, extra=None):
    d = {"algoritmo": nome,
         "n_clusters": len(set(rotulos) - {-1}),
         "pct_ruido": float(np.mean(rotulos < 0))}
    d.update(metricas_internas(Z, rotulos))
    d.update(metricas_externas(rotulos, ref_grupo, "grupo"))
    d.update(metricas_externas(rotulos, ref_sub, "subgrupo"))
    if extra:
        d.update(extra)
    return d


# ================================================================ algoritmos
def varredura_k(Z, ks=range(5, 81, 5), seed=C.SEED):
    """K-Means: curva do cotovelo + silhueta/DB/CH por k."""
    linhas = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(Z)
        d = {"k": k, "inercia": km.inertia_}
        d.update(metricas_internas(Z, km.labels_))
        linhas.append(d)
    return pd.DataFrame(linhas)


def kmeans(Z, k, seed=C.SEED):
    return KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(Z)


def aglomerativo(Z, k, linkage_="ward"):
    return AgglomerativeClustering(n_clusters=k, linkage=linkage_).fit_predict(Z)


def comparar_linkages(Z, k):
    """Correlação cofenética (fidelidade do dendrograma às distâncias) + silhueta no corte k."""
    dist = pdist(Z, metric="euclidean")
    linhas, ligacoes = [], {}
    for metodo in ("ward", "average", "complete", "single"):
        L = linkage(Z, method=metodo)
        ligacoes[metodo] = L
        r = fcluster(L, k, criterion="maxclust") - 1
        tam = np.bincount(r)
        d = {"linkage": metodo, "correlacao_cofenetica": cophenet(L, dist)[0],
             "maior_cluster_pct": tam.max() / len(r)}
        d.update(metricas_internas(Z, r))
        linhas.append(d)
    return pd.DataFrame(linhas), ligacoes


def varredura_gmm(Z, ks=range(5, 81, 5), seed=C.SEED):
    """GMM (covariância diagonal): BIC e AIC por nº de componentes (menor = melhor)."""
    linhas = []
    for k in ks:
        g = GaussianMixture(k, covariance_type="diag", random_state=seed, n_init=2).fit(Z)
        linhas.append({"k": k, "BIC": g.bic(Z), "AIC": g.aic(Z)})
    return pd.DataFrame(linhas)


def gmm(Z, k, seed=C.SEED):
    g = GaussianMixture(k, covariance_type="diag", random_state=seed, n_init=2).fit(Z)
    return g.predict(Z), g.predict_proba(Z).max(1)


def k_distancias(Z, k=5):
    """Curva de k-distâncias ordenada (escolha do eps do DBSCAN pelo 'joelho')."""
    d, _ = NearestNeighbors(n_neighbors=k + 1).fit(Z).kneighbors(Z)
    kd = np.sort(d[:, -1])
    # joelho: ponto mais distante da reta que liga o primeiro ao último ponto
    x = np.linspace(0, 1, len(kd))
    y = (kd - kd[0]) / (kd[-1] - kd[0] + 1e-12)
    joelho = int(np.argmax(np.abs(y - x)))
    return kd, float(kd[joelho])


def dbscan(Z, eps, min_samples=5):
    return DBSCAN(eps=eps, min_samples=min_samples).fit_predict(Z)


def hdbscan(Z, min_cluster_size=5):
    return HDBSCAN(min_cluster_size=min_cluster_size).fit_predict(Z)


def grafo_lift(Co, n, vocab, lift_min=2.0, cooc_min=30):
    """Grafo: arestas entre itens que co-ocorrem com lift >= lift_min (peso = log lift).
    Co = XᵀX com a frequência na diagonal; n = nº de AIHs."""
    freq = Co.diagonal().astype(np.float64)
    Co = Co.tocoo()
    lift = Co.data * n / (freq[Co.row] * freq[Co.col])
    G = nx.Graph()
    G.add_nodes_from(range(len(vocab)))
    m = (Co.data >= cooc_min) & (lift >= lift_min) & (Co.row < Co.col)
    G.add_weighted_edges_from(zip(Co.row[m].tolist(), Co.col[m].tolist(), np.log(lift[m]).tolist()))
    return G


def louvain(G, seed=C.SEED, resolucao=1.0):
    comunidades = nx.community.louvain_communities(G, weight="weight", seed=seed,
                                                   resolution=resolucao)
    rot = np.full(G.number_of_nodes(), -1)
    for c, nos in enumerate(sorted(comunidades, key=len, reverse=True)):
        if len(nos) > 1:  # nós isolados = ruído
            rot[list(nos)] = c
    mod = nx.community.modularity(G, comunidades, weight="weight")
    return rot, mod


def estabilidade(X, k, n_boot=10, dim=32, seed=C.SEED):
    """ARI médio entre a solução de referência e soluções com AIHs reamostradas."""
    rng = np.random.default_rng(seed)
    Z0, _ = embedding(X, dim)
    ref_km, ref_ag = kmeans(Z0, k), aglomerativo(Z0, k)
    ari_km, ari_ag = [], []
    for b in range(n_boot):
        idx = rng.integers(0, X.shape[0], X.shape[0])
        Zb, _ = embedding(X[idx], dim, seed=seed + b + 1)
        ari_km.append(adjusted_rand_score(ref_km, kmeans(Zb, k, seed=seed + b + 1)))
        ari_ag.append(adjusted_rand_score(ref_ag, aglomerativo(Zb, k)))
    return pd.DataFrame({"algoritmo": ["K-Means", "Aglomerativo (Ward)"],
                         "ARI_bootstrap_medio": [np.mean(ari_km), np.mean(ari_ag)],
                         "ARI_bootstrap_dp": [np.std(ari_km), np.std(ari_ag)],
                         "n_bootstrap": n_boot, "aihs_por_reamostra": X.shape[0]})


def descrever(rotulos, vocab, proc, freq, top=8):
    """Tabela interpretável: itens mais frequentes de cada cluster."""
    df = pd.DataFrame({"item": vocab, "cluster": rotulos, "freq": freq})
    df["nome"] = df.item.map(proc.NO_PROCEDIMENTO)
    grupos = proc.drop_duplicates("CO_GRUPO").set_index("CO_GRUPO").NO_GRUPO
    df["grupo"] = df.item.str[:2].map(grupos)
    df["opme"] = df.item.str[:2].eq("07")
    linhas = []
    for c, g in df[df.cluster >= 0].groupby("cluster"):
        g = g.sort_values("freq", ascending=False)
        linhas.append({"cluster": c, "n_itens": len(g), "pct_opme": g.opme.mean(),
                       "grupo_dominante": g.grupo.mode().iat[0] if g.grupo.notna().any() else "?",
                       "pureza_grupo": g.grupo.value_counts(normalize=True).iat[0]
                       if g.grupo.notna().any() else np.nan,
                       "principais_itens": " | ".join(
                           f"{i} {str(n)[:45]}" for i, n in zip(g.item[:top], g.nome[:top]))})
    return df, pd.DataFrame(linhas).sort_values("n_itens", ascending=False)


# ================================================================ qualidade do embedding
def avaliar_embedding(M, vocab, dims=(8, 16, 32, 64, 128), k=10, seed=C.SEED):
    """Compara dimensões do embedding PPMI+SVD.

    * variancia_explicada      : fração da variância da PPMI retida pelo SVD
    * vizinhos_mesmo_subgrupo  : % dos k vizinhos mais próximos (cosseno) no mesmo subgrupo SIGTAP
    * vizinhos_associados      : % dos k vizinhos com associação positiva real (PPMI > 0) com o item
                                 -> fidelidade do embedding aos dados de co-faturamento
    """
    sub = np.array([str(v)[:4] for v in vocab])
    Mb = (M > 0).tocsr()
    linhas = []
    for d in dims:
        t = time.perf_counter()
        Z, ev = embedding(None, dim=d, seed=seed, M=M)
        _, viz = NearestNeighbors(n_neighbors=k + 1, metric="cosine").fit(Z).kneighbors(Z)
        viz = viz[:, 1:]
        mesmo_sub = (sub[viz] == sub[:, None]).mean()
        assoc = np.mean([Mb[i, viz[i]].toarray().ravel().mean() for i in range(len(vocab))])
        linhas.append({"dim": d, "variancia_explicada": ev, "vizinhos_mesmo_subgrupo": mesmo_sub,
                       "vizinhos_associados": assoc, "segundos": time.perf_counter() - t})
    return pd.DataFrame(linhas)


def vizinhos_exemplo(Z, vocab, proc, itens, k=6):
    """Itens mais próximos (cosseno) de alguns itens de exemplo."""
    nn = NearestNeighbors(n_neighbors=k + 1, metric="cosine").fit(Z)
    pos = pd.Index(vocab)
    linhas = []
    for it in itens:
        i = pos.get_loc(it)
        dist, viz = nn.kneighbors(Z[i:i + 1])
        for d, j in zip(dist[0][1:], viz[0][1:]):
            linhas.append({"item": it, "item_nome": proc.NO_PROCEDIMENTO.get(it, "?"),
                           "vizinho": vocab[j], "vizinho_nome": proc.NO_PROCEDIMENTO.get(vocab[j], "?"),
                           "similaridade_cosseno": 1 - d})
    return pd.DataFrame(linhas)
