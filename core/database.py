import sqlite3
from pathlib import Path
from config import DB_PATH, DATABASE_DIR, BACKUP_DIR
import unicodedata

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_DB_PADRAO = RAIZ_PROJETO / "data" / "db" / "investor_pro_b3.db"

def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    destino = Path(db_path) if db_path else CAMINHO_DB_PADRAO
    destino.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(destino))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    schema = """
    CREATE TABLE IF NOT EXISTS ativos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT NOT NULL UNIQUE,
        nome TEXT NOT NULL,
        classe TEXT NOT NULL,
        setor TEXT,
        subsetor TEXT,
        segmento TEXT,
        link_ri TEXT,
        criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cotacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ativo_id INTEGER NOT NULL,
        data_ref TEXT NOT NULL,
        abertura REAL,
        maxima REAL,
        minima REAL,
        fechamento REAL,
        volume REAL,
        fonte TEXT NOT NULL,
        coletado_em TEXT NOT NULL,
        FOREIGN KEY (ativo_id) REFERENCES ativos (id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS fundamentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ativo_id INTEGER NOT NULL,
        periodo_ref TEXT NOT NULL,
        lpa REAL,
        vpa REAL,
        pl REAL,
        p_vp REAL,
        roe REAL,
        roic REAL,
        roa REAL,
        divida_liq_ebitda REAL,
        liquidez_corrente REAL,
        payout REAL,
        fonte TEXT NOT NULL,
        coletado_em TEXT NOT NULL,
        FOREIGN KEY (ativo_id) REFERENCES ativos (id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS proventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ativo_id INTEGER NOT NULL,
        tipo TEXT NOT NULL,
        valor REAL NOT NULL,
        data_com TEXT,
        data_pagamento TEXT,
        fonte TEXT NOT NULL,
        coletado_em TEXT NOT NULL,
        FOREIGN KEY (ativo_id) REFERENCES ativos (id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS analises_versoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ativo_id INTEGER NOT NULL,
        metodologia TEXT NOT NULL,
        versao_metodologia TEXT NOT NULL,
        data_base TEXT NOT NULL,
        pontuacao_total REAL,
        classificacao TEXT,
        justificativas_json TEXT,
        dados_ausentes_json TEXT,
        criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ativo_id) REFERENCES ativos (id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS historico_atualizacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ativo_id INTEGER,
        origem TEXT NOT NULL,
        descricao TEXT NOT NULL,
        executado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ativo_id) REFERENCES ativos (id) ON DELETE SET NULL
    );

    CREATE INDEX IF NOT EXISTS idx_cotacoes_ativo_data ON cotacoes (ativo_id, data_ref);
    CREATE INDEX IF NOT EXISTS idx_fundamentos_ativo_periodo ON fundamentos (ativo_id, periodo_ref);
    CREATE INDEX IF NOT EXISTS idx_proventos_ativo_data ON proventos (ativo_id, data_pagamento);
    CREATE INDEX IF NOT EXISTS idx_analises_ativo_metodologia ON analises_versoes (ativo_id, metodologia, data_base);
    """
    with conn:
        conn.executescript(schema)


def upsert_ativo(
    conn: sqlite3.Connection,
    ticker: str,
    nome: str,
    classe: str = "Acao",
    setor: str | None = None,
    subsetor: str | None = None,
    segmento: str | None = None,
    link_ri: str | None = None,
) -> int:
    ticker_clean = ticker.strip().upper()
    with conn:
        conn.execute(
            """
            INSERT INTO ativos (ticker, nome, classe, setor, subsetor, segmento, link_ri)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(ticker) DO UPDATE SET
                nome = excluded.nome,
                classe = excluded.classe,
                setor = COALESCE(excluded.setor, ativos.setor),
                subsetor = COALESCE(excluded.subsetor, ativos.subsetor),
                segmento = COALESCE(excluded.segmento, ativos.segmento),
                link_ri = COALESCE(excluded.link_ri, ativos.link_ri)
            """,
            (ticker_clean, nome.strip(), classe, setor, subsetor, segmento, link_ri),
        )
        row = conn.execute(
            "SELECT id FROM ativos WHERE ticker = ?", (ticker_clean,)
        ).fetchone()
    return int(row["id"])


def registrar_atualizacao(
    conn: sqlite3.Connection,
    origem: str,
    descricao: str,
    ativo_id: int | None = None,
) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO historico_atualizacoes (ativo_id, origem, descricao)
            VALUES (?, ?, ?)
            """,
            (ativo_id, origem, descricao),
        )


def salvar_ativo_com_log(
    conn: sqlite3.Connection,
    ticker: str,
    nome: str,
    classe: str = "Acao",
    setor: str | None = None,
    subsetor: str | None = None,
    segmento: str | None = None,
    link_ri: str | None = None,
) -> int:
    ticker_clean = ticker.strip().upper()
    if not ticker_clean:
        raise ValueError("O ticker do ativo é obrigatório.")
    if not nome.strip():
        raise ValueError("O nome da companhia é obrigatório.")

    ativo_id = upsert_ativo(
        conn=conn,
        ticker=ticker_clean,
        nome=nome,
        classe=classe,
        setor=setor,
        subsetor=subsetor,
        segmento=segmento,
        link_ri=link_ri,
    )
    registrar_atualizacao(
        conn=conn,
        ativo_id=ativo_id,
        origem="cadastro_manual",
        descricao=f"Cadastro/atualização mestre do ativo {ticker_clean}",
    )
    return ativo_id


def _normalizar_texto(texto: str) -> str:
    decomposed = unicodedata.normalize("NFKD", texto.strip().lower())
    sem_acentos = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return sem_acentos


def buscar_ativos(
    conn: sqlite3.Connection,
    termo: str = "",
    setor: str = "Todos",
    classe: str = "Todas",
) -> list[sqlite3.Row]:
    query = "SELECT * FROM ativos WHERE 1=1"
    params: list[str] = []

    if setor and setor != "Todos":
        query += " AND setor = ?"
        params.append(setor)

    if classe and classe != "Todas":
        query += " AND classe = ?"
        params.append(classe)

    query += " ORDER BY ticker ASC"
    rows = conn.execute(query, params).fetchall()

    if not termo.strip():
        return rows

    termo_norm = _normalizar_texto(termo)
    return [
        row
        for row in rows
        if termo_norm in _normalizar_texto(row["ticker"])
        or termo_norm in _normalizar_texto(row["nome"])
    ]


def listar_setores(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        """
        SELECT DISTINCT setor FROM ativos
        WHERE setor IS NOT NULL AND TRIM(setor) != ''
        ORDER BY setor ASC
        """
    ).fetchall()
    return ["Todos"] + [row["setor"] for row in rows]