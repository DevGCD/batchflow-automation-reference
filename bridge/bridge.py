# SAMPLE VALUES – replace with your own; generic ingredient/product names.
import os
"""Synchronize confirmed batch results into existing Excel tracker rows."""
import datetime
import json
import logging
import shutil
import sys
import time
import urllib.parse
from pathlib import Path

import openpyxl
import requests
from openpyxl.styles import Alignment

BASE_DIR = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config.json"
LOG_PATH = BASE_DIR / "bridge.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_PATH), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("bridge")

                                                                           
                                                                            
                                                                           
                                                                             
                                                                      
HOLIDAYS_BY_YEAR = {
    int(year): {datetime.date.fromisoformat(day) for day in days}
    for year, days in json.loads(os.environ.get("BATCHFLOW_HOLIDAYS_JSON", "{}")).items()
}


def _holidays_for_year(year: int) -> set:
    if year not in HOLIDAYS_BY_YEAR:
        raise ValueError(
            f"No tengo la lista de feriados de {year} cargada -- pedile a operator la lista "
            f"y agregala a HOLIDAYS_BY_YEAR en bridge.py (y en batchflow-pdf/app/main.py) antes "
            f"de seguir. Sin esto la fecha de Baching_Record saldria mal en silencio."
        )
    return HOLIDAYS_BY_YEAR[year]


def _prev_business_day(d: datetime.date) -> datetime.date:
    d -= datetime.timedelta(days=1)
    while d.weekday() >= 5 or d in _holidays_for_year(d.year):
        d -= datetime.timedelta(days=1)
    return d


def _next_business_day(d: datetime.date) -> datetime.date:
    d += datetime.timedelta(days=1)
    while d.weekday() >= 5 or d in _holidays_for_year(d.year):
        d += datetime.timedelta(days=1)
    return d


def _to_date(iso_str: str) -> datetime.date:
    return datetime.date.fromisoformat(iso_str[:10])


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["n8n_api_key"] = os.environ.get("N8N_API_KEY", "")
    if not cfg["n8n_api_key"]:
        raise ValueError("Set N8N_API_KEY outside the repository before running")
    return cfg


def n8n_get_rows(cfg: dict, table_id: str, filters: list) -> list:
                                                                              
                                                                              
    filter_json = json.dumps({"type": "and", "filters": filters})
    url = (
        f"{cfg['n8n_api_url']}/api/v1/data-tables/{table_id}/rows"
        f"?filter={urllib.parse.quote(filter_json, safe='')}"
    )
    headers = {"X-N8N-API-KEY": cfg["n8n_api_key"]}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()["data"]


def n8n_update_row(cfg: dict, table_id: str, row_id: int, data: dict) -> None:
    url = f"{cfg['n8n_api_url']}/api/v1/data-tables/{table_id}/rows/update"
    headers = {"X-N8N-API-KEY": cfg["n8n_api_key"]}
    body = {
        "filter": {"type": "and", "filters": [{"columnName": "id", "condition": "eq", "value": row_id}]},
        "data": data,
    }
    resp = requests.patch(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()


def open_tracker_with_retry(cfg: dict):
    tracker_path = Path(cfg["tracker_path"])
    retries = cfg.get("lock_retries", 6)
    wait_s = cfg.get("lock_retry_seconds", 20)
    for attempt in range(1, retries + 1):
        try:
            return openpyxl.load_workbook(tracker_path), tracker_path
        except PermissionError:
            log.warning(
                "Tracker bloqueado (probablemente abierto en Excel), intento %s/%s",
                attempt, retries,
            )
            if attempt < retries:
                time.sleep(wait_s)
    return None, tracker_path


def backup_tracker(cfg: dict, tracker_path: Path) -> None:
                                                                               
                                                                               
                                                                           
                                                                      
    backup_dir = BASE_DIR / cfg.get("backup_dir", "REPLACE_WITH_LOCAL_PATH")
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = backup_dir / f"Tracker_backup_{stamp}.xlsx"
    shutil.copy2(tracker_path, dest)

    onedrive_backup_dir = cfg.get("tracker_backup_dir_onedrive")
    if onedrive_backup_dir:
        try:
            od_dir = Path(onedrive_backup_dir)
            od_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tracker_path, od_dir / f"Tracker_backup_{stamp}.xlsx")
        except OSError:
            log.exception("No pude copiar el respaldo del Tracker a OneDrive, sigo solo con el local")

    keep = cfg.get("backup_keep", 30)
    REPLACE_WITH_LOCAL_PATH = sorted(backup_dir.glob("Tracker_backup_*.xlsx"), key=lambda p: p.stat().st_mtime)
    for old in REPLACE_WITH_LOCAL_PATH[:-keep]:
        old.unlink(missing_ok=True)

    if onedrive_backup_dir:
        try:
            od_dir = Path(onedrive_backup_dir)
            od_REPLACE_WITH_LOCAL_PATH = sorted(od_dir.glob("Tracker_backup_*.xlsx"), key=lambda p: p.stat().st_mtime)
            for old in od_REPLACE_WITH_LOCAL_PATH[:-keep]:
                old.unlink(missing_ok=True)
        except OSError:
            log.exception("No pude rotar los respaldos del Tracker en OneDrive")


def find_batching_row(ws, batch_number: int):
    for row in range(3, ws.max_row + 1):
        if ws.cell(row=row, column=40).value == batch_number:                   
            return row
    return None


