"""Build P1 features from cutoff-aligned daily observations."""
from datetime import date, timedelta
from math import isfinite, nan
from statistics import mean

SENSORS = ("steps", "heart_rate", "sleep_minutes")


def feature_names(sensors):
    return [f"{sensor}_{stat}" for sensor in sensors
            for stat in ("value", "delta", "observed_days", "missing", "days_since")]


FEATURES = feature_names(SENSORS)


def daily_index(rows):
    index = {}
    for row in rows:
        user = row["user_id"]
        day = date.fromisoformat(row["day"])
        if not user or (user, day) in index:
            raise ValueError("Expected one row per non-empty user_id and day")
        values = {}
        for sensor in SENSORS:
            raw = row[sensor]
            if raw not in (None, ""):
                value = float(raw)
                if not isfinite(value) or value < 0:
                    raise ValueError(f"Invalid {sensor} on {day}")
                values[sensor] = value
        index[user, day] = values
    return index


def features(index, user, day, sensors=SENSORS):
    """day is the local prediction date; rows already respect its cutoff."""
    result = []
    for sensor in sensors:
        # A snapshot begins six midnights ago. Even the oldest row must
        # contain a complete previous day / previous night.
        observed = {}
        for lag in range(6):
            value = index.get((user, day - timedelta(days=lag)), {}).get(sensor)
            if value is not None:
                observed[lag] = value
        current = observed.get(0, nan)
        history = [v for lag, v in observed.items() if lag]
        result.extend((current, current - mean(history) if history else nan,
                       len(observed), int(0 not in observed), min(observed, default=nan)))
    return result
