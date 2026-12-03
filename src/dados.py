"""Download e preparação dos dados: SIH/SUS (RD + SP) e SIGTAP.

Uso:  python -m src.dados
Projetado para volume grande (vários estados/anos) com pouca memória:
  * cada par (UF, mês) é processado isoladamente (download -> descompacta -> extrai -> parquet)
  * leitor de DBF vetorizado (numpy memmap), sem criar objetos Python por linha
  * códigos guardados como inteiros; viram texto/categoria só na leitura

Gera em data/processed/:
  aih.parquet          uma linha por AIH (hospital, procedimento principal, competência, valores)
  itens.parquet        uma linha por (AIH, item faturado), a partir do SP
  sigtap_proc.parquet  catálogo SIGTAP com grupo/subgrupo/forma de organização
  sigtap_compat.parquet tabela de compatibilidade entre procedimentos
"""
import subprocess
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import datasus_dbc
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from . import config as C


# ---------------------------------------------------------------- download
def _baixar(url, destino):
    if destino.exists() and destino.stat().st_size > 0:
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".part")
    subprocess.run(["curl", "-s", "--retry", "5", "--retry-delay", "5", "-o", str(tmp), url],
                   check=True)
    tmp.rename(destino)


def baixar_sigtap():
    pasta = C.RAW_SIGTAP / C.COMPETENCIA_SIGTAP
    if (pasta / "tb_procedimento.txt").exists():
        return pasta
    lista = subprocess.run(["curl", "-s", "--list-only", C.FTP_SIGTAP + "/"],
                           capture_output=True, text=True, check=True).stdout.split()
    zips = sorted(f for f in lista if f.startswith(f"TabelaUnificada_{C.COMPETENCIA_SIGTAP}"))
    destino = C.RAW_SIGTAP / zips[-1]
    _baixar(f"{C.FTP_SIGTAP}/{zips[-1]}", destino)
    with zipfile.ZipFile(destino) as z:
        z.extractall(pasta)
    return pasta


# ---------------------------------------------------------------- leitor DBF vetorizado
def ler_dbf(caminho, colunas):
    """Lê colunas de um DBF (dBase III) direto dos bytes, com numpy.memmap."""
    with open(caminho, "rb") as f:
        h = f.read(32)
        n = int.from_bytes(h[4:8], "little")
        tam_cab = int.from_bytes(h[8:10], "little")
        tam_reg = int.from_bytes(h[10:12], "little")
        campos, pos = {}, 1  # byte 0 de cada registro = flag de deleção
        while True:
            d = f.read(32)
            if not d or d[0] == 0x0D:
                break
            nome = d[:11].split(b"\x00")[0].decode("latin1")
            tam = d[16]
            campos[nome] = (pos, tam)
            pos += tam
    if n == 0:
        return pd.DataFrame(columns=colunas)
    mm = np.memmap(caminho, dtype=np.uint8, mode="r", offset=tam_cab, shape=(n, tam_reg))
    vivos = mm[:, 0] != ord("*")
    out = {}
    for c in colunas:
        ini, tam = campos[c]
        bruto = np.ascontiguousarray(mm[vivos, ini:ini + tam]).view(f"S{tam}").ravel()
        out[c] = np.char.strip(bruto)
    del mm
    return pd.DataFrame(out)


def _num(s, dtype="float32"):
    return pd.to_numeric(pd.Series(s).str.decode("latin1"), errors="coerce").astype(dtype)


def _int(s):
    return pd.to_numeric(pd.Series(s).str.decode("latin1"), errors="coerce").fillna(-1).astype("int64")


COLS_RD = ["N_AIH", "IDENT", "CNES", "PROC_REA", "DIAG_PRINC", "IDADE", "SEXO", "DIAS_PERM",
           "MORTE", "COMPLEX", "VAL_TOT", "VAL_SH", "VAL_SP", "VAL_ORTP", "ANO_CMPT", "MES_CMPT"]
COLS_SP = ["SP_NAIH", "SP_ATOPROF", "SP_QTD_ATO", "SP_VALATO"]


