#!/usr/bin/env python3
import json
import re
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


TIME_ZONE = "America/Argentina/Ushuaia"
STATIONS = {
    "rio-grande": {
        "source": "https://tidesatlas.com/en/argentina/tierra-del-fuego-23/rio-grande",
        "station": "Río Grande",
        "latitude": -53.7877,
        "longitude": -67.7098,
    },
    "ushuaia": {
        "source": "https://tidesatlas.com/en/argentina/tierra-del-fuego/ushuaia",
        "station": "Ushuaia",
        "latitude": -54.805,
        "longitude": -68.295,
    }
}


class TideTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.selected_date = None
        self.rows = []
        self.in_tide_table = False
        self.current_row = None
        self.current_cell = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = set(attributes.get("class", "").split())

        if tag == "a" and {"date-btn", "active"}.issubset(classes):
            match = re.search(r"[?&]date=(\d{4}-\d{2}-\d{2})", attributes.get("href", ""))
            if match:
                self.selected_date = match.group(1)

        if tag == "table" and "tide-table" in classes:
            self.in_tide_table = True
        elif tag == "tr" and self.in_tide_table:
            self.current_row = []
        elif tag == "td" and self.current_row is not None:
            kind = "pleamar" if "tide-high" in classes else "bajamar" if "tide-low" in classes else None
            if kind:
                self.current_cell = {"parts": [], "kind": kind}

    def handle_data(self, data):
        if self.current_cell is not None:
            self.current_cell["parts"].append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.current_cell is not None:
            text = " ".join(self.current_cell["parts"])
            entries = re.findall(
                r"\b(\d{1,2}:\d{2})\s*\(\s*(\d+(?:[.,]\d+)?)\s*m\s*\)",
                text,
                re.IGNORECASE
            )
            for time, height in entries:
                self.current_row.append({
                    "time": time.zfill(5),
                    "type": self.current_cell["kind"],
                    "heightM": float(height.replace(",", "."))
                })
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            if self.current_row:
                self.rows.append(self.current_row)
            self.current_row = None
        elif tag == "table" and self.in_tide_table:
            self.in_tide_table = False


def fetch_station(station):
    request = Request(
        station["source"],
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; WindTrackSur/1.0)",
            "Accept-Language": "es-AR,es;q=0.9"
        }
    )
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(
                f"La fuente de mareas de {station['station']} respondió HTTP {response.status}"
            )
        page = response.read().decode("utf-8")

    parser = TideTableParser()
    parser.feed(page)
    if not parser.selected_date:
        raise RuntimeError(f"No se encontró la fecha activa en la tabla de {station['station']}")

    start_date = datetime.strptime(parser.selected_date, "%Y-%m-%d").date()
    days = {}
    seen_rows = set()
    day_offset = 0
    for events in parser.rows:
        row_signature = tuple((event["time"], event["type"], event["heightM"]) for event in events)
        if row_signature in seen_rows:
            continue
        seen_rows.add(row_signature)
        day = (start_date + timedelta(days=day_offset)).isoformat()
        day_offset += 1
        unique_events = {
            (event["time"], event["type"], event["heightM"]): event
            for event in events
        }
        if len(unique_events) >= 3:
            days[day] = sorted(unique_events.values(), key=lambda event: event["time"])

    today = datetime.now(ZoneInfo(TIME_ZONE)).date().isoformat()
    if today not in days:
        raise RuntimeError(
            f"La tabla de {station['station']} no contiene datos suficientes para {today}"
        )
    if len(days) < 7:
        raise RuntimeError(f"La tabla de {station['station']} contiene menos de siete días de mareas")

    return {
        **station,
        "timeZone": TIME_ZONE,
        "retrievedDate": today,
        "days": days
    }


def main():
    stations = {
        station_id: fetch_station(station)
        for station_id, station in STATIONS.items()
    }
    Path("tides.json").write_text(
        json.dumps({"stations": stations}, ensure_ascii=False, indent=2) + "\n"
    )
    for station in stations.values():
        print(
            f"{station['station']}: se guardaron {len(station['days'])} días; "
            f"hoy: {station['retrievedDate']}"
        )


if __name__ == "__main__":
    main()
