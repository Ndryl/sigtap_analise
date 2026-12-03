"""Recomendador de itens possivelmente não faturados + protocolo de avaliação.

Protocolos (no conjunto de TESTE, out-dez, nunca visto no treino):
  A) Leave-one-out: esconde 1 item secundário/OPME da AIH e verifica se ele volta no top-k.
  B) Só o principal: o faturista informa só o procedimento principal; quantos dos
     demais itens reais o sistema sugere (precision@k / recall@k).
Baselines: popularidade global e co-ocorrência simples com o principal (regras de 1 antecedente).
"""
from collections import defaultdict
from itertools import combinations

import numpy as np
import pandas as pd


class RecomendadorRegras:
    def __init__(self, regras, max_ant=3, nome="regras"):
        self.nome = nome
        self.max_ant = max_ant
        self.idx = defaultdict(list)
        for ant, cons, conf, lift in zip(regras.antecedents, regras.consequente,
                                         regras.confidence, regras.lift):
            if len(ant) <= max_ant:
                self.idx[frozenset(ant)].append((cons, conf, lift))

    def recomendar(self, cesta, k=10, limite_subconj=3000):
        cesta = set(cesta)
        score = {}
        itens = sorted(cesta)
        n = 0
        for tam in range(1, self.max_ant + 1):
            for sub in combinations(itens, tam):
                n += 1
                if n > limite_subconj:
                    break
                for cons, conf, lift in self.idx.get(frozenset(sub), ()):
                    if cons in cesta:
                        continue
                    s = (conf, lift)
                    if s > score.get(cons, (0, 0)):
                        score[cons] = s
        ordem = sorted(score.items(), key=lambda kv: kv[1], reverse=True)
        return [c for c, _ in ordem[:k]]


class RecomendadorPopularidade:
    nome = "popularidade"

    def __init__(self, freq, vocab):
        self.ordem = list(vocab[np.argsort(-np.asarray(freq))])

    def recomendar(self, cesta, k=10):
        cesta = set(cesta)
        return [c for c in self.ordem if c not in cesta][:k]


# ------------------------------------------------------------------ métricas
def _dcg(rel):
    return sum(r / np.log2(i + 2) for i, r in enumerate(rel))


def avaliar_loo(modelo, cestas, principal, ks=(1, 3, 5, 10), opme=None, seed=42):
    """Protocolo A. `cestas`: dict aih -> set(itens); `principal`: dict aih -> código."""
    rng = np.random.default_rng(seed)
    hits = {k: [] for k in ks}
    rr, ndcg, recs_all = [], {k: [] for k in ks}, set()
    kmax = max(ks)
    for aih, cesta in cestas.items():
        cand = [i for i in cesta if i != principal.get(aih)]
        if opme is not None:
            cand = [i for i in cand if i in opme]
        if not cand or len(cesta) < 2:
            continue
        alvo = cand[rng.integers(len(cand))]
        recs = modelo.recomendar(cesta - {alvo}, k=kmax)
        recs_all.update(recs)
        pos = recs.index(alvo) if alvo in recs else None
        rr.append(1 / (pos + 1) if pos is not None else 0)
        for k in ks:
            h = pos is not None and pos < k
            hits[k].append(h)
            ndcg[k].append(_dcg([1 if r == alvo else 0 for r in recs[:k]]))  # IDCG = 1
    out = {"modelo": modelo.nome, "n_casos": len(rr), "MRR": np.mean(rr)}
    for k in ks:
        out[f"HitRate@{k}"] = np.mean(hits[k])
        out[f"Precision@{k}"] = np.mean(hits[k]) / k
        out[f"NDCG@{k}"] = np.mean(ndcg[k])
    out["itens_distintos_recomendados"] = len(recs_all)
    return out


def avaliar_so_principal(modelo, cestas, principal, ks=(3, 5, 10)):
    """Protocolo B: entrada = {principal}; verdade = demais itens da AIH."""
    prec = {k: [] for k in ks}
    rec = {k: [] for k in ks}
    f1 = {k: [] for k in ks}
    for aih, cesta in cestas.items():
        p = principal.get(aih)
        if p not in cesta or len(cesta) < 2:
            continue
        verdade = cesta - {p}
        recs = modelo.recomendar({p}, k=max(ks))
        for k in ks:
            acertos = len(set(recs[:k]) & verdade)
            pk = acertos / k
            rk = acertos / len(verdade)
            prec[k].append(pk)
            rec[k].append(rk)
            f1[k].append(0 if pk + rk == 0 else 2 * pk * rk / (pk + rk))
    out = {"modelo": modelo.nome, "n_casos": len(prec[ks[0]])}
    for k in ks:
        out[f"Precision@{k}"] = np.mean(prec[k])
        out[f"Recall@{k}"] = np.mean(rec[k])
        out[f"F1@{k}"] = np.mean(f1[k])
    return out


def cestas_dict(itens, aihs, vocab):
    sub = itens[itens.aih.isin(set(aihs)) & itens.item.isin(set(vocab))]
    return sub.groupby("aih").item.agg(set).to_dict()


def taxa_compatibilidade(modelo, cestas, principal, compat, k=5, amostra=3000, seed=42):
    """% das sugestões (que tenham regra SIGTAP) que são oficialmente incompatíveis."""
    pares = compat.groupby(["principal", "compativel"]).tipo.first().to_dict()
    rng = np.random.default_rng(seed)
    chaves = list(cestas)
    sel = rng.choice(len(chaves), size=min(amostra, len(chaves)), replace=False)
    total = incomp = comp = 0
    for i in sel:
        aih = chaves[i]
        p = principal.get(aih)
        for r in modelo.recomendar(cestas[aih], k=k):
            total += 1
            t = pares.get((p, r)) or pares.get((r, p))
            incomp += t == "2"
            comp += t in {"1", "3", "4", "5"}
    return {"modelo": modelo.nome, "sugestoes": total,
            "pct_incompativel_sigtap": incomp / max(total, 1),
            "pct_compativel_sigtap": comp / max(total, 1)}
