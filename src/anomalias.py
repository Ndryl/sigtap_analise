"""Detecção de contas (AIHs) atípicas: Isolation Forest e Local Outlier Factor.

Conjuntos de variáveis comparados:
  * "embedding"        : média dos embeddings (PPMI+SVD) dos itens + log(valor), dias, nº itens, idade
  * "coerência"        : variáveis derivadas do que o próprio trabalho aprendeu
        - PPMI médio entre o procedimento principal e os demais itens da conta
        - fração de itens sem associação positiva (PPMI = 0) com o principal
        - itens esperados ausentes = Σ_c conf(principal -> c) dos itens c que NÃO estão na conta
        - log do valor da conta relativo à mediana do mesmo procedimento principal (no treino)
        - dias de permanência e nº de itens
  * "embedding + coerência"

Avaliação sem rótulos = INJEÇÃO de anomalias sintéticas numa amostra de contas reais do teste:
  (a) conta incompleta : remove todos os itens secundários (fica só o principal), valor reduzido
  (b) itens estranhos  : acrescenta 3 itens sorteados ao acaso do catálogo
  (c) valor inflado    : multiplica o valor total por 5
Métricas: ROC-AUC, Average Precision, Precision@k (k = nº de anomalias injetadas),
          concordância IF x LOF (Spearman e sobreposição do top 1%).
"""
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import spearmanr
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler

from . import config as C


class Contexto:
    """O que foi aprendido no treino e é usado para descrever uma conta."""

    def __init__(self, Zitens, ppmi, pconf, val_med_por_item):
        self.Z = Zitens                       # item x d
        self.ppmi = ppmi.tocsr()              # item x item
        self.pconf = sparse.csr_matrix(pconf)  # conf(i -> j)
        self.val_med = val_med_por_item       # mediana do valor da AIH por principal (vocab)


def _f_embedding(X, base, ctx):
    n_it = np.asarray(X.sum(1)).ravel()
    emb = (X @ ctx.Z) / np.maximum(n_it, 1)[:, None]
    extra = np.column_stack([np.log1p(base.val_tot.clip(lower=0).values),
                             base.dias_perm.fillna(0).values, n_it,
                             base.idade.fillna(base.idade.median()).values])
    return np.hstack([emb, RobustScaler().fit_transform(extra)])


def _f_coerencia(X, base, ctx, pcol):
    n = X.shape[0]
    ok = pcol >= 0
    p = np.where(ok, pcol, 0)
    # itens secundários = cesta sem o principal
    Xsec = X.tolil(copy=True)
    for i in np.where(ok)[0]:
        if p[i] in Xsec.rows[i]:
            j = Xsec.rows[i].index(p[i])
            del Xsec.rows[i][j]
            del Xsec.data[i][j]
    Xsec = Xsec.tocsr()
    n_sec = np.asarray(Xsec.sum(1)).ravel()
    pm = Xsec.multiply(ctx.ppmi[p]).tocsr()
    soma_pmi = np.asarray(pm.sum(1)).ravel()
    n_pos = np.diff(pm.indptr)
    pmi_medio = np.where(n_sec > 0, soma_pmi / np.maximum(n_sec, 1), 0)
    frac_incoerente = np.where(n_sec > 0, 1 - n_pos / np.maximum(n_sec, 1), 0)
    conf_total = np.asarray(ctx.pconf[p].sum(1)).ravel()
    conf_presente = np.asarray(Xsec.multiply(ctx.pconf[p]).sum(1)).ravel()
    esperados_ausentes = conf_total - conf_presente
    vmed = ctx.val_med[p]
    log_val_rel = np.log1p(base.val_tot.clip(lower=0).values) - np.log1p(np.nan_to_num(vmed))
    F = np.column_stack([pmi_medio, frac_incoerente, esperados_ausentes, log_val_rel,
                         base.dias_perm.fillna(0).values, n_sec])
    F[~ok] = 0
    return RobustScaler().fit_transform(F)