def sync_one_batch(cfg: dict, sync_row: dict, ws, batch_number_int: int) -> bool:
    batch_number = sync_row["batch_number"]
    lote_rows = n8n_get_rows(
        cfg, cfg["lote_table_id"],
        [{"columnName": "batch_number", "condition": "eq", "value": batch_number}],
    )
    if not lote_rows:
        log.warning("Batch %s: no encontre la fila en lote_activo_batchflow, salteo", batch_number)
        return False
    lote = lote_rows[0]

    row = find_batching_row(ws, batch_number_int)
    if row is None:
        log.warning("Batch %s: no encontre la fila en el Tracker (columna AN), salteo", batch_number)
        return False

    fecha_cierre = _to_date(lote["fecha_cierre"]) if lote.get("fecha_cierre") else None
    if fecha_cierre is None:
        log.warning("Batch %s: no tiene fecha_cierre, salteo", batch_number)
        return False
    fecha_ingredient_b = _prev_business_day(fecha_cierre)
    fecha_bottling = _next_business_day(fecha_cierre)

    def as_float(v):
        try:
            return float(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None

    abv = as_float(sync_row.get("abv"))
    values = {
        "AO": fecha_cierre,
        "AP": as_float(lote.get("ingredient_a_gal")),
        "AQ": fecha_ingredient_b,
        "AR": as_float(lote.get("initial_proof")),
        "AS": as_float(lote.get("ingredient_b_gal")),
        "AT": fecha_cierre,
        "AU": as_float(lote.get("ingredient_c_lb")),
        "AV": as_float(lote.get("ingredient_d_lb")),
        "AW": as_float(lote.get("ingredient_e_lb")),
        "AX": as_float(sync_row.get("wg_batch")),
        "AZ": as_float(sync_row.get("pg_batch")),
                                                                            
                                                                       
        "BA": abv / 100 if abv is not None else None,
        "BB": as_float(sync_row.get("sg")),
        "BC": as_float(sync_row.get("density")),
        "BD": as_float(sync_row.get("brix")),
        "BE": as_float(sync_row.get("ph")),
        "BG": batch_number_int,
        "BH": fecha_bottling,
        "BI": as_float(sync_row.get("cases")),
    }

    center = Alignment(horizontal="center", vertical="center")
    for col, value in values.items():
        if value is None:
            log.warning("Batch %s: campo %s vacio, dejo la celda sin tocar", batch_number, col)
            continue
        cell = ws[f"{col}{row}"]
        cell.value = value
        cell.alignment = center
        if col == "BA":
                                                                            
                                       
            cell.number_format = "0.00%"

    log.info("Batch %s: escrito en fila %s del Tracker", batch_number, row)
    return True


def save_tracker_with_retry(cfg: dict, wb, tracker_path: Path) -> bool:
    retries = cfg.get("lock_retries", 6)
    wait_s = cfg.get("lock_retry_seconds", 20)
    for attempt in range(1, retries + 1):
        try:
            wb.save(tracker_path)
            return True
        except PermissionError:
            log.warning(
                "Tracker bloqueado al guardar (probablemente abierto en Excel), intento %s/%s",
                attempt, retries,
            )
            if attempt < retries:
                time.sleep(wait_s)
    return False


def main() -> None:
    cfg = load_config()
    pending = n8n_get_rows(
        cfg, cfg["sync_table_id"],
        [{"columnName": "sincronizado", "condition": "eq", "value": "no"}],
    )
    if not pending:
        log.info("Nada pendiente de sincronizar en el Tracker")
        return

                                                                            
                                                                            
                                                                            
                                                                         
                                                                           
                                                      
    latest_by_batch = {}
    for row in pending:
        b = row["batch_number"]
        if b not in latest_by_batch or row["id"] > latest_by_batch[b]["id"]:
            latest_by_batch[b] = row
    latest_ids = {row["id"] for row in latest_by_batch.values()}
    stale_duplicates = [row for row in pending if row["id"] not in latest_ids]
    if stale_duplicates:
        log.info("%s fila(s) de sync duplicada(s), se marcan sincronizadas sin reescribir: %s",
                  len(stale_duplicates), [(r["batch_number"], r["id"]) for r in stale_duplicates])
        for row in stale_duplicates:
            n8n_update_row(cfg, cfg["sync_table_id"], row["id"], {"sincronizado": "si"})
    pending = list(latest_by_batch.values())

    log.info("%s batch(es) pendiente(s) de sincronizar: %s", len(pending), [r["batch_number"] for r in pending])

    wb, tracker_path = open_tracker_with_retry(cfg)
    if wb is None:
        log.error("No pude abrir el Tracker despues de reintentar, dejo todo pendiente para la proxima corrida")
        return

    backup_tracker(cfg, tracker_path)
    ws = wb["Tracker"]

    written_rows = []
    for sync_row in pending:
        try:
            batch_number_int = int(sync_row["batch_number"])
        except (TypeError, ValueError):
            log.warning("sync_tracker_batchflow fila %s: batch_number '%s' no es numerico, salteo",
                        sync_row["id"], sync_row.get("batch_number"))
            continue

        try:
            if sync_one_batch(cfg, sync_row, ws, batch_number_int):
                written_rows.append(sync_row)
        except ValueError as e:
            log.error("Batch %s: %s -- salteo, queda pendiente para la proxima corrida",
                       sync_row["batch_number"], e)
            continue

    if not written_rows:
        log.info("Nada se pudo escribir en esta corrida (ver advertencias arriba)")
        return

                                                                              
                                                                               
                                                                           
                                                                               
    if not save_tracker_with_retry(cfg, wb, tracker_path):
        log.error("No pude guardar el Tracker despues de reintentar, dejo todo pendiente para la proxima corrida")
        return

    log.info("Tracker guardado")
    for sync_row in written_rows:
        n8n_update_row(cfg, cfg["sync_table_id"], sync_row["id"], {"sincronizado": "si"})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Fallo inesperado en bridge.py")
        raise
