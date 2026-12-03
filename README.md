# Procedimentos SIGTAP e OPME: padrões de co-faturamento no SUS

Trabalho de **Aprendizado Não Supervisionado**. A partir do faturamento público de **7,4 milhões de internações** do SUS (SIH/SUS, 9 estados do Nordeste, 2024–2025), o projeto descobre quais procedimentos e OPME são faturados juntos. Com isso:

- gera alertas para o faturista: "procedimento X costuma vir com a OPME Y e o procedimento K";
- agrupa itens e hospitais;
- aponta contas atípicas.

## Tópicos e métricas

| Tópico | Técnicas | Métricas |
|---|---|---|
| Regras de associação | Apriori, FP-Growth, contagem exata esparsa (XᵀX) | suporte, confiança, lift, leverage, convicção, Zhang, Jaccard, certeza, Kulczynski; tempo e memória |
| Recomendação (aplicação) | ranking por regras vs. popularidade e co-ocorrência | HitRate@k, Precision@k, Recall@k, F1@k, MRR, NDCG@k, cobertura, % compatível SIGTAP |
| Embedding | PPMI + SVD (equivalente a word2vec), embedding de itens e de contas | variância retida, vizinhos associados, vizinhos no mesmo subgrupo |
| Redução de dimensionalidade | PCA, SVD truncado, t-SNE, UMAP | variância explicada (*scree*), *trustworthiness* |
| Clusterização de itens | K-Means, Hierárquico (ward/average/complete/single), GMM, DBSCAN, HDBSCAN, Louvain | inércia, silhueta, Davies-Bouldin, Calinski-Harabasz, BIC/AIC, correlação cofenética, modularidade, ARI, AMI, NMI, homogeneidade, completude, V-measure, estabilidade *bootstrap* |
| Clusterização de hospitais | Hellinger + PCA + K-Means/Ward/GMM | silhueta, DB, CH, BIC/AIC, ARI entre algoritmos |
| Lacunas hospital × pares | comparação com hospitais do mesmo cluster (*leave-hospital-out*) | taxa, *gap*, escore-z, potencial R$ |
| Anomalias | Isolation Forest, LOF (3 representações) | ROC-AUC, Average Precision, Precision@k via injeção sintética; concordância IF×LOF |

## Como rodar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.dados        # baixa (FTP DATASUS, ~2,4 GB) e prepara os dados (~20 min)
.venv/bin/python -m src.executar     # todas as análises (~30-40 min)
.venv/bin/jupyter notebook trabalho_nao_supervisionado.ipynb
.venv/bin/streamlit run app.py       # protótipo do alerta
```

Recorte (UFs, anos, competência SIGTAP, divisão treino/teste) e parâmetros ficam em `src/config.py`.
O pipeline foi escrito para máquinas modestas (testado com 7 GB de RAM):
- leitor DBF vetorizado;
- códigos guardados como categorias;
- co-ocorrência somada em blocos;
- matrizes completas só para amostras.

## Estrutura

```
src/
  config.py        recorte e parâmetros
  dados.py         download e preparo SIH (RD+SP) e SIGTAP, arquivo a arquivo
  cestas.py        carregamento compacto, vocabulário, matrizes esparsas, co-ocorrência em blocos
  regras.py        regras (pares exatos + FP-Growth), métricas, Apriori × FP-Growth, SIGTAP
  recomendador.py  recomendador e protocolos de avaliação
  clusters.py      embedding, PCA/t-SNE/UMAP, algoritmos e métricas de clusterização
  hospital.py      perfis e clusters de hospitais, lacunas hospital × pares
  anomalias.py     Isolation Forest / LOF com injeção de anomalias
  alerta.py        alerta explicável para uma conta
  graficos.py      figuras
  executar.py      pipeline completo
trabalho_nao_supervisionado.ipynb   notebook com resultados e explicações de cada métrica
app.py                              protótipo Streamlit
outputs/   figuras/, tabelas/ (CSV), metricas.json, notebook em HTML
```

## Fontes
- SIH/SUS (RD e SP): `ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados`
- SIGTAP (Tabela Unificada): `ftp2.datasus.gov.br/pub/sistemas/tup/downloads`
- Levy, O.; Goldberg, Y. *Neural Word Embedding as Implicit Matrix Factorization*. NeurIPS, 2014.

## Aviso
Os alertas indicam o que **costuma** ser faturado junto. Só o prontuário confirma se o item foi realizado. A ferramenta serve para recuperar receita legítima e evitar glosa, nunca para incluir itens não realizados.
