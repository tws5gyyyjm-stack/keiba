import json
import time
from pathlib import Path

from scraping.config import ScrapingConfig
from scraping.result_page import ResultPageScraper

OUT = Path("extended_data")
OUT.mkdir(exist_ok=True)

RACE_IDS = [
    "202306050911",
    "202505021211",
]

METHODS = {
    "race_info": "get_race_info",
    "result": "get_result",
    "corner": "get_corner",
    "lap_time": "get_lap_time",
    "win": "get_win_payoff",
    "show": "get_show_payoff",
    "bracket": "get_bracket_payoff",
    "quinella": "get_quinella_payoff",
    "wide": "get_quinella_place_payoff",
    "exacta": "get_exacta_payoff",
    "trio": "get_trio_payoff",
    "trifecta": "get_trifecta_payoff",
}

audit = []
config = ScrapingConfig()

for race_id in RACE_IDS:
    folder = OUT / race_id
    folder.mkdir(exist_ok=True)

    try:
        scraper = ResultPageScraper(race_id, config)
    except Exception as exc:
        audit.append({
            "race_id": race_id,
            "status": "error",
            "error": str(exc),
        })
        time.sleep(3)
        continue

    for name, method in METHODS.items():
        try:
            df = getattr(scraper, method)()
            df.to_csv(
                folder / f"{name}.csv",
                index=False,
                encoding="utf-8-sig",
            )
            cols = [c for c in df.columns
                    if c != "レースID"]
            valid = bool(
                cols and not df.empty
                and df[cols].notna().any().any()
            )
            audit.append({
                "race_id": race_id,
                "type": name,
                "status": "ok" if valid else "empty",
                "rows": len(df),
            })
        except Exception as exc:
            audit.append({
                "race_id": race_id,
                "type": name,
                "status": "error",
                "error": str(exc),
            })

    time.sleep(3)

(OUT / "audit.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(json.dumps(audit, ensure_ascii=False, indent=2))

if not any(
    x.get("type") == "result"
    and x.get("status") == "ok"
    for x in audit
):
    raise SystemExit("No valid race results collected")
