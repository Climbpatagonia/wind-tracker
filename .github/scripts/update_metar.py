#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


SOURCE_URL = "https://aviationweather.gov/api/data/metar?ids=SAWH&format=json&hours=2"
OUTPUT_PATH = Path("metar.json")


def main():
    request = Request(
        SOURCE_URL,
        headers={"User-Agent": "WindTrackSur/1.0"}
    )
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"La API METAR respondió HTTP {response.status}")
        reports = json.loads(response.read().decode("utf-8"))

    if not isinstance(reports, list):
        raise RuntimeError("La API METAR devolvió una respuesta con formato inesperado")
    candidates = [
        item for item in reports
        if item.get("icaoId") == "SAWH" and item.get("obsTime") is not None
    ]
    report = max(candidates, key=lambda item: float(item["obsTime"]), default=None)
    if report is None:
        raise RuntimeError("La API no devolvió un METAR válido para SAWH")

    observed_at = datetime.fromtimestamp(float(report["obsTime"]), timezone.utc)
    if (datetime.now(timezone.utc) - observed_at).total_seconds() > 2 * 60 * 60:
        raise RuntimeError("El METAR de SAWH tiene más de dos horas")

    output = {
        "icaoId": "SAWH",
        "obsTime": int(report["obsTime"]),
        "temp": report.get("temp"),
        "wdir": report.get("wdir"),
        "wspd": report.get("wspd"),
        "wgst": report.get("wgst"),
        "rawOb": report.get("rawOb"),
    }
    if output["temp"] is None or output["wspd"] is None:
        raise RuntimeError("El METAR de SAWH no incluye temperatura o viento")

    OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    print(f"Se guardó el METAR SAWH de {observed_at.isoformat()}")


if __name__ == "__main__":
    main()
