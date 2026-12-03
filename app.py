"""Protótipo do alerta para o faturista.   Rodar:  .venv/bin/streamlit run app.py"""
import pandas as pd
import streamlit as st

from src import alerta as A
from src import config as C
from src.cestas import carregar

st.set_page_config(page_title="Alerta de faturamento SIGTAP", layout="wide")


@st.cache_resource
def base():
    aih, itens, proc, compat = carregar()
    regras = A.carregar_regras()
    lac = pd.read_csv(C.TAB / "hospital_lacunas.csv", dtype={"cnes": str, "proc_principal": str,
                                                               "item": str})
    return proc, compat, regras, lac


proc, compat, regras, lac = base()
st.title("Alerta de itens possivelmente não faturados")
st.caption(f"Base: SIH/SUS {', '.join(C.UFS)} · {C.ANOS[0]}–{C.ANOS[-1]} · SIGTAP {C.COMPETENCIA_SIGTAP}. "
           "Os alertas são para CONFERÊNCIA do prontuário, não para inclusão automática.")

aba1, aba2 = st.tabs(["Conta (AIH)", "Hospital × mercado"])

with aba1:
    antecedentes = sorted({a for ant in regras.antecedentes for a in ant})
    nomes = {c: f"{c} · {proc.NO_PROCEDIMENTO.get(c, '?')}" for c in antecedentes}
    principal = st.selectbox("Procedimento principal", antecedentes, format_func=nomes.get)
    outros = st.multiselect("Itens já lançados na conta", antecedentes, format_func=nomes.get)
    lift_min = st.slider("Lift mínimo (especificidade da associação)", 1.5, 20.0, 3.0, 0.5)
    res = A.alertas([principal] + outros, regras, proc, compat, top=15, lift_min=lift_min)
    if res.empty:
        st.info("Nenhuma regra relevante para essa combinação.")
    else:
        st.dataframe(res.drop(columns="mensagem"), width="stretch", hide_index=True)
        for m in res.mensagem.head(5):
            st.write("• " + m)

with aba2:
    uf = st.selectbox("UF", sorted(lac.uf.dropna().unique()))
    cnes = st.selectbox("Hospital (CNES)", sorted(lac[lac.uf == uf].cnes.unique()))
    d = lac[(lac.cnes == cnes) & lac.alerta]
    c1, c2 = st.columns(2)
    c1.metric("Alertas", len(d))
    c2.metric("Potencial estimado (R$)", f"{d['potencial_R$'].sum():,.2f}")
    st.caption("Referência = hospitais pares (mesmo cluster de perfil) quando há volume; "
               "senão, mercado geral do Nordeste.")
    st.dataframe(d[["principal_nome", "item_nome", "item_opme", "n_hosp", "taxa_hospital",
                    "taxa_referencia", "referencia", "z", "potencial_R$"]].round(3),
                 width="stretch", hide_index=True)