def processar_mes(uf, ano, mes):
    """Baixa, descompacta e converte um par RD/SP para parquet. Idempotente."""
    yy = str(ano)[2:]
    chave = f"{uf}{yy}{mes:02d}"
    saida_aih = C.PARTES / f"{chave}_aih.parquet"
    saida_itens = C.PARTES / f"{chave}_itens.parquet"
    if saida_aih.exists() and saida_itens.exists():
        return chave, -1
    dfs = {}
    for tipo, cols in (("RD", COLS_RD), ("SP", COLS_SP)):
        dbc = C.RAW_SIH / f"{tipo}{chave}.dbc"
        _baixar(f"{C.FTP_SIH}/{dbc.name}", dbc)
        dbf = C.INTERIM / f"{tipo}{chave}.dbf"
        datasus_dbc.decompress(str(dbc), str(dbf))
        try:
            dfs[tipo] = ler_dbf(dbf, cols)
        finally:
            dbf.unlink(missing_ok=True)
    rd, sp = dfs["RD"], dfs["SP"]

    # IDENT 1 = AIH normal (5 = continuação de longa permanência)
    rd = rd[rd.IDENT == b"1"]
    aih = pd.DataFrame({
        "aih": _int(rd.N_AIH.values),
        "uf": uf,
        "cnes": _int(rd.CNES.values).astype("int32"),
        "proc_principal": _int(rd.PROC_REA.values),
        "competencia": (_int(rd.ANO_CMPT.values) * 100 + _int(rd.MES_CMPT.values)).astype("int32"),
        "diag_princ": pd.Series(rd.DIAG_PRINC.values).str.decode("latin1").values,
        "idade": _num(rd.IDADE.values),
        "sexo": pd.Series(rd.SEXO.values).str.decode("latin1").values,
        "dias_perm": _num(rd.DIAS_PERM.values),
        "morte": _num(rd.MORTE.values),
        "complex": pd.Series(rd.COMPLEX.values).str.decode("latin1").values,
        "val_tot": _num(rd.VAL_TOT.values),
        "val_sh": _num(rd.VAL_SH.values),
        "val_sp": _num(rd.VAL_SP.values),
        "val_ortp": _num(rd.VAL_ORTP.values),
    }).drop_duplicates("aih")

    it = pd.DataFrame({"aih": _int(sp.SP_NAIH.values), "item": _int(sp.SP_ATOPROF.values),
                       "qtd": _num(sp.SP_QTD_ATO.values).fillna(0),
                       "valor": _num(sp.SP_VALATO.values).fillna(0)})
    it = it[(it.item > 0) & it.aih.isin(aih.aih)]
    it = it.groupby(["aih", "item"], as_index=False, sort=False).agg(qtd=("qtd", "sum"),
                                                                     valor=("valor", "sum"))
    it["principal"] = it.item.values == it.aih.map(aih.set_index("aih").proc_principal).values
    aih.to_parquet(saida_aih, index=False)
    it.to_parquet(saida_itens, index=False)
    return chave, len(aih)


def preparar_sih():
    tarefas = [(uf, a, m) for uf in C.UFS for a in C.ANOS for m in C.MESES]
    feitos = 0
    with ProcessPoolExecutor(C.N_PROCESSOS) as ex:
        futs = {ex.submit(processar_mes, *t): t for t in tarefas}
        for f in as_completed(futs):
            chave, n = f.result()
            feitos += 1
            if feitos % 20 == 0 or feitos == len(tarefas):
                print(f"  {feitos}/{len(tarefas)} arquivos ({chave}: {n} AIHs)", flush=True)
    consolidar()


