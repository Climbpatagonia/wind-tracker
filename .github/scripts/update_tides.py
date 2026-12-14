#!/usr/bin/env python3
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


TIME_ZONE = "America/Argentina/Ushuaia"
API_URL = "https://marine-api.open-meteo.com/v1/marine"
STATIONS = {
    "rio-grande": {
        "station": "Río Grande",
        "latitude": -53.7877,
        "longitude": -67.7098,
        "heightDatumOffsetM": 4.6,
    },
    "ushuaia": {
        "station": "Ushuaia",
        "latitude": -54.805,
        "longitude": -68.295,
        "modelLatitude": -54.90,
        "modelLongitude": -68.30,
        "heightDatumOffsetM": 0.95,
    }
}


def extract_tide_events(times, heights, height_datum_offset_m=0):
    if len(times) != len(heights):
        raise ValueError("La respuesta de mareas tiene series horarias de distinta longitud")
    if not math.isfinite(height_datum_offset_m):
        raise ValueError("El ajuste de referencia vertical debe ser un número finito")

    candidates = []
    for index in range(1, len(heights) - 1):
        previous, height, following = heights[index - 1:index + 2]
        if previous is None or height is None or following is None:
            continue
        if not all(math.isfinite(value) for value in (previous, height, following)):
            continue

        tide_type = None
        if height >= previous and height >= following and (height > previous or height > following):
            tide_type = "pleamar"
        elif height <= previous and height <= following and (height < previous or height < following):
            tide_type = "bajamar"
        if tide_type is None:
            continue

        event = {
            "moment": datetime.fromisoformat(times[index]),
            "type": tide_type,
            "heightM": height,
        }
        if (
            candidates
            and candidates[-1]["type"] == tide_type
            and event["moment"] - candidates[-1]["moment"] <= timedelta(hours=2)
        ):
            previous_event = candidates[-1]
            previous_event["moment"] += (event["moment"] - previous_event["moment"]) / 2
            previous_event["heightM"] = (
                max(previous_event["heightM"], height)
                if tide_type == "pleamar"
                else min(previous_event["heightM"], height)
            )
        else:
            candidates.append(event)

    days = {}
    for event in candidates:
        moment = event["moment"] + timedelta(seconds=30)
        day = moment.date().isoformat()
        days.setdefault(day, []).append({
            "time": moment.strftime("%H:%M"),
            "type": event["type"],
            "heightM": round(event["heightM"] + height_datum_offset_m, 2),
        })
    return days


def fetch_station(station):
    model_latitude = station.get("modelLatitude", station["latitude"])
    model_longitude = station.get("modelLongitude", station["longitude"])
    params = urlencode({
        "latitude": model_latitude,
        "longitude": model_longitude,
        "hourly": "sea_level_height_msl",
        "timezone": TIME_ZONE,
        "past_days": 1,
        "forecast_days": 10,
    })
    source = f"{API_URL}?{params}"
    request = Request(source, headers={"User-Agent": "WindTrackSur/1.0"})
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(
                f"Open-Meteo para {station['station']} respondió HTTP {response.status}"
            )
        data = json.load(response)

    hourly = data.get("hourly", {})
    times = hourly.get("time")
    heights = hourly.get("sea_level_height_msl")
    if not isinstance(times, list) or not isinstance(heights, list):
        raise RuntimeError(
            f"Open-Meteo no devolvió niveles del mar horarios para {station['station']}"
        )

    days = {
        day: sorted(events, key=lambda event: event["time"])
        for day, events in extract_tide_events(
            times,
            heights,
            station["heightDatumOffsetM"],
        ).items()
        if len(events) >= 3
    }
    today = datetime.now(ZoneInfo(TIME_ZONE)).date().isoformat()
    if today not in days:
        raise RuntimeError(
            f"Open-Meteo no devolvió suficientes datos de mareas para "
            f"{station['station']} el {today}"
        )
    if len(days) < 7:
        raise RuntimeError(
            f"Open-Meteo devolvió menos de siete días de mareas para {station['station']}"
        )

    return {
        "source": source,
        "station": station["station"],
        "latitude": station["latitude"],
        "longitude": station["longitude"],
        "heightDatumOffsetM": station["heightDatumOffsetM"],
        "timeZone": TIME_ZONE,
        "retrievedDate": today,
        "days": days,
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
