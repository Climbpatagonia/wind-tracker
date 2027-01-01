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

    moments = [datetime.fromisoformat(time) for time in times]
    candidates = []
    index = 1
    while index < len(heights) - 1:
        height = heights[index]
        if height is None or not math.isfinite(height):
            index += 1
            continue

        plateau_end = index
        while plateau_end + 1 < len(heights) and heights[plateau_end + 1] == height:
            plateau_end += 1

        previous = heights[index - 1]
        following = heights[plateau_end + 1] if plateau_end + 1 < len(heights) else None
        if previous is None or following is None or not all(
            math.isfinite(value) for value in (previous, following)
        ):
            index = plateau_end + 1
            continue

        tide_type = None
        if height >= previous and height >= following and (height > previous or height > following):
            tide_type = "pleamar"
        elif height <= previous and height <= following and (height < previous or height < following):
            tide_type = "bajamar"
        if tide_type is not None:
            if plateau_end > index:
                # A flat extremum has no unique parabolic vertex; use its midpoint.
                moment = moments[index] + (moments[plateau_end] - moments[index]) / 2
                extremum_height = height
            else:
                left_hours = (moments[index - 1] - moments[index]).total_seconds() / 3600
                right_hours = (moments[index + 1] - moments[index]).total_seconds() / 3600
                moment = moments[index]
                extremum_height = height
                if left_hours < 0 < right_hours:
                    left_slope = (height - previous) / -left_hours
                    right_slope = (following - height) / right_hours
                    curvature = (right_slope - left_slope) / (right_hours - left_hours)
                    slope = left_slope + curvature * -left_hours
                    if curvature != 0 and math.isfinite(curvature):
                        delta_hours = -slope / (2 * curvature)
                        correct_curvature = (
                            curvature < 0 if tide_type == "pleamar" else curvature > 0
                        )
                        if (
                            correct_curvature
                            and left_hours <= delta_hours <= right_hours
                        ):
                            moment += timedelta(hours=delta_hours)
                            extremum_height = (
                                height
                                + slope * delta_hours
                                + curvature * delta_hours**2
                            )

            candidates.append({
                "moment": moment,
                "type": tide_type,
                "heightM": extremum_height,
            })
        index = plateau_end + 1

    days = {}
    for event in candidates:
        moment = (event["moment"] + timedelta(seconds=30)).replace(second=0, microsecond=0)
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
