"""Montagem das cestas (transações) por AIH, com uso de memória contido.

Convenções (para caber dezenas de milhões de linhas em pouca RAM):
  * aih.aih   = posição da AIH na tabela (int32, 0..n-1); o número original fica em aih.n_aih
  * itens.aih = mesma posição (int32)  -> junção AIH-item é indexação direta, sem hash
  * códigos SIGTAP viram categoria (texto de 10 dígitos) com o MESMO dtype em
    itens.item e aih.proc_principal (2 bytes por linha e comparáveis entre si)
"""
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse

from . import config as C

COLS_AIH = ["aih", "uf", "cnes", "proc_principal", "competencia", "val_tot", "dias_perm", "idade"]


def _categoria(valores_int, uniq, dtype):
    return pd.Categorical.from_codes(np.searchsorted(uniq, valores_int).astype(np.int16), dtype=dtype)


def carregar():
    aih = pd.read_parquet(C.PROCESSED / "aih.parquet", columns=COLS_AIH)
    ids = aih.aih.values
    ordem = np.argsort(ids, kind="stable")
    ids_ord = ids[ordem]

    pf = pq.ParquetFile(C.PROCESSED / "itens.parquet")
    # 1ª passada: códigos distintos (lote a lote, sem carregar a coluna inteira)
    uniq = np.unique(aih.proc_principal.values)
    for rg in range(pf.num_row_groups):
        col = pf.read_row_group(rg, columns=["item"]).column(0).to_numpy()
        uniq = np.union1d(uniq, np.unique(col))
    dtype = pd.CategoricalDtype([f"{x:010d}" for x in uniq])

    # 2ª passada: preenche vetores pré-alocados
    n = pf.metadata.num_rows
    a_pos = np.empty(n, np.int32)
    a_item = np.empty(n, np.int16)
    a_valor = np.empty(n, np.float32)
    a_princ = np.empty(n, bool)
    i = 0
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["aih", "item", "valor", "principal"])
        k = t.num_rows
        pos = ordem[np.searchsorted(ids_ord, t.column("aih").to_numpy())]
        o = np.argsort(pos, kind="stable")  # itens de cada AIH contíguos (cada AIH vive num só mês)
        a_pos[i:i + k] = pos[o]
        a_item[i:i + k] = np.searchsorted(uniq, t.column("item").to_numpy())[o]
        a_valor[i:i + k] = t.column("valor").to_numpy()[o]
        a_princ[i:i + k] = t.column("principal").to_numpy()[o]
        i += k
        del t
    itens = pd.DataFrame({"aih": a_pos,
                          "item": pd.Categorical.from_codes(a_item, dtype=dtype),
                          "valor": a_valor, "principal": a_princ}, copy=False)

    aih = aih.rename(columns={"aih": "n_aih"})
    aih.insert(0, "aih", np.arange(len(aih), dtype=np.int32))
    aih["proc_principal"] = _categoria(aih.proc_principal.values, uniq, dtype)
    u_cnes = np.unique(aih.cnes.values)
    aih["cnes"] = _categoria(aih.cnes.values, u_cnes,
                             pd.CategoricalDtype([f"{x:07d}" for x in u_cnes]))
    aih["uf"] = aih.uf.astype("category")

    proc = pd.read_parquet(C.PROCESSED / "sigtap_proc.parquet").set_index("CO_PROCEDIMENTO")
    compat = pd.read_parquet(C.PROCESSED / "sigtap_compat.parquet")
    return aih, itens, proc, compat


def vocabulario(itens, suporte_min=C.SUPORTE_MIN_ITEM):
    """Itens que aparecem em >= suporte_min AIHs (cada par AIH-item já é único)."""
    freq = itens.item.value_counts()
    return np.sort(freq[freq >= suporte_min].index.astype(str).values)


def _colunas(itens, vocab):
    return pd.Index(vocab).get_indexer(itens.item.cat.categories).astype(np.int32)


def matriz(itens, aihs, vocab, n_aih_total, passo=5_000_000):
    """Matriz binária esparsa (CSR, float32) só para as AIHs em `aihs` (posições).

    Percorre os itens em fatias para não criar vetores temporários do tamanho da base.
    Use para amostras; para a base inteira use `coocorrencia_blocos`.
    """
    aihs = np.asarray(aihs)
    linha_de = np.full(n_aih_total, -1, np.int32)
    linha_de[aihs] = np.arange(len(aihs), dtype=np.int32)
    col_de_cat = _colunas(itens, vocab)
    codes = itens.item.cat.codes.values
    pos = itens.aih.values
    L, Cc = [], []
    for i in range(0, len(itens), passo):
        lin = linha_de[pos[i:i + passo]]
        col = col_de_cat[codes[i:i + passo]]
        m = (lin >= 0) & (col >= 0)
        L.append(lin[m])
        Cc.append(col[m])
    lin, col = np.concatenate(L), np.concatenate(Cc)
    del L, Cc
    X = sparse.csr_matrix((np.ones(len(lin), dtype=np.float32), (lin, col)),
                          shape=(len(aihs), len(vocab)))
    X.sum_duplicates()
    X.data[:] = 1
    return X, aihs, np.asarray(vocab)


def coocorrencia_blocos(itens, vocab, mascara_aih=None, passo=2_000_000):
    """Co = XᵀX (item x item, diagonal = frequência) somando blocos de linhas.

    Os itens de uma mesma AIH são contíguos no parquet (gerado por groupby), então cortar
    as fatias nas trocas de AIH dá o resultado exato sem montar X inteira.
    Retorna (Co, n_aihs).
    """
    col_de_cat = _colunas(itens, vocab)
    codes = itens.item.cat.codes.values
    pos = itens.aih.values
    V = len(vocab)
    Co = sparse.csr_matrix((V, V), dtype=np.float64)
    n_aihs = 0
    i, n = 0, len(itens)
    while i < n:
        j = min(i + passo, n)
        while j < n and pos[j] == pos[j - 1]:  # não corta uma AIH ao meio
            j += 1
        p, c = pos[i:j], col_de_cat[codes[i:j]]
        m = c >= 0
        if mascara_aih is not None:
            m &= mascara_aih[p]
        p, c = p[m], c[m]
        u, lin = np.unique(p, return_inverse=True)
        n_aihs += len(u)
        Xc = sparse.csr_matrix((np.ones(len(lin), np.float32), (lin, c)), shape=(len(u), V))
        Xc.sum_duplicates()
        Xc.data[:] = 1
        Co = Co + (Xc.T @ Xc).astype(np.float64)
        i = j
    return Co.tocsr(), n_aihs


def split_temporal(aih, ate=C.TREINO_ATE):
    """Treino = competências <= `ate`; teste = depois (aprende o passado, alerta o futuro)."""
    treino = aih.loc[aih.competencia <= ate, "aih"].values
    teste = aih.loc[aih.competencia > ate, "aih"].values
    return treino, teste


def amostra(aihs, n, seed=C.SEED):
    rng = np.random.default_rng(seed)
    if len(aihs) <= n:
        return np.asarray(aihs)
    return np.sort(rng.choice(aihs, size=n, replace=False))
