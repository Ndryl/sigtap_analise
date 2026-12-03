"""Regras de associação escaláveis + validação contra o SIGTAP.

* Regras com 1 antecedente (A -> c): contagem EXATA na base de treino inteira via XᵀX esparso.
* Regras com 2 antecedentes ({A,B} -> c): FP-Growth (mlxtend) numa amostra grande do treino.
As métricas são calculadas pelas mesmas fórmulas (as da mlxtend) a partir das contagens.
"""
import time

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, fpgrowth

from . import config as C

METRICAS = ["support", "confidence", "lift", "leverage", "conviction", "zhangs_metric",
            "jaccard", "certainty", "kulczynski"]


def metricas(n, cA, cC, cAC):
    """Métricas de regra A -> C a partir de contagens (vetorizado)."""
    sA, sC, sAC = cA / n, cC / n, cAC / n
    conf = sAC / sA
    with np.errstate(divide="ignore", invalid="ignore"):
        conv = np.where(conf >= 1, np.inf, (1 - sC) / (1 - conf))
        lev = sAC - sA * sC
        zhang = lev / np.maximum(sAC * (1 - sA), sA * (sC - sAC))
        cert = np.where(conf > sC, (conf - sC) / (1 - sC), (conf - sC) / sC)
    return pd.DataFrame({
        "antecedent support": sA, "consequent support": sC, "support": sAC,
        "confidence": conf, "lift": conf / sC, "leverage": lev, "conviction": conv,
        "zhangs_metric": zhang, "jaccard": sAC / (sA + sC - sAC), "certainty": cert,
        "kulczynski": 0.5 * (conf + sAC / sC), "n_aihs": np.asarray(cAC).astype(int),
    })


def regras_pares(Co, n, vocab, contagem_min=C.CONTAGEM_MIN_PAR, confianca=C.CONFIANCA_MIN):
    """Regras A -> c exatas a partir de Co = XᵀX (diagonal = frequência de cada item)."""
    f = Co.diagonal().astype(np.float64)
    Co = Co.tocoo()
    m = (Co.row != Co.col) & (Co.data >= contagem_min)
    a, c, cnt = Co.row[m], Co.col[m], Co.data[m].astype(np.float64)
    df = metricas(n, f[a], f[c], cnt)
    df.insert(0, "antecedents", [(vocab[i],) for i in a])
    df.insert(1, "consequente", vocab[c])
    df["fonte"] = "exata (treino completo)"
    return df[df.confidence >= confianca]


def regras_trios(Xs, vocab, contagem_min=C.CONTAGEM_MIN_TRIO, confianca=C.CONFIANCA_MIN):
    n = Xs.shape[0]
    df = pd.DataFrame.sparse.from_spmatrix(Xs.astype(bool), columns=vocab)
    freq = fpgrowth(df, min_support=contagem_min / n, use_colnames=True, max_len=3)
    sup = dict(zip(freq.itemsets, freq.support))
    linhas = []
    for s3, s in zip(freq.itemsets, freq.support):
        if len(s3) != 3:
            continue
        for c in s3:
            ant = s3 - {c}
            linhas.append((tuple(sorted(ant)), c, sup[ant], sup[frozenset([c])], s))
    if not linhas:
        return pd.DataFrame(), len(freq)
    t = pd.DataFrame(linhas, columns=["antecedents", "consequente", "sA", "sC", "sAC"])
    df = metricas(n, t.sA.values * n, t.sC.values * n, np.round(t.sAC.values * n))
    df.insert(0, "antecedents", t.antecedents.values)
    df.insert(1, "consequente", t.consequente.values)
    df["fonte"] = f"FP-Growth (amostra {n:,})".replace(",", ".")
    return df[df.confidence >= confianca], len(freq)


def minerar(Co, n, vocab, Xamostra, contagem_par=C.CONTAGEM_MIN_PAR,
            contagem_trio=C.CONTAGEM_MIN_TRIO):
    pares = regras_pares(Co, n, vocab, contagem_par)
    trios, n_itemsets = regras_trios(Xamostra, vocab, contagem_trio)
    r = pd.concat([pares, trios], ignore_index=True)
    r["n_antecedentes"] = r.antecedents.apply(len)
    return r, n_itemsets


def _rss_mb(pid):
    try:
        with open(f"/proc/{pid}/status") as f:
            for linha in f:
                if linha.startswith("VmRSS"):
                    return int(linha.split()[1]) / 1024
    except FileNotFoundError:
        pass
    return 0.0


