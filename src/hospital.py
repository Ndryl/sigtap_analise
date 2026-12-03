"""Hospitais: (1) clusterização por perfil de procedimentos e (2) lacunas hospital × mercado.

(1) Perfil = proporção das AIHs do hospital em cada subgrupo SIGTAP do procedimento principal.
    Transformação de Hellinger (raiz quadrada das proporções, adequada a dados composicionais)
    -> PCA -> K-Means / Ward / GMM.  Os clusters definem os "hospitais pares".

(2) Para cada hospital h, procedimento principal X e item c:
      taxa_ref = P(c | X) nos hospitais de referência (pares do mesmo cluster ou mercado geral),
                 SEM o próprio hospital (leave-hospital-out)
      z        = (taxa_h - taxa_ref) / sqrt(taxa_ref (1 - taxa_ref) / n_h)
    Alerta para CONFERÊNCIA do prontuário, nunca para inclusão automática.
"""
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from . import config as C


# ================================================================ (1) perfis
def perfil(aih, n_min=300):
    cats = aih.proc_principal.cat.categories
    sub_de_cat = pd.Index(cats.str[:4])
    sub = pd.Categorical(sub_de_cat[aih.proc_principal.cat.codes.values])
    ct = pd.crosstab(aih.cnes.values, sub)
    ct = ct[ct.sum(axis=1) >= n_min]
    ct = ct.loc[:, ct.sum(axis=0) > 0]
    P = ct.div(ct.sum(axis=1), axis=0)
    return P, ct.sum(axis=1).rename("n_aihs")


def pca_hospitais(P, var_alvo=0.9, seed=C.SEED):
    H = np.sqrt(P.values)  # Hellinger
    H = H - H.mean(0)
    pca = PCA(random_state=seed).fit(H)
    acum = np.cumsum(pca.explained_variance_ratio_)
    n = int(np.searchsorted(acum, var_alvo) + 1)
    Z = pca.transform(H)[:, :n]
    return Z, pca, n


def descrever_perfis(P, rotulos, proc, top=4):
    nomes = (proc.assign(sub=proc.CO_GRUPO + proc.CO_SUB_GRUPO)
                 .drop_duplicates("sub").set_index("sub").NO_SUB_GRUPO)
    linhas = []
    for c in sorted(set(rotulos)):
        m = P[rotulos == c].mean().sort_values(ascending=False)
        linhas.append({"cluster": c, "n_hospitais": int((rotulos == c).sum()),
                       "perfil_dominante": " | ".join(
                           f"{nomes.get(s, s)} {v:.0%}" for s, v in m.head(top).items())})
    return pd.DataFrame(linhas)


