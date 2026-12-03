"""Alerta explicável para o faturista: dado o que já está na conta, o que o mercado costuma faturar junto."""
from itertools import combinations

import pandas as pd

from . import config as C


def carregar_regras():
    r = pd.read_parquet(C.PROCESSED / "regras_uteis.parquet")
    r["chave"] = r.antecedentes.apply(lambda a: frozenset(a))
    return r


def alertas(cesta, regras, proc, compat=None, top=10, max_ant=3, lift_min=3.0):
    """Retorna os itens sugeridos com a regra que justifica cada um.

    cesta    : lista de códigos SIGTAP já lançados na AIH (o 1º é tratado como principal)
    lift_min : só exibe associações específicas. Itens genéricos (hemograma, ureia...) têm
               confiança alta em qualquer conta, mas lift baixo, e poluiriam o alerta.
    """
    cesta = [c.strip() for c in cesta if c and c.strip()]
    conj = set(cesta)
    subs = {frozenset(s) for t in range(1, max_ant + 1) for s in combinations(sorted(conj), t)}
    r = regras[regras.chave.isin(subs) & ~regras.consequente.isin(conj) & (regras.lift >= lift_min)]
    if r.empty:
        return pd.DataFrame()
    r = (r.sort_values(["confidence", "lift"], ascending=False)
          .drop_duplicates("consequente").head(top))
    out = pd.DataFrame({
        "item_sugerido": r.consequente,
        "descricao": r.consequente.map(proc.NO_PROCEDIMENTO),
        "opme": r.consequente_opme,
        "porque": r.antecedentes.apply(lambda a: " + ".join(a)),
        "confianca": r.confidence.round(3),
        "lift": r.lift.round(1),
        "suporte": r.support.round(4),
    })
    if compat is not None and cesta:
        pares = compat.groupby(["principal", "compativel"]).tipo.first().to_dict()
        p = cesta[0]
        mapa = {"1": "compatível", "2": "INCOMPATÍVEL", "3": "concomitante"}
        out["sigtap_vs_principal"] = out.item_sugerido.map(
            lambda i: mapa.get(pares.get((p, i)) or pares.get((i, p)), "sem regra explícita"))
        out = out[out.sigtap_vs_principal != "INCOMPATÍVEL"]
    out["mensagem"] = [
        f"Em {c:.0%} das contas com {pq} o mercado também fatura {i} ({str(d)[:60].lower()}). "
        "Verifique se foi realizado/utilizado."
        for c, pq, i, d in zip(out.confianca, out.porque, out.item_sugerido, out.descricao)]
    return out.reset_index(drop=True)