def _rodar_limitado(fila, nome, Xs, vocab, suporte, limite_bytes):
    """Executa um algoritmo num processo separado (o pai vigia a memória e encerra se passar)."""
    import tracemalloc
    try:
        df = pd.DataFrame.sparse.from_spmatrix(Xs.astype(bool), columns=vocab)
        kw = {"low_memory": False} if nome == "Apriori (padrão)" else \
             {"low_memory": True} if nome == "Apriori (low_memory)" else {}
        fn = fpgrowth if nome == "FP-Growth" else apriori
        tracemalloc.start()
        t = time.perf_counter()
        fi = fn(df, min_support=suporte, use_colnames=True, max_len=3, **kw)
        fila.put((len(fi), time.perf_counter() - t, tracemalloc.get_traced_memory()[1] / 2**20, ""))
    except MemoryError:
        fila.put((np.nan, np.nan, np.nan, f"estourou o limite de {limite_bytes / 2**30:.1f} GB"))


def comparar_apriori_fpgrowth(X, vocab, tamanhos=(10_000, 25_000, 50_000), suporte=0.005,
                              seed=C.SEED, limite_gb=1.5):
    """Tempo, pico de memória e nº de itemsets: Apriori (padrão e low_memory) vs FP-Growth.

    Cada execução roda num processo novo com teto de memória: o Apriori padrão materializa
    candidatos x transações de uma vez e, se passar do teto, o estouro é registrado como
    resultado em vez de derrubar o pipeline.
    """
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    rng = np.random.default_rng(seed)
    linhas, estourou = [], set()
    for n in tamanhos:
        idx = rng.choice(X.shape[0], size=min(n, X.shape[0]), replace=False)
        Xs = X[idx]
        for nome in ("Apriori (padrão)", "Apriori (low_memory)", "FP-Growth"):
            if nome in estourou:
                linhas.append({"algoritmo": nome, "n_transacoes": len(idx), "suporte_min": suporte,
                               "itemsets": np.nan, "segundos": np.nan, "pico_memoria_MB": np.nan,
                               "observacao": "não executado (estourou em tamanho menor)"})
                continue
            fila = ctx.Queue()
            proc = ctx.Process(target=_rodar_limitado,
                               args=(fila, nome, Xs, vocab, suporte, int(limite_gb * 2**30)))
            proc.start()
            pico_rss, matou = 0.0, False
            while proc.is_alive():
                rss = _rss_mb(proc.pid)
                pico_rss = max(pico_rss, rss)
                if rss > limite_gb * 1024:
                    proc.kill()
                    matou = True
                    break
                proc.join(0.2)
            proc.join()
            if matou:
                res = (np.nan, np.nan, np.nan, f"estourou o teto de {limite_gb:g} GB de RAM")
            elif fila.empty():
                res = (np.nan, np.nan, np.nan, f"processo encerrado (código {proc.exitcode})")
            else:
                res = fila.get()
            if res[3]:
                estourou.add(nome)
            linhas.append({"algoritmo": nome, "n_transacoes": len(idx), "suporte_min": suporte,
                           "itemsets": res[0], "segundos": res[1], "pico_memoria_MB": res[2],
                           "observacao": res[3]})
    return pd.DataFrame(linhas)


def anotar(regras, proc, compat):
    """Descrições SIGTAP, tipo do item e status de compatibilidade oficial."""
    r = regras.reset_index(drop=True)
    r["antecedentes_txt"] = r.antecedents.apply(" + ".join)
    r["consequente_nome"] = r.consequente.map(proc.NO_PROCEDIMENTO)
    r["consequente_grupo"] = r.consequente.str[:2]
    r["consequente_opme"] = r.consequente_grupo.eq("07")

    # compatibilidade: explode antecedentes e cruza com a tabela oficial nos dois sentidos
    ex = pd.DataFrame({"rid": np.repeat(np.arange(len(r)), r.n_antecedentes.values),
                       "ant": [a for ant in r.antecedents for a in ant]})
    ex["cons"] = r.consequente.values[ex.rid.values]
    comp = compat[["principal", "compativel", "tipo"]].drop_duplicates(["principal", "compativel"])
    m1 = ex.merge(comp, left_on=["ant", "cons"], right_on=["principal", "compativel"])
    m2 = ex.merge(comp, left_on=["cons", "ant"], right_on=["principal", "compativel"])
    tipos = pd.concat([m1[["rid", "tipo"]], m2[["rid", "tipo"]]])
    rid = np.arange(len(r))
    incomp = np.isin(rid, tipos.rid[tipos.tipo == "2"].values)
    comp_ok = np.isin(rid, tipos.rid[tipos.tipo != "2"].values)
    r["status_sigtap"] = np.where(incomp, "incompativel",
                                  np.where(comp_ok, "compativel_sigtap", "sem_regra_sigtap"))
    return r


def filtrar_uteis(regras, lift_min=C.LIFT_MIN):
    """Regras que viram alerta: lift relevante e sem incompatibilidade oficial."""
    return regras[(regras.lift >= lift_min) & (regras.status_sigtap != "incompativel")]


def resumo_metricas(regras):
    d = regras[METRICAS].astype(float).replace([np.inf, -np.inf], np.nan).describe().T
    return d[["mean", "50%", "min", "max"]].rename(columns={"50%": "mediana"})
