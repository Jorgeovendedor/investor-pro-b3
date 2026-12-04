from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_DIR = DATA_DIR / "db"
BACKUP_DIR = DATA_DIR / "backups"
DB_PATH = DATABASE_DIR / "investor_pro_b3.db"

GRAHAM_WEIGHTS_V1 = {
    "saude_financeira": 25.0,
    "valuation": 25.0,
    "rentabilidade": 20.0,
    "historico_lucros_proventos": 20.0,
    "tendencia_tecnica": 10.0,
}

BARSI_WEIGHTS_V1 = {
    "consistencia_proventos": 30.0,
    "dividend_yield": 25.0,
    "sustentabilidade_payout": 25.0,
    "margem_preco_teto": 20.0,
}