# ================================================================ (2) lacunas
def tabela_lacunas(aih, itens, proc, grupo_hosp=None, n_min_hosp=20, n_min_ref=30,
                   taxa_ref_min=0.5, gap_min=0.3, z_max=-3.0):
    """grupo_hosp: Series cnes -> cluster (hospitais pares). None = só mercado geral."""
    # Contagens feitas em fatias da base (memória constante, independentemente do volume)
    K = np.int64(len(itens.item.cat.categories) + 1)
    pos_all = itens.aih.values
    cod_all = itens.item.cat.codes.values
    val_all = itens.valor.values
    p_cod = aih.proc_principal.cat.codes.values.astype(np.int64)
    h_cod = aih.cnes.cat.codes.values.astype(np.int64)
    passo = 5_000_000

    def fatias():
        for a in range(0, len(itens), passo):
            pos = pos_all[a:a + passo]
            item = cod_all[a:a + passo].astype(np.int64)
            princ = p_cod[pos]
            dif = item != princ
            yield pos[dif], princ[dif], item[dif], val_all[a:a + passo][dif]

    # 1ª passada: (principal, item) no mercado + valor médio de cada item
    chaves, conts = [], []
    soma_v = np.zeros(int(K)); n_v = np.zeros(int(K))
    for pos, princ, item, valor in fatias():
        u, c = np.unique(princ * K + item, return_counts=True)
        chaves.append(u); conts.append(c)
        soma_v += np.bincount(item, weights=valor, minlength=int(K))
        n_v += np.bincount(item, minlength=int(K))
    c_pi = pd.Series(np.concatenate(conts)).groupby(np.concatenate(chaves)).sum()
    del chaves, conts
    vu = pd.Series(soma_v / np.maximum(n_v, 1))

    # denominadores
    base = pd.DataFrame({"h": h_cod, "p": p_cod})
    n_hp = base.groupby(["h", "p"]).size().rename("n_hosp")
    n_p = base.groupby("p").size().rename("n_total")
    del base

    # pré-filtro: pares (principal, item) com padrão forte no mercado
    p_de = c_pi.index.values // K
    n_p_de = n_p.reindex(p_de).values
    taxa = c_pi.values / n_p_de
    fortes = c_pi.index.values[(taxa >= taxa_ref_min * 0.6) & (n_p_de >= n_min_ref)]

    # 2ª passada: (hospital, principal, item) só para os pares fortes
    chaves, conts = [], []
    for pos, princ, item, _ in fatias():
        ch = princ * K + item
        m = np.isin(ch, fortes)
        u, c = np.unique(h_cod[pos[m]] * (K * K) + ch[m], return_counts=True)
        chaves.append(u); conts.append(c)
    t = pd.Series(np.concatenate(conts)).groupby(np.concatenate(chaves)).sum()
    del chaves, conts
    c_hpi = pd.DataFrame({"h": t.index.values // (K * K), "p": (t.index.values % (K * K)) // K,
                          "i": t.index.values % K, "c_hosp": t.values})

    # todas as combinações (hospital, principal) relevantes x itens fortes do principal
    pares = pd.DataFrame({"p": fortes // K, "i": fortes % K})
    hp = n_hp[n_hp >= n_min_hosp].reset_index()
    df = hp.merge(pares, on="p").merge(c_hpi, on=["h", "p", "i"], how="left")
    df["c_hosp"] = df.c_hosp.fillna(0)
    df["n_total"] = n_p.reindex(df.p).values
    df["c_total"] = pd.Series(c_pi.values, index=c_pi.index).reindex(
        df.p.astype(np.int64) * K + df.i).values

    # referência geral (sem o próprio hospital)
    df["n_ref_geral"] = df.n_total - df.n_hosp
    df["taxa_mercado_geral"] = (df.c_total - df.c_hosp) / df.n_ref_geral

    # referência por pares (mesmo cluster de perfil)
    cnes_cats = aih.cnes.cat.categories
    df["cnes"] = cnes_cats[df.h.values]
    if grupo_hosp is not None:
        df["grupo"] = df.cnes.map(grupo_hosp).fillna(-1).astype(int).values
        g_n = df.groupby(["grupo", "p", "i"]).n_hosp.transform("sum")
        g_c = df.groupby(["grupo", "p", "i"]).c_hosp.transform("sum")
        df["n_ref_pares"] = g_n - df.n_hosp
        df["taxa_pares"] = (g_c - df.c_hosp) / df.n_ref_pares.replace(0, np.nan)
        usa_pares = (df.grupo >= 0) & (df.n_ref_pares >= n_min_ref)
    else:
        df["grupo"], df["n_ref_pares"], df["taxa_pares"] = -1, 0, np.nan
        usa_pares = pd.Series(False, index=df.index)
    df["referencia"] = np.where(usa_pares, "pares (mesmo perfil)", "mercado geral")
    df["taxa_referencia"] = np.where(usa_pares, df.taxa_pares, df.taxa_mercado_geral)
    df["n_ref"] = np.where(usa_pares, df.n_ref_pares, df.n_ref_geral)
    df = df[(df.n_ref >= n_min_ref) & (df.taxa_referencia >= taxa_ref_min)].copy()

    df["taxa_hospital"] = df.c_hosp / df.n_hosp
    p = df.taxa_referencia.clip(1e-6, 1 - 1e-6)
    df["z"] = (df.taxa_hospital - p) / np.sqrt(p * (1 - p) / df.n_hosp)
    df["gap"] = df.taxa_referencia - df.taxa_hospital

    df["aihs_sem_item_esperado"] = (df.gap * df.n_hosp).round(1)
    df["valor_unit_medio"] = vu.reindex(df.i).values
    df["potencial_R$"] = (df.aihs_sem_item_esperado * df.valor_unit_medio).round(2)

    cods = itens.item.cat.categories
    df["proc_principal"] = cods[df.p.values]
    df["item"] = cods[df.i.values]
    df["principal_nome"] = df.proc_principal.map(proc.NO_PROCEDIMENTO)
    df["item_nome"] = df.item.map(proc.NO_PROCEDIMENTO)
    df["item_opme"] = df.item.str[:2].eq("07")
    uf = aih.drop_duplicates("cnes").set_index("cnes").uf.astype(str)
    df["uf"] = df.cnes.map(uf)
    df["alerta"] = (df.gap >= gap_min) & (df.z <= z_max)

    cols = ["uf", "cnes", "grupo", "proc_principal", "principal_nome", "item", "item_nome",
            "item_opme", "n_hosp", "taxa_hospital", "taxa_referencia", "referencia",
            "taxa_mercado_geral", "taxa_pares", "gap", "z", "aihs_sem_item_esperado",
            "valor_unit_medio", "potencial_R$", "alerta"]
    return df[cols].sort_values(["alerta", "potencial_R$"], ascending=False).reset_index(drop=True)


def resumo_hospitais(lacunas):
    a = lacunas[lacunas.alerta]
    return (a.groupby(["uf", "cnes"], observed=True)
             .agg(n_alertas=("item", "size"),
                  n_alertas_opme=("item_opme", "sum"),
                  procedimentos_afetados=("proc_principal", "nunique"),
                  **{"potencial_R$": ("potencial_R$", "sum")})
             .sort_values("potencial_R$", ascending=False).reset_index())
