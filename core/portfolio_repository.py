from __future__ import annotations

from dataclasses import dataclass
import csv
from datetime import datetime, timezone
import math
from pathlib import Path
import sqlite3
from typing import Any

COLUNAS_CSV_MOVIMENTACOES = [
    "ticker",
    "tipo_operacao",
    "quantidade",
    "preco_unitario",
    "taxas",
    "data_operacao",
    "observacao",
]

LINHAS_EXEMPLO_CSV = [
    {
        "ticker": "BBAS3",
        "tipo_operacao": "COMPRA",
        "quantidade": "100",
        "preco_unitario": "26.50",
        "taxas": "0.20",
        "data_operacao": "2026-10-15",
        "observacao": "Compra inicial",
    },
    {
        "ticker": "BBAS3",
        "tipo_operacao": "COMPRA",
        "quantidade": "50",
        "preco_unitario": "27.10",
        "taxas": "0.10",
        "data_operacao": "2026-11-15",
        "observacao": "Reforco de posicao",
    },
]


@dataclass
class PosicaoAtivo:
    ticker: str
    quantidade: float
    preco_medio: float
    custo_total: float
    resultado_realizado: float


@dataclass
class ResumoImportacaoCarteira:
    importados: int = 0
    ignorados: int = 0
    erros: list[str] = None

    def __post_init__(self):
        if self.erros is None:
            self.erros = []


def init_portfolio_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS movimentacoes_carteira (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            tipo_operacao TEXT NOT NULL CHECK (tipo_operacao IN ('COMPRA', 'VENDA')),
            quantidade REAL NOT NULL,
            preco_unitario REAL NOT NULL,
            taxas REAL NOT NULL DEFAULT 0.0,
            data_operacao TEXT NOT NULL,
            observacao TEXT,
            criado_em TEXT NOT NULL
        )
        """
    )
    conn.commit()


def gerar_arquivo_modelo_csv(caminho_destino: str | Path) -> Path:
    """Gera o arquivo CSV modelo com as colunas oficiais e linhas de exemplo."""
    destino = Path(caminho_destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUNAS_CSV_MOVIMENTACOES)
        writer.writeheader()
        writer.writerows(LINHAS_EXEMPLO_CSV)
    return destino


def _parse_numero(valor: Any, default: float | None = None) -> float | None:
    if valor is None:
        return default
    if isinstance(valor, bool):
        return default
    if isinstance(valor, (int, float)):
        num = float(valor)
        return default if (math.isnan(num) or math.isinf(num)) else num

    texto = str(valor).strip()
    if not texto:
        return default

    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")

    try:
        num = float(texto)
    except ValueError:
        return default
    if math.isnan(num) or math.isinf(num):
        return default
    return num


def registrar_movimentacao(
    conn: sqlite3.Connection,
    ticker: str,
    tipo_operacao: str,
    quantidade: float,
    preco_unitario: float,
    data_operacao: str,
    taxas: float = 0.0,
    observacao: str | None = None,
) -> int:
    init_portfolio_tables(conn)
    ticker_limpo = ticker.strip().upper()
    tipo_limpo = tipo_operacao.strip().upper()

    if not ticker_limpo:
        raise ValueError("Ticker obrigatório.")
    if tipo_limpo not in {"COMPRA", "VENDA"}:
        raise ValueError("tipo_operacao deve ser COMPRA ou VENDA.")
    if quantidade <= 0:
        raise ValueError("quantidade deve ser maior que zero.")
    if preco_unitario <= 0:
        raise ValueError("preco_unitario deve ser maior que zero.")
    if taxas < 0:
        raise ValueError("taxas não pode ser negativa.")

    criado_em = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cursor = conn.execute(
        """
        INSERT INTO movimentacoes_carteira (
            ticker, tipo_operacao, quantidade, preco_unitario,
            taxas, data_operacao, observacao, criado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticker_limpo,
            tipo_limpo,
            float(quantidade),
            float(preco_unitario),
            float(taxas),
            data_operacao.strip(),
            observacao.strip() if observacao else None,
            criado_em,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def importar_movimentacoes_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
) -> ResumoImportacaoCarteira:
    init_portfolio_tables(conn)
    resumo = ResumoImportacaoCarteira()
    path = Path(caminho_csv)
    if not path.exists():
        resumo.erros.append(f"Arquivo não encontrado: {path}")
        return resumo

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            ticker = (row.get("ticker") or "").strip().upper()
            tipo = (row.get("tipo_operacao") or "").strip().upper()
            qtd = _parse_numero(row.get("quantidade"))
            preco = _parse_numero(row.get("preco_unitario"))
            taxas = _parse_numero(row.get("taxas"), default=0.0)
            data_op = (row.get("data_operacao") or "").strip()
            obs = (row.get("observacao") or "").strip() or None

            if not ticker or tipo not in {"COMPRA", "VENDA"} or not data_op:
                resumo.ignorados += 1
                resumo.erros.append(f"Linha {idx}: ticker, tipo_operacao ou data_operacao inválido.")
                continue
            if qtd is None or qtd <= 0 or preco is None or preco <= 0 or taxas is None or taxas < 0:
                resumo.ignorados += 1
                resumo.erros.append(f"Linha {idx} ({ticker}): quantidade, preco_unitario ou taxas inválido.")
                continue

            try:
                registrar_movimentacao(
                    conn=conn,
                    ticker=ticker,
                    tipo_operacao=tipo,
                    quantidade=qtd,
                    preco_unitario=preco,
                    data_operacao=data_op,
                    taxas=taxas,
                    observacao=obs,
                )
                resumo.importados += 1
            except Exception as exc:
                resumo.erros.append(f"Linha {idx} ({ticker}): {exc}")

    return resumo


