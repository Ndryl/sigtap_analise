"""Pipeline completo:  python -m src.executar

1 dados -> 2 regras de associação (+ Apriori × FP-Growth, sensibilidade) -> 3 avaliação do alerta
-> 4 redução de dimensionalidade e clusterização dos itens -> 5 clusterização dos hospitais
-> 6 lacunas hospital × pares -> 7 anomalias -> outputs/ (tabelas, figuras, metricas.json)
"""
import gc
import json
import time

import numpy as np
import pandas as pd

from . import anomalias as AN
from . import cestas as K
from . import clusters as CL
from . import config as C
from . import graficos as G
from . import hospital as H
from . import recomendador as M
from . import regras as R

T0 = time.time()


def etapa(msg):
    print(f"[{time.strftime('%H:%M:%S')} +{(time.time() - T0) / 60:5.1f} min] {msg}", flush=True)


def salvar(df, nome, **kw):
    df.to_csv(C.TAB / f"{nome}.csv", index=False, **kw)


def main():
    metricas = {}

    # =========================================================== 1. dados
    if not (C.PROCESSED / "itens.parquet").exists():
        from . import dados
        dados.main()
    aih, itens, proc, compat = K.carregar()
    vocab = K.vocabulario(itens)
    treino, teste = K.split_temporal(aih)
    opme = {v for v in vocab if v.startswith("07")}
    metricas["dados"] = {
        "ufs": C.UFS, "anos": C.ANOS, "aihs": int(len(aih)), "hospitais": int(aih.cnes.nunique()),
        "pares_aih_item": int(len(itens)), "itens_distintos": int(itens.item.nunique()),
        "itens_modelo": int(len(vocab)), "itens_opme_modelo": len(opme),
        "aihs_treino": int(len(treino)), "aihs_teste": int(len(teste)),
        "treino": f"competências <= {C.TREINO_ATE}", "teste": f"competências > {C.TREINO_ATE}",
        "itens_por_aih_media": float(len(itens) / len(aih)),
        "aihs_por_uf": aih.uf.value_counts().astype(int).to_dict(),
    }
    etapa(f"Dados: {metricas['dados']}")

    # =========================================================== 5. hospitais: perfis
    etapa("Clusterização dos hospitais por perfil...")
    P, vol = H.perfil(aih)
    Zh, pca_h, n_comp = H.pca_hospitais(P)
    var_h = CL.varredura_k(Zh, ks=range(2, 21))
    salvar(var_h, "hospitais_kmeans_varredura_k")
    k_h = int(var_h.loc[var_h.silhueta.idxmax(), "k"])
    vg_h = CL.varredura_gmm(Zh, ks=range(2, 21))
    salvar(vg_h, "hospitais_gmm_bic_aic")
    rot_h = CL.kmeans(Zh, k_h)
    hosp_metr = []
    for nome, r in [("K-Means", rot_h), ("Hierárquico (Ward)", CL.aglomerativo(Zh, k_h)),
                    ("GMM", CL.gmm(Zh, k_h)[0])]:
        d = {"algoritmo": nome, "k": k_h}
        d.update(CL.metricas_internas(Zh, r))
        d["ARI_vs_KMeans"] = float(CL.adjusted_rand_score(rot_h, r))
        hosp_metr.append(d)
    hosp_metr = pd.DataFrame(hosp_metr)
    salvar(hosp_metr, "hospitais_clusters_metricas")
    perfis = H.descrever_perfis(P, rot_h, proc)
    salvar(perfis, "hospitais_perfis")
    grupo_hosp = pd.Series(rot_h, index=P.index)
    pd.DataFrame({"cnes": P.index, "cluster": rot_h, "n_aihs": vol.values}).to_csv(
        C.TAB / "hospitais_cluster.csv", index=False)
    G.mapa_hospitais(Zh[:, :2], rot_h, C.FIG / "08a_hospitais_pca.png",
                     f"Hospitais por perfil de procedimentos (PCA) · k={k_h}")
    metricas["clusters_hospitais"] = {
        "hospitais_com_>=300_aihs": int(len(P)), "dimensoes_perfil": int(P.shape[1]),
        "componentes_pca_90%": n_comp, "k": k_h,
        "pca_var_2_primeiras": float(pca_h.explained_variance_ratio_[:2].sum()),
        "metricas": hosp_metr.round(4).to_dict(orient="records")}

    # =========================================================== 6. lacunas
    etapa("Lacunas hospital × pares...")
    lac = H.tabela_lacunas(aih, itens, proc, grupo_hosp)
    salvar(lac, "hospital_lacunas")
    resumo_h = H.resumo_hospitais(lac)
    salvar(resumo_h, "hospital_resumo_alertas")
    G.lacunas_hospital(lac, C.FIG / "08_lacunas_hospital.png")
    metricas["hospitais_lacunas"] = {
        "pares_avaliados": int(len(lac)), "alertas": int(lac.alerta.sum()),
        "alertas_opme": int((lac.alerta & lac.item_opme).sum()),
        "alertas_por_referencia": lac[lac.alerta].referencia.value_counts().to_dict(),
        "hospitais_com_alerta": int(resumo_h.shape[0]),
        "potencial_total_R$": float(lac.loc[lac.alerta, "potencial_R$"].sum()),
    }

    rng = np.random.default_rng(C.SEED)
    etapa("Co-ocorrência exata do treino (em blocos)...")
    eh_treino = (aih.competencia <= C.TREINO_ATE).values
    Co_tr, n_tr = K.coocorrencia_blocos(itens, vocab, eh_treino)
    freq_tr = Co_tr.diagonal()
    Xfpg, _, _ = K.matriz(itens, K.amostra(treino, C.AMOSTRA_FPGROWTH), vocab, len(aih))

    aval = K.amostra(teste, C.AMOSTRA_AVAL)
    cestas_teste = M.cestas_dict(itens, aval, vocab)
    principal = dict(zip(aih.aih.values[np.isin(aih.aih.values, aval)],
                         aih.proc_principal.astype(str).values[np.isin(aih.aih.values, aval)]))

    etapa("Co-ocorrência da base inteira (em blocos) e amostras...")
    Co_all, n_all = K.coocorrencia_blocos(itens, vocab)
    Xb, _, _ = K.matriz(itens, K.amostra(aih.aih.values, 1_000_000, seed=C.SEED + 3), vocab, len(aih))
    s_aih = K.amostra(teste, 60_000, seed=C.SEED + 7)
    Xs, s_aih, _ = K.matriz(itens, s_aih, vocab, len(aih))
    sub = itens[itens.aih.isin(s_aih) & ~itens.principal]
    valor_sec = sub.groupby("aih").valor.sum().reindex(s_aih).fillna(0).values
    del sub

    del itens
    gc.collect()
    etapa("Base de itens liberada da memória.")


    # =========================================================== 2. regras
    etapa("Apriori × FP-Growth...")
    comp_alg = R.comparar_apriori_fpgrowth(Xfpg, vocab)
    salvar(comp_alg, "apriori_vs_fpgrowth")
    G.apriori_vs_fpgrowth(comp_alg, C.FIG / "02b_apriori_vs_fpgrowth.png")

    etapa("Sensibilidade à contagem mínima (regras de 1 antecedente)...")
    sens = []
    for cmin in C.GRADE_CONTAGEM:
        rg = R.regras_pares(Co_tr, n_tr, vocab, cmin)
        rg["n_antecedentes"] = 1
        rg = R.filtrar_uteis(R.anotar(rg, proc, compat))
        m = M.RecomendadorRegras(rg, max_ant=1)
        a = M.avaliar_loo(m, cestas_teste, principal)
        b = M.avaliar_loo(m, cestas_teste, principal, opme=opme)
        sens.append({"contagem_min": cmin, "n_regras": len(rg), "HitRate@5_geral": a["HitRate@5"],
                     "MRR_geral": a["MRR"], "HitRate@5_opme": b["HitRate@5"], "MRR_opme": b["MRR"]})
        etapa(f"  contagem {cmin}: {sens[-1]}")
    sens = pd.DataFrame(sens)
    salvar(sens, "sensibilidade_contagem")
    G.sensibilidade_contagem(sens, C.FIG / "01_sensibilidade_contagem.png")

    etapa("Regras finais (pares exatos + trios FP-Growth)...")
    regras, n_itemsets = R.minerar(Co_tr, n_tr, vocab, Xfpg)
    regras = R.anotar(regras, proc, compat)
    uteis = R.filtrar_uteis(regras)
    metricas["regras"] = {
        "itemsets_frequentes_amostra": int(n_itemsets), "regras_total": int(len(regras)),
        "regras_uteis": int(len(uteis)),
        "regras_uteis_1_antecedente": int((uteis.n_antecedentes == 1).sum()),
        "regras_uteis_2_antecedentes": int((uteis.n_antecedentes == 2).sum()),
        "regras_uteis_consequente_opme": int(uteis.consequente_opme.sum()),
        "status_sigtap": regras.status_sigtap.value_counts().to_dict(),
        "resumo": R.resumo_metricas(uteis).round(4).to_dict(orient="index"),
    }
    R.resumo_metricas(uteis).to_csv(C.TAB / "regras_resumo_metricas.csv")
    cols = ["antecedentes_txt", "consequente", "consequente_nome", "consequente_opme", "n_aihs",
            *R.METRICAS, "status_sigtap", "fonte"]
    salvar(uteis[cols].sort_values("lift", ascending=False).head(200_000), "regras_uteis")
    (uteis[uteis.n_antecedentes == 1][cols]
        .assign(antecedente_nome=lambda d: d.antecedentes_txt.map(proc.NO_PROCEDIMENTO))
        .sort_values(["antecedentes_txt", "confidence"], ascending=[True, False])
        .to_csv(C.TAB / "regras_1_antecedente.csv", index=False))
    (uteis.drop(columns=["antecedents"]).assign(antecedentes=uteis.antecedents.apply(list))
        .to_parquet(C.PROCESSED / "regras_uteis.parquet"))
    G.dispersao_regras(uteis, C.FIG / "02_regras_suporte_confianca.png")
    del Xfpg
    gc.collect()

    # =========================================================== 3. avaliação do alerta
    etapa("Avaliando o recomendador...")
    modelos = [M.RecomendadorRegras(uteis, max_ant=2, nome="regras (1 e 2 antecedentes)"),
               M.RecomendadorRegras(uteis[uteis.n_antecedentes == 1], max_ant=1,
                                    nome="co-ocorrência c/ 1 item"),
               M.RecomendadorPopularidade(freq_tr, vocab)]
    loo = pd.DataFrame([M.avaliar_loo(m, cestas_teste, principal) for m in modelos])
    loo_opme = pd.DataFrame([M.avaliar_loo(m, cestas_teste, principal, opme=opme) for m in modelos])
    so_p = pd.DataFrame([M.avaliar_so_principal(m, cestas_teste, principal) for m in modelos])
    comp = pd.DataFrame([M.taxa_compatibilidade(m, cestas_teste, principal, compat) for m in modelos])
    loo["cobertura_catalogo"] = loo.itens_distintos_recomendados / len(vocab)
    for df, nome in [(loo, "recomendador_loo_geral"), (loo_opme, "recomendador_loo_opme"),
                     (so_p, "recomendador_so_principal"), (comp, "recomendador_compatibilidade")]:
        salvar(df, nome)
    metricas["recomendador"] = {
        "aihs_avaliadas": int(len(cestas_teste)),
        "loo_geral": loo.round(4).to_dict(orient="records"),
        "loo_opme": loo_opme.round(4).to_dict(orient="records"),
        "so_principal": so_p.round(4).to_dict(orient="records"),
        "compatibilidade_sigtap": comp.round(4).to_dict(orient="records"),
    }
    G.comparacao_modelos(loo, C.FIG / "03_recomendador_geral.png",
                         "Item escondido recuperado no top-k (teste jul–dez/2025)")
    G.comparacao_modelos(loo_opme, C.FIG / "04_recomendador_opme.png",
                         "Só OPME escondida: recuperada no top-k")
    etapa(loo.round(3).to_string())
    del Co_tr, modelos
    gc.collect()

    # =========================================================== 4. itens: redução + clusters
    etapa("Itens: PPMI, embedding, PCA...")
    freq_all = Co_all.diagonal()
    Co = CL.sem_diagonal(Co_all)
    Mppmi = CL.ppmi(Co)
    pconf = Co.multiply(1 / np.maximum(freq_all, 1)[:, None]).tocsr()  # conf(i -> j)
    del Co
    Z, var_exp = CL.embedding(None, dim=32, M=Mppmi)
    etapa("Embedding: avaliação por dimensão e vizinhos...")
    emb_dims = CL.avaliar_embedding(Mppmi, vocab)
    salvar(emb_dims, "embedding_dimensoes")
    G.embedding_dims(emb_dims, 32, C.FIG / "05f_embedding_dimensoes.png")
    exemplos = [c for c in ["0702030813", "0411010034", "0407030034", "0406030014", "0303140151"]
                if c in set(vocab)]
    opme_freq = [vocab[i] for i in np.argsort(-freq_all) if vocab[i].startswith("07")][:2]
    viz = CL.vizinhos_exemplo(Z, vocab, proc, list(dict.fromkeys(exemplos + opme_freq)))
    salvar(viz, "embedding_vizinhos_exemplo")
    tab_pca, resumo_pca = CL.analise_pca(Mppmi)
    salvar(tab_pca, "pca_variancia_itens")
    G.scree(tab_pca, C.FIG / "05a_pca_scree.png")
    ref_g = pd.Series(vocab).str[:2].values
    ref_s = pd.Series(vocab).str[:4].values
    eh_opme = ref_g == "07"

    etapa("Projeções 2D (PCA, t-SNE, UMAP)...")
    proj, tab_proj = CL.projecoes_2d(Z)
    salvar(tab_proj, "projecoes_2d_trustworthiness")
    G.projecoes(proj, tab_proj, eh_opme, C.FIG / "05b_projecoes_2d.png")

    etapa("K-Means, GMM, hierárquico, DBSCAN, HDBSCAN, Louvain...")
    varr = CL.varredura_k(Z)
    salvar(varr, "kmeans_varredura_k")
    k = int(varr.loc[varr.silhueta.idxmax(), "k"])
    G.cotovelo(varr, k, C.FIG / "05_kmeans_escolha_k.png")

    vg = CL.varredura_gmm(Z)
    salvar(vg, "gmm_bic_aic")
    k_gmm = int(vg.loc[vg.BIC.idxmin(), "k"])
    G.gmm_bic(vg, k_gmm, C.FIG / "05c_gmm_bic_aic.png")

    tab_link, ligacoes = CL.comparar_linkages(Z, k)
    salvar(tab_link, "hierarquico_linkages")
    G.dendrograma(ligacoes["ward"], k, C.FIG / "05d_dendrograma_ward.png")

    kd, eps = CL.k_distancias(Z, k=5)
    G.k_dist(kd, eps, C.FIG / "05e_dbscan_k_distancias.png")

    rot_gmm, conf_gmm = CL.gmm(Z, k_gmm)
    rot = {"K-Means": CL.kmeans(Z, k), "Hierárquico (Ward)": CL.aglomerativo(Z, k),
           "Hierárquico (average)": CL.aglomerativo(Z, k, "average"),
           "GMM": rot_gmm, "DBSCAN": CL.dbscan(Z, eps, 5), "HDBSCAN": CL.hdbscan(Z, 5)}
    aval_cl = [CL.avaliar(Z, r, ref_g, ref_s, n) for n, r in rot.items()]
    aval_cl[3]["prob_media_atribuicao"] = float(conf_gmm.mean())
    grafo = CL.grafo_lift(Co_all, n_all, vocab)
    for res in (1.0, 2.0):
        r, mod = CL.louvain(grafo, resolucao=res)
        nome = f"Louvain (res={res:g})"
        rot[nome] = r
        aval_cl.append(CL.avaliar(Z, r, ref_g, ref_s, nome, {"modularidade": mod}))
    aval_cl.append(CL.avaliar(Z, pd.factorize(ref_s)[0], ref_g, ref_s, "Referência: subgrupo SIGTAP"))
    aval_cl = pd.DataFrame(aval_cl)
    salvar(aval_cl, "clusters_metricas")
    G.metricas_externas(aval_cl[~aval_cl.algoritmo.str.startswith("Referência")],
                        C.FIG / "06_clusters_vs_sigtap.png")
    etapa(aval_cl.round(3).to_string())

    etapa("Estabilidade (bootstrap, amostra de 1 milhão de AIHs)...")
    estab = CL.estabilidade(Xb, k, n_boot=10)
    del Xb
    salvar(estab, "clusters_estabilidade")
    itens_cl, desc = CL.descrever(rot["K-Means"], vocab, proc, freq_all)
    salvar(itens_cl, "clusters_itens_kmeans")
    salvar(desc, "clusters_descricao_kmeans")
    xy = proj.get("UMAP", proj["t-SNE"])
    G.mapa_itens(xy, eh_opme, rot["K-Means"], C.FIG / "07_mapa_itens_umap.png",
                 f"Mapa dos itens por co-faturamento · números = clusters K-Means (k={k})")
    metricas["embedding"] = emb_dims.round(4).to_dict(orient="records")
    metricas["reducao_dimensionalidade"] = {
        "svd_dim": 32, "svd_variancia_explicada": float(var_exp), "pca": resumo_pca,
        "projecoes_2d": tab_proj.round(4).to_dict(orient="records")}
    metricas["clusters_itens"] = {
        "k_kmeans (máx. silhueta)": k, "k_gmm (mín. BIC)": k_gmm, "dbscan_eps": eps,
        "grafo_nos": grafo.number_of_nodes(), "grafo_arestas": grafo.number_of_edges(),
        "avaliacao": aval_cl.round(4).to_dict(orient="records"),
        "linkages": tab_link.round(4).to_dict(orient="records"),
        "estabilidade": estab.round(4).to_dict(orient="records"),
        "clusters_mistos_pct": float((desc.pureza_grupo < 0.8).mean()),
        "clusters_com_opme": int((desc.pct_opme > 0).sum()),
    }
    del Co_all, grafo
    gc.collect()

    # =========================================================== 7. anomalias
    etapa("Anomalias (Isolation Forest, LOF)...")
    base = aih.set_index("aih").loc[s_aih].reset_index()
    base["proc_principal"] = base.proc_principal.astype(str)
    pcol = pd.Index(vocab).get_indexer(base.proc_principal)
    tr_aih = aih[aih.competencia <= C.TREINO_ATE]
    med = tr_aih.groupby("proc_principal", observed=True).val_tot.median()
    med.index = med.index.astype(str)
    ctx = AN.Contexto(Z, Mppmi, pconf, med.reindex(vocab).values)
    inj, concord = AN.avaliar_injecao(Xs, base, vocab, ctx, pcol, valor_sec)
    salvar(inj, "anomalias_injecao")
    G.anomalias_auc(inj[inj.variaveis == "coerência"], C.FIG / "09_anomalias_auc.png")
    G.anomalias_variaveis(inj, C.FIG / "09b_anomalias_por_variaveis.png")
    atip, _ = AN.contas_atipicas(Xs, base, ctx, pcol, s_aih)
    atip["principal_nome"] = atip.proc_principal.map(proc.NO_PROCEDIMENTO)
    salvar(atip, "anomalias_contas_atipicas")
    metricas["anomalias"] = {"aihs_amostra": int(len(s_aih)),
                             "injecao": inj.round(4).to_dict(orient="records"),
                             "concordancia_IF_LOF": concord}

    with open(C.OUT / "metricas.json", "w") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2, default=float)
    etapa("Concluído. Resultados em outputs/")


if __name__ == "__main__":
    main()
