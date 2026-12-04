from __future__ import annotations

from dataclasses import dataclass, field
import csv
from datetime import datetime, timezone
import math
from pathlib import Path
import sqlite3
from typing import Any
from core.database import salvar_ativo_com_log

from core.data_repository import (
    registrar_cotacao,
    registrar_fundamentos,
    registrar_provento,
)


@dataclass
class ImportSummary:
    origem: str
    importados: int = 0
    ignorados: int = 0
    erros: list[str] = field(default_factory=list)


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parse_float_ou_none(valor: Any) -> float | None:
    if valor is None:
        return None
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        num = float(valor)
        return None if (math.isnan(num) or math.isinf(num)) else num

    texto = str(valor).strip()
    if not texto or texto.upper() in {"NA", "N/A", "ND", "N/D", "NONE", "NULL", "-"}:
        return None

    # Suporta formato brasileiro (1.234,56) e padrão ponto (1234.56)
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")

    try:
        num = float(texto)
    except ValueError:
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return num


def _normalizar_ticker_b3(ticker: str) -> str:
    limpo = ticker.strip().upper()
    if limpo.endswith(".SA"):
        return limpo[:-3]
    return limpo


def _ticker_para_yfinance(ticker: str) -> str:
    limpo = ticker.strip().upper()
    return limpo if limpo.endswith(".SA") else f"{limpo}.SA"


def importar_cotacoes_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
    fonte_padrao: str = "CSV",
) -> ImportSummary:
    """Importa cotações de CSV (colunas: ticker, data_ref, fechamento, abertura, maxima, minima, volume, fonte)."""
    resumo = ImportSummary(origem=f"csv_cotacoes:{caminho_csv}")
    path = Path(caminho_csv)
    if not path.exists():
        resumo.erros.append(f"Arquivo não encontrado: {path}")
        return resumo

    coletado_em = _agora_iso()
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            ticker_raw = (row.get("ticker") or "").strip()
            data_ref = (row.get("data_ref") or row.get("data") or "").strip()
            fechamento = _parse_float_ou_none(row.get("fechamento") or row.get("preco"))

            if not ticker_raw or not data_ref or fechamento is None:
                resumo.ignorados += 1
                resumo.erros.append(f"Linha {idx}: ticker, data_ref ou fechamento inválido/ausente.")
                continue

            ticker = _normalizar_ticker_b3(ticker_raw)
            abertura = _parse_float_ou_none(row.get("abertura"))
            maxima = _parse_float_ou_none(row.get("maxima"))
            minima = _parse_float_ou_none(row.get("minima"))
            volume = _parse_float_ou_none(row.get("volume"))
            fonte = (row.get("fonte") or fonte_padrao).strip() or fonte_padrao

            try:
                registrar_cotacao(
                    conn=conn,
                    ticker=ticker,
                    data_ref=data_ref,
                    fechamento=fechamento,
                    abertura=abertura,
                    maxima=maxima,
                    minima=minima,
                    volume=volume,
                    fonte=fonte,
                    coletado_em=coletado_em,
                )
                resumo.importados += 1
            except Exception as exc:
                resumo.erros.append(f"Linha {idx} ({ticker}): {exc}")

    return resumo


def importar_fundamentos_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
    fonte_padrao: str = "CSV",
) -> ImportSummary:
    """Importa fundamentos de CSV preservando campos ausentes como None."""
    resumo = ImportSummary(origem=f"csv_fundamentos:{caminho_csv}")
    path = Path(caminho_csv)
    if not path.exists():
        resumo.erros.append(f"Arquivo não encontrado: {path}")
        return resumo

    coletado_em = _agora_iso()
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            ticker_raw = (row.get("ticker") or "").strip()
            periodo_ref = (row.get("periodo_ref") or row.get("periodo") or "").strip()
            if not ticker_raw or not periodo_ref:
                resumo.ignorados += 1
                resumo.erros.append(f"Linha {idx}: ticker ou periodo_ref ausente.")
                continue

            ticker = _normalizar_ticker_b3(ticker_raw)
            fonte = (row.get("fonte") or fonte_padrao).strip() or fonte_padrao

            try:
                registrar_fundamentos(
                    conn=conn,
                    ticker=ticker,
                    periodo_ref=periodo_ref,
                    fonte=fonte,
                    coletado_em=coletado_em,
                    lpa=_parse_float_ou_none(row.get("lpa")),
                    vpa=_parse_float_ou_none(row.get("vpa")),
                    pl=_parse_float_ou_none(row.get("pl")),
                    p_vp=_parse_float_ou_none(row.get("p_vp")),
                    roe=_parse_float_ou_none(row.get("roe")),
                    roa=_parse_float_ou_none(row.get("roa")),
                    liquidez_corrente=_parse_float_ou_none(row.get("liquidez_corrente")),
                    divida_liq_ebitda=_parse_float_ou_none(row.get("divida_liq_ebitda")),
                    payout=_parse_float_ou_none(row.get("payout")),
                )
                resumo.importados += 1
            except Exception as exc:
                resumo.erros.append(f"Linha {idx} ({ticker}): {exc}")

    return resumo


