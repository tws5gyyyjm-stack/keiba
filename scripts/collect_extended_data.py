import json
import time
import os
from pathlib import Path

from scraping.config import ScrapingConfig
from scraping.result_page import ResultPageScraper

OUT = Path("extended_data")
OUT.mkdir(exist_ok=True)

SAVED = Path("results/extended")

RACE_IDS = list(dict.fromkeys(
    os.environ.get("RACE_IDS", "").replace(",", " ").split()
))

if not RACE_IDS:
    raise SystemExit("No race IDs specified")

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
    if len(race_id) != 12 or not race_id.isdigit():
        audit.append({
            "race_id": race_id,
            "status": "invalid_id",
        })
        continue

    marker = SAVED / race_id / "complete.json"

    if marker.exists():
        print(f"Skipping completed race: {race_id}")
        continue

    folder = OUT / race_id
    folder.mkdir(exist_ok=True)

    records = []

    try:
        scraper = ResultPageScraper(race_id, config)

        for name, method in METHODS.items():
            try:
                df = getattr(scraper, method)()
                cols = [
                    c for c in df.columns
                    if c != "レースID"
                ]

                valid = bool(
                    cols and not df.empty
                    and df[cols].notna().any().any()
                )

                if valid:
                    df.to_csv(
                        folder / f"{name}.csv",
                        index=False,
                        encoding="utf-8-sig",
                    )

                records.append({
                    "race_id": race_id,
                    "type": name,
                    "status": "ok" if valid else "empty",
                    "rows": len(df),
                })

            except Exception as exc:
                records.append({
                    "race_id": race_id,
                    "type": name,
                    "status": "error",
                    "error": str(exc),
                })

    except Exception as exc:
        records.append({
            "race_id": race_id,
            "status": "error",
            "error": str(exc),
        })

    audit.extend(records)

    (folder / "audit.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if (
        len(records) == len(METHODS)
        and all(x["status"] == "ok" for x in records)
    ):
        (folder / "complete.json").write_text(
            json.dumps({"race_id": race_id}),
            encoding="utf-8",
        )

    time.sleep(5)

(OUT / "audit.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(json.dumps(audit, ensure_ascii=False, indent=2))

if any(x["status"] != "ok" for x in audit):
    raise SystemExit("Some data could not be collected")