def features(X, base, ctx, pcol, conjunto):
    if conjunto == "embedding":
        return _f_embedding(X, base, ctx)
    if conjunto == "coerência":
        return _f_coerencia(X, base, ctx, pcol)
    return np.hstack([_f_embedding(X, base, ctx), _f_coerencia(X, base, ctx, pcol)])


def _injetar(X, base, vocab, pcol, valor_sec, frac=0.025, seed=C.SEED):
    rng = np.random.default_rng(seed)
    n = X.shape[0]
    X = X.tolil(copy=True)
    base = base.copy()
    tipo = np.array(["normal"] * n, dtype=object)
    ordem = rng.permutation(n)
    k = int(n * frac)
    elegiveis = [i for i in ordem if len(X.rows[i]) >= 3 and pcol[i] >= 0][:k]
    jv = base.columns.get_loc("val_tot")
    for i in elegiveis:  # (a) conta incompleta
        X.rows[i], X.data[i] = [int(pcol[i])], [1.0]
        base.iat[i, jv] = max(base.iat[i, jv] - valor_sec[i], 0)
        tipo[i] = "conta incompleta"
    resto = [i for i in ordem if tipo[i] == "normal"]
    for i in resto[:k]:  # (b) itens estranhos
        for c in rng.choice(len(vocab), 3, replace=False):
            X[i, int(c)] = 1.0
        tipo[i] = "itens estranhos"
    for i in resto[k:2 * k]:  # (c) valor inflado
        base.iat[i, jv] *= 5
        tipo[i] = "valor inflado"
    return X.tocsr(), base, tipo


def _scores(F, seed):
    s_if = -IsolationForest(n_estimators=300, random_state=seed, n_jobs=-1).fit(F).score_samples(F)
    s_lof = -LocalOutlierFactor(n_neighbors=35, n_jobs=-1).fit(F).negative_outlier_factor_
    return {"Isolation Forest": s_if, "LOF": s_lof}


def avaliar_injecao(X, base, vocab, ctx, pcol, valor_sec, seed=C.SEED,
                    conjuntos=("embedding", "coerência", "embedding + coerência")):
    Xi, bi, tipo = _injetar(X, base, vocab, pcol, valor_sec, seed=seed)
    linhas, concord = [], {}
    for conj in conjuntos:
        sc = _scores(features(Xi, bi, ctx, pcol, conj), seed)
        for nome, s in sc.items():
            for t in ["todas", "conta incompleta", "itens estranhos", "valor inflado"]:
                m = (tipo == "normal") | ((tipo == t) if t != "todas" else (tipo != "normal"))
                y = (tipo[m] != "normal").astype(int)
                k = int(y.sum())
                top = np.argsort(-s[m])[:k]
                linhas.append({"variaveis": conj, "modelo": nome, "anomalia": t, "n_anomalias": k,
                               "ROC_AUC": roc_auc_score(y, s[m]),
                               "Average_Precision": average_precision_score(y, s[m]),
                               "Precision@k": y[top].mean(), "taxa_base": y.mean()})
        a, b = sc["Isolation Forest"], sc["LOF"]
        top1 = max(int(0.01 * len(a)), 1)
        concord[conj] = {"spearman_IF_LOF": float(spearmanr(a, b).statistic),
                         "sobreposicao_top1pct": len(set(np.argsort(-a)[:top1]) &
                                                     set(np.argsort(-b)[:top1])) / top1}
    return pd.DataFrame(linhas), concord


def contas_atipicas(X, base, ctx, pcol, aihs, conjunto="coerência", top=30, seed=C.SEED):
    """Ranking das contas REAIS mais atípicas (sem injeção), pelo Isolation Forest."""
    F = features(X, base, ctx, pcol, conjunto)
    s = -IsolationForest(n_estimators=300, random_state=seed, n_jobs=-1).fit(F).score_samples(F)
    ordem = np.argsort(-s)[:top]
    out = base.iloc[ordem][["n_aih", "uf", "cnes", "proc_principal", "val_tot", "dias_perm"]].copy()
    out["n_itens"] = np.asarray(X[ordem].sum(1)).ravel()
    out["score_if"] = s[ordem]
    return out, s
