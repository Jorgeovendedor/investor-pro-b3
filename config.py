from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
BACKUP_DIR = DATABASE_DIR / "backups"
EXPORTS_DIR = BASE_DIR / "exports"

DB_PATH = DATABASE_DIR / "investor_pro_b3.db"

APP_TITLE = "INVESTOR PRO B3"
APP_VERSION = "1.0.0-mvp"

GRAHAM_WEIGHTS_V1 = {
    "saude_financeira": 25,
    "valuation": 30,
    "rentabilidade": 15,
    "historico_lucros_proventos": 15,
    "tendencia_tecnica": 15,
}

BARSI_DY_TARGETS = [0.06, 0.08, 0.10, 0.12, 0.15]