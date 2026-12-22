"""Rewrite the numbers in README.md from data/processed/summary.json after a refresh."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]


def n(v) -> str:
    return f"{int(v):,}".replace(",", ".")


def br_date(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def main() -> None:
    sm = json.loads((ROOT / "data" / "processed" / "summary.json").read_text())
    src = sm.get("sources", {})
    ym = src.get("receita_socios", "")
    cgu = src.get("cnep", "")
    mes = f"{MESES[int(ym[5:7]) - 1]} de {ym[:4]}" if ym else "última atualização"
    by = sm["by_source"]
    stats = f"""## O que os dados mostram ({mes})

![dados atualizados](https://img.shields.io/badge/dados%20atualizados-{(cgu or "n/d").replace("-", "--")}-009c3b) Atualização automática todo mês pelo GitHub Actions.

![Funil](docs/figures/01_funil.png)

- **{n(sm['sanctioned_bases'])} empresas** têm sanção registrada: {n(by.get('CEIS', 0))} no CEIS, {n(by.get('CNEP', 0))} no CNEP, {n(by.get('LENIENCIA', 0))} com acordo de leniência
  e {n(by.get('BCB_PAS', 0))} punidas em processo sancionador do Banco Central. {n(sm['sanctioned_in_receita'])} aparecem no cadastro de sócios.
- Elas têm **{n(sm['partners_of_sanctioned'])} sócios** ({n(sm['people_partners'])} pessoas e {n(sm['company_partners'])} empresas).
- **{n(sm['linked_companies'])} empresas sem sanção** compartilham ao menos um sócio ou uma relação de participação com uma
  sancionada. São {str(round(sm['share_linked_pct'], 1)).replace('.', ',')}% das {str(round(sm['total_companies_in_file'] / 1e6, 1)).replace('.', ',')} milhões de empresas com sócios no cadastro.
- **{n(sm['linked_to_2plus'])}** delas tocam 2 ou mais sancionadas, e **{n(sm['linked_to_5plus'])}** tocam 5 ou mais.
- **{n(sm['sanctioned_linked_to_other_sanctioned'])} empresas sancionadas** estão ligadas a outra sancionada pelos sócios.
- **{n(sm['partners_in_3plus_sanctioned'])} pessoas** são sócias de 3 ou mais empresas sancionadas."""
    snap = (f"- Fotografia de {mes}: sanções da CGU de {br_date(cgu)} e quadro de sócios de {ym[5:7]}/{ym[:4]}."
            if cgu and ym else "")
    readme = (ROOT / "README.md").read_text()
    readme = re.sub(r"<!-- stats:start -->.*?<!-- stats:end -->",
                    f"<!-- stats:start -->\n{stats}\n<!-- stats:end -->", readme, flags=re.S)
    if snap:
        readme = re.sub(r"<!-- snapshot:start -->.*?<!-- snapshot:end -->",
                        f"<!-- snapshot:start -->\n{snap}\n<!-- snapshot:end -->", readme, flags=re.S)
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
