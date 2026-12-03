import os, struct, sys, json, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import datasus_dbc
RAW = Path("/home/ndryl/Desktop/Faculdade/trabalho/data/raw/sih")
TMP = Path(sys.argv[1])

def medir(f):
    out = TMP / (f.stem + ".dbf")
    datasus_dbc.decompress(str(f), str(out))
    with open(out, "rb") as h:
        hd = h.read(32)
    n, hl, rl = struct.unpack("<IHH", hd[4:12])
    tam = out.stat().st_size
    out.unlink()
    return {"arquivo": f.name, "tipo": f.name[:2], "uf": f.name[2:4], "dbc_bytes": f.stat().st_size,
            "dbf_bytes": tam, "registros": n, "colunas": (hl - 33) // 32, "bytes_registro": rl}

if __name__ == "__main__":
    fs = sorted(RAW.glob("*.dbc"))
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(medir, fs))
    json.dump(res, open(sys.argv[2], "w"))
    print(len(res))