def importar_proventos_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
    fonte_padrao: str = "CSV",
) -> ImportSummary:
    """Importa proventos de CSV (colunas: ticker, tipo, valor, data_com, data_pagamento, fonte)."""
    resumo = ImportSummary(origem=f"csv_proventos:{caminho_csv}")
    path = Path(caminho_csv)
    if not path.exists():
        resumo.erros.append(f"Arquivo não encontrado: {path}")
        return resumo

    coletado_em = _agora_iso()
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            ticker_raw = (row.get("ticker") or "").strip()
            tipo = (row.get("tipo") or "DIVIDENDO").strip().upper()
            valor = _parse_float_ou_none(row.get("valor"))

            if not ticker_raw or valor is None or valor <= 0:
                resumo.ignorados += 1
                resumo.erros.append(f"Linha {idx}: ticker ou valor inválido/ausente.")
                continue

            ticker = _normalizar_ticker_b3(ticker_raw)
            data_com = (row.get("data_com") or "").strip() or None
            data_pagamento = (row.get("data_pagamento") or row.get("data") or "").strip() or None
            fonte = (row.get("fonte") or fonte_padrao).strip() or fonte_padrao

            try:
                registrar_provento(
                    conn=conn,
                    ticker=ticker,
                    tipo=tipo,
                    valor=valor,
                    data_com=data_com,
                    data_pagamento=data_pagamento,
                    fonte=fonte,
                    coletado_em=coletado_em,
                )
                resumo.importados += 1
            except Exception as exc:
                resumo.erros.append(f"Linha {idx} ({ticker}): {exc}")

    return resumo


def importar_dados_yfinance(
    conn: sqlite3.Connection,
    tickers: list[str],
    periodo: str = "1y",
    yf_module: Any | None = None,
) -> ImportSummary:
    """Busca cotações históricas e proventos via yfinance com rastreabilidade."""
    resumo = ImportSummary(origem="yfinance")
    if yf_module is None:
        try:
            import yfinance as yf  # type: ignore
            yf_module = yf
        except ImportError as exc:
            resumo.erros.append(f"Biblioteca yfinance não instalada: {exc}")
            return resumo

    coletado_em = _agora_iso()
    for raw_ticker in tickers:
        ticker = _normalizar_ticker_b3(raw_ticker)
        yf_symbol = _ticker_para_yfinance(raw_ticker)
        if not ticker:
            resumo.ignorados += 1
            continue

        ativo_existe = conn.execute(
            "SELECT 1 FROM ativos WHERE ticker = ?",
            (ticker,),
        ).fetchone()
        if ativo_existe is None:
            salvar_ativo_com_log(
                conn,
                ticker=ticker,
                nome=ticker,
                tipo="Acao",
                setor=None,
            )

        
        try:
            tk_obj = yf_module.Ticker(yf_symbol)
            hist = tk_obj.history(period=periodo)
            if hist is not None and not getattr(hist, "empty", True):
                for idx_data, linha in hist.iterrows():
                    data_str = str(getattr(idx_data, "strftime", lambda _fmt: str(idx_data))("%Y-%m-%d"))[:10]
                    fechamento = _parse_float_ou_none(linha.get("Close") if hasattr(linha, "get") else linha["Close"])
                    if fechamento is None:
                        continue
                    registrar_cotacao(
                        conn=conn,
                        ticker=ticker,
                        data_ref=data_str,
                        fechamento=fechamento,
                        abertura=_parse_float_ou_none(linha.get("Open") if hasattr(linha, "get") else None),
                        maxima=_parse_float_ou_none(linha.get("High") if hasattr(linha, "get") else None),
                        minima=_parse_float_ou_none(linha.get("Low") if hasattr(linha, "get") else None),
                        volume=_parse_float_ou_none(linha.get("Volume") if hasattr(linha, "get") else None),
                        fonte="yfinance",
                        coletado_em=coletado_em,
                    )
                    resumo.importados += 1

            dividends = getattr(tk_obj, "dividends", None)
            if dividends is not None and not getattr(dividends, "empty", True):
                for dt_pag, val_div in dividends.items():
                    valor_limpo = _parse_float_ou_none(val_div)
                    if valor_limpo is None or valor_limpo <= 0:
                        continue
                    data_pag = str(getattr(dt_pag, "strftime", lambda _fmt: str(dt_pag))("%Y-%m-%d"))[:10]
                    registrar_provento(
                        conn=conn,
                        ticker=ticker,
                        tipo="DIVIDENDO",
                        valor=valor_limpo,
                        data_pagamento=data_pag,
                        fonte="yfinance",
                        coletado_em=coletado_em,
                    )
                    resumo.importados += 1
        except Exception as exc:
            resumo.erros.append(f"{ticker} ({yf_symbol}): {exc}")

    return resumo