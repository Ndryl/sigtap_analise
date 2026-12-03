"""Configurações centrais do projeto."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW_SIH = DATA / "raw" / "sih"
RAW_SIGTAP = DATA / "raw" / "sigtap"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
PARTES = PROCESSED / "partes"
OUT = ROOT / "outputs"
FIG = OUT / "figuras"
TAB = OUT / "tabelas"

# ---------------------------------------------------------------- recorte
UFS = ["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"]  # Nordeste
ANOS = [2024, 2025]
MESES = list(range(1, 13))
COMPETENCIA_SIGTAP = "202512"
TREINO_ATE = 202506  # treino: competências <= jun/2025 · teste: jul–dez/2025
N_PROCESSOS = 3      # processos paralelos no preparo (cada um usa ~300-500 MB)

FTP_SIH = "ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados"
FTP_SIGTAP = "ftp://ftp2.datasus.gov.br/pub/sistemas/tup/downloads"

# ---------------------------------------------------------------- modelagem
SUPORTE_MIN_ITEM = 30        # item precisa aparecer em >= N AIHs
# Regras com 1 antecedente: contagem EXATA na base de treino inteira
CONTAGEM_MIN_PAR = 30        # par (A, c) precisa co-ocorrer em >= N AIHs
# Regras com 2 antecedentes: FP-Growth em amostra do treino
AMOSTRA_FPGROWTH = 300_000
CONTAGEM_MIN_TRIO = 30       # na amostra
GRADE_CONTAGEM = [1000, 300, 100, 30]  # análise de sensibilidade (contagem mínima do par)
CONFIANCA_MIN = 0.3
LIFT_MIN = 1.5
AMOSTRA_AVAL = 100_000       # AIHs do teste usadas na avaliação do recomendador
SEED = 42

for p in (INTERIM, PROCESSED, PARTES, FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)