def calcular_posicoes(conn: sqlite3.Connection) -> dict[str, PosicaoAtivo]:
    """Calcula quantidade atual, preço médio, custo total e resultado realizado por ticker."""
    init_portfolio_tables(conn)
    rows = conn.execute(
        """
        SELECT ticker, tipo_operacao, quantidade, preco_unitario, taxas
        FROM movimentacoes_carteira
        ORDER BY data_operacao ASC, id ASC
        """
    ).fetchall()

    estado: dict[str, dict[str, float]] = {}
    for row in rows:
        ticker = str(row["ticker"]).upper()
        tipo = str(row["tipo_operacao"]).upper()
        qtd = float(row["quantidade"])
        preco = float(row["preco_unitario"])
        taxas = float(row["taxas"] or 0.0)

        if ticker not in estado:
            estado[ticker] = {
                "qtd": 0.0,
                "custo": 0.0,
                "pm": 0.0,
                "realizado": 0.0,
            }

        item = estado[ticker]
        if tipo == "COMPRA":
            custo_operacao = (qtd * preco) + taxas
            item["qtd"] += qtd
            item["custo"] += custo_operacao
            item["pm"] = (item["custo"] / item["qtd"]) if item["qtd"] > 0 else 0.0
        elif tipo == "VENDA":
            if qtd > item["qtd"] + 1e-9:
                raise ValueError(f"Venda de {qtd} em {ticker} excede posição atual ({item['qtd']}).")
            pm_referencia = item["pm"]
            resultado_op = ((preco - pm_referencia) * qtd) - taxas
            item["realizado"] += resultado_op
            item["qtd"] -= qtd
            if item["qtd"] <= 1e-9:
                item["qtd"] = 0.0
                item["custo"] = 0.0
                item["pm"] = 0.0
            else:
                item["custo"] = item["pm"] * item["qtd"]

    posicoes: dict[str, PosicaoAtivo] = {}
    for ticker, dados in sorted(estado.items()):
        posicoes[ticker] = PosicaoAtivo(
            ticker=ticker,
            quantidade=round(dados["qtd"], 6),
            preco_medio=round(dados["pm"], 4),
            custo_total=round(dados["custo"], 2),
            resultado_realizado=round(dados["realizado"], 2),
        )
    return posicoes