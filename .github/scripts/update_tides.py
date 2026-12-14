#!/usr/bin/env python3
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


TIME_ZONE = "America/Argentina/Buenos_Aires"
STATIONS = {
    "rio-grande": {
        "source": "https://tablademareas.com/ar/tierra-del-fuego/rio-grande",
        "station": "Río Grande",
    },
}


class TideTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.current_day = None
        self.current_cell = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = set(attributes.get("class", "").split())

        if tag == "tr":
            match = re.search(r"Day\('(\d{4}-\d{1,2}-\d{1,2})'\)", attributes.get("onclick", ""))
            self.current_day = datetime.strptime(match.group(1), "%Y-%m-%d").date().isoformat() if match else None
            if self.current_day:
                self.days.setdefault(self.current_day, [])

        if self.current_day and tag == "td" and "tabla_mareas_marea" in classes:
            self.current_cell = {"parts": [], "kind": None}
        elif self.current_cell:
            if "tabla_mareas_marea_pleamar" in classes:
                self.current_cell["kind"] = "pleamar"
            elif "tabla_mareas_marea_bajamar" in classes:
                self.current_cell["kind"] = "bajamar"

    def handle_data(self, data):
        if self.current_cell is not None:
            self.current_cell["parts"].append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.current_cell is not None:
            self._finish_cell()
        elif tag == "tr":
            self.current_day = None

    def _finish_cell(self):
        text = " ".join(self.current_cell["parts"])
        time_match = re.search(r"\b(\d{1,2}):(\d{2})\s*(am|pm)\b", text, re.IGNORECASE)
        height_match = re.search(r"\b(\d+(?:[.,]\d+)?)\s*m\b", text, re.IGNORECASE)
        kind = self.current_cell["kind"]

        if self.current_day and time_match and height_match and kind:
            hour = int(time_match.group(1)) % 12
            if time_match.group(3).lower() == "pm":
                hour += 12
            self.days[self.current_day].append({
                "time": f"{hour:02d}:{int(time_match.group(2)):02d}",
                "type": kind,
                "heightM": float(height_match.group(1).replace(",", "."))
            })
        self.current_cell = None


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
    days = {}
    for day, events in parser.days.items():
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
