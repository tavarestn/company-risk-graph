"""Download the latest public sources into a raw folder.

    python scripts/fetch.py --raw data/raw

- CGU (Portal da Transparência): CEIS, CNEP and leniency agreements, latest daily file.
- Banco Central: administrative sanction proceedings (PAS), OData JSON.
- Receita Federal: partners files Socios0..9 of the latest monthly release (~1 GB zipped).
Writes data/raw/manifest.json with the date of each source, used in the outputs.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crg.sources import CGU, PAS, RECEITA, RECEITA_SHARE, latest_cgu_date  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (company-risk-graph monthly refresh)"}
WEBDAV = "https://arquivos.receitafederal.gov.br/public.php/webdav/Dados/Cadastros/CNPJ/"


def get(url: str, headers: dict | None = None, tries: int = 4, timeout: int = 600) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"retry {i + 1} for {url}: {e}")
            time.sleep(10 * (i + 1))


def unzip(data: bytes, dest: Path) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(dest)
        return z.namelist()


def latest_receita_month() -> str:
    auth = base64.b64encode(f"{RECEITA_SHARE}:".encode()).decode()
    req = urllib.request.Request(WEBDAV, method="PROPFIND",
                                 headers={**UA, "Depth": "1", "Authorization": f"Basic {auth}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        listing = r.read().decode()
    months = re.findall(r"/CNPJ/(\d{4}-\d{2})/", listing)
    return max(months)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--skip-receita", action="store_true", help="only refresh the sanction sources")
    raw = Path(ap.parse_args().raw)
    a = ap.parse_args()
    manifest: dict[str, str] = {}

    for name in ("ceis", "cnep", "acordos-leniencia"):
        ymd = latest_cgu_date(name)
        folder = raw / name
        shutil.rmtree(folder, ignore_errors=True)
        files = unzip(get(CGU.format(name=name, ymd=ymd)), folder)
        manifest[name] = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
        print(name, ymd, files)

    (raw / "pas.json").write_bytes(get(PAS))
    manifest["bcb_pas"] = time.strftime("%Y-%m-%d")

    if not a.skip_receita:
        ym = latest_receita_month()
        auth = base64.b64encode(f"{RECEITA_SHARE}:".encode()).decode()
        csv_dir = raw / "csv"
        shutil.rmtree(csv_dir, ignore_errors=True)
        for i in range(10):
            data = get(RECEITA.format(ym=ym, i=i), headers={"Authorization": f"Basic {auth}"}, timeout=1800)
            print(f"Socios{i}.zip", len(data) // 1_000_000, "MB", unzip(data, csv_dir))
        manifest["receita_socios"] = ym

    (raw / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
