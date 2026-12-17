import os
"""Export a private operational backup. Outputs can contain sensitive data and must not be published."""
import datetime
import json
import logging
import sys
import urllib.parse
from pathlib import Path

import requests

BASE_DIR = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config.json"
LOG_PATH = BASE_DIR / "backup_n8n.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_PATH), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("backup_n8n")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["n8n_api_key"] = os.environ.get("N8N_API_KEY", "")
    if not cfg["n8n_api_key"]:
        raise ValueError("Set N8N_API_KEY outside the repository before running")
    return cfg


def fetch_workflow(cfg: dict) -> dict:
    url = f"{cfg['n8n_api_url']}/api/v1/workflows/{cfg['workflow_id']}"
    headers = {"X-N8N-API-KEY": cfg["n8n_api_key"]}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_all_rows(cfg: dict, table_id: str) -> list:
                                                                          
                                                                     
                                                 
    filter_json = json.dumps({"type": "and", "filters": []})
    url = (
        f"{cfg['n8n_api_url']}/api/v1/data-tables/{table_id}/rows"
        f"?filter={urllib.parse.quote(filter_json, safe='')}"
    )
    headers = {"X-N8N-API-KEY": cfg["n8n_api_key"]}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()["data"]


def prune_old_REPLACE_WITH_LOCAL_PATH(backup_dir: Path, keep: int) -> None:
    REPLACE_WITH_LOCAL_PATH = sorted(backup_dir.glob("batchflow_backup_*.json"), key=lambda p: p.stat().st_mtime)
    for old in REPLACE_WITH_LOCAL_PATH[:-keep]:
        old.unlink(missing_ok=True)
        log.info("Backup viejo borrado: %s", old.name)


def main() -> None:
    cfg = load_config()
    backup_dir = Path(cfg["n8n_backup_dir"])
    backup_dir.mkdir(parents=True, exist_ok=True)

    log.info("Exportando workflow %s", cfg["workflow_id"])
    workflow = fetch_workflow(cfg)

    data_tables = {}
    for name, table_id in cfg["data_table_ids"].items():
        rows = fetch_all_rows(cfg, table_id)
        data_tables[name] = {"id": table_id, "rows": rows}
        log.info("Tabla %s: %s filas", name, len(rows))

    bundle = {
        "backup_timestamp": datetime.datetime.now().isoformat(),
        "workflow": workflow,
        "data_tables": data_tables,
    }

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = backup_dir / f"batchflow_backup_{stamp}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, indent=2)

    size_kb = out_path.stat().st_size / 1024
    log.info("Backup guardado: %s (%.1f KB)", out_path.name, size_kb)

    prune_old_REPLACE_WITH_LOCAL_PATH(backup_dir, cfg.get("n8n_backup_keep", 30))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Fallo inesperado en backup_n8n.py")
        raise