def consolidar():
    """Junta as partes num único parquet por tabela (sem carregar tudo como objetos Python)."""
    for tabela in ("aih", "itens"):
        arquivos = sorted(C.PARTES.glob(f"*_{tabela}.parquet"))
        esquema = pq.read_schema(arquivos[0])
        with pq.ParquetWriter(C.PROCESSED / f"{tabela}.parquet", esquema) as w:
            for a in arquivos:
                w.write_table(pq.read_table(a).cast(esquema))
    # uma AIH pode, raramente, aparecer em mais de uma competência: mantém a primeira
    aih = pd.read_parquet(C.PROCESSED / "aih.parquet")
    dup = aih.aih.duplicated()
    if dup.any():
        aih = aih[~dup]
        aih.to_parquet(C.PROCESSED / "aih.parquet", index=False)
    print(f"  consolidado: {len(aih):,} AIHs (duplicadas removidas: {int(dup.sum())})")
    for a in C.PARTES.glob("*.parquet"):  # economiza disco; recria-se a partir dos .dbc
        a.unlink()


# ---------------------------------------------------------------- SIGTAP
def _ler_fixo(pasta, nome):
    """Lê uma tabela SIGTAP de largura fixa a partir do arquivo *_layout.txt."""
    lay = pd.read_csv(pasta / f"{nome}_layout.txt")
    colspecs = [(i - 1, f) for i, f in zip(lay.Inicio, lay.Fim)]
    return pd.read_fwf(pasta / f"{nome}.txt", colspecs=colspecs, names=lay.Coluna.tolist(),
                       dtype=str, encoding="latin1").apply(
        lambda s: s.str.strip() if s.dtype == object else s)


def preparar_sigtap(pasta):
    proc = _ler_fixo(pasta, "tb_procedimento")
    grupo = _ler_fixo(pasta, "tb_grupo")
    sub = _ler_fixo(pasta, "tb_sub_grupo")
    forma = _ler_fixo(pasta, "tb_forma_organizacao")

    p = proc[["CO_PROCEDIMENTO", "NO_PROCEDIMENTO", "TP_COMPLEXIDADE", "VL_SH", "VL_SP"]].copy()
    p["CO_GRUPO"] = p.CO_PROCEDIMENTO.str[:2]
    p["CO_SUB_GRUPO"] = p.CO_PROCEDIMENTO.str[2:4]
    p["CO_FORMA_ORGANIZACAO"] = p.CO_PROCEDIMENTO.str[4:6]
    p = (p.merge(grupo[["CO_GRUPO", "NO_GRUPO"]], on="CO_GRUPO", how="left")
          .merge(sub[["CO_GRUPO", "CO_SUB_GRUPO", "NO_SUB_GRUPO"]],
                 on=["CO_GRUPO", "CO_SUB_GRUPO"], how="left")
          .merge(forma[["CO_GRUPO", "CO_SUB_GRUPO", "CO_FORMA_ORGANIZACAO", "NO_FORMA_ORGANIZACAO"]],
                 on=["CO_GRUPO", "CO_SUB_GRUPO", "CO_FORMA_ORGANIZACAO"], how="left"))
    for c in ("VL_SH", "VL_SP"):
        p[c] = pd.to_numeric(p[c], errors="coerce") / 100  # valores vêm em centavos
    p["eh_opme"] = p.CO_GRUPO == "07"
    p.to_parquet(C.PROCESSED / "sigtap_proc.parquet", index=False)

    comp = _ler_fixo(pasta, "rl_procedimento_compativel")
    comp = comp.rename(columns={"CO_PROCEDIMENTO_PRINCIPAL": "principal",
                                "CO_PROCEDIMENTO_COMPATIVEL": "compativel",
                                "TP_COMPATIBILIDADE": "tipo"})
    # 1 = compatível, 2 = incompatível/excludente, 3 = concomitante (layout oficial)
    comp[["principal", "compativel", "tipo", "QT_PERMITIDA"]].to_parquet(
        C.PROCESSED / "sigtap_compat.parquet", index=False)
    return p, comp


def main():
    print("SIGTAP...")
    p, comp = preparar_sigtap(baixar_sigtap())
    print(f"  {len(p)} procedimentos, {len(comp)} regras de compatibilidade")
    print(f"SIH {C.UFS} {C.ANOS}...")
    preparar_sih()


if __name__ == "__main__":
    main()
