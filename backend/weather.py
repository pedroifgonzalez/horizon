"""Open-Meteo forecasts and weather codes."""

import datetime as dt
from urllib.parse import urlencode, parse_qsl

WEATHER = "https://api.open-meteo.com/v1/forecast?current=temperature_2m,weather_code,apparent_temperature,wind_speed_10m,relative_humidity_2m,is_day&wind_speed_unit=kmh&daily=weather_code,temperature_2m_max,temperature_2m_min&forecast_days=4"


def forecast_url(location):
    """Build the forecast URL from validated latitude, longitude and time zone."""
    base, query = WEATHER.split("?")
    return base + "?" + urlencode(dict(parse_qsl(query)) | location)


def condition(code, daylight=True):
    """Map a weather code and daylight flag to a label and SkyIcon key."""
    if code == 0:
        return "Clear", "sun" if daylight else "moon"
    if code in (1, 2):
        return "Partly cloudy", "partly" if daylight else "cloud"
    if code == 3:
        return "Cloudy", "cloud"
    if code in (45, 48):
        return "Fog", "fog"
    if code in (56, 57, 66, 67):
        return "Freezing rain", "rain"
    if code in (51, 53, 55):
        return "Drizzle", "rain"
    if code in (61, 63, 65, 80, 81, 82):
        return ("Showers" if code >= 80 else "Rain"), "rain"
    if code in (71, 73, 75, 77, 85, 86):
        return "Snow", "snow"
    if code in (95, 96, 99):
        return "Thunderstorms", "storm"
    return "Unavailable", "unknown"


def weather_report(data):
    """Format current conditions and three upcoming days for WeatherCard.

    Daily index zero supplies today's high and low. The remaining entries
    start tomorrow in the selected location's time zone.
    """
    cur, day = data["current"], data["daily"]

    def fmt(value, suffix="°"):
        """Round a measurement and append its unit, using a dash for missing data."""
        return "—" if value is None else str(round(value)) + suffix

    desc, icon = condition(cur["weather_code"], cur["is_day"])
    forecast = []
    for i in range(1, 4):
        date = dt.date.fromisoformat(day["time"][i])
        label, symbol = condition(day["weather_code"][i])
        forecast.append(
            dict(
                date=date.isoformat(),
                name=date.strftime("%A"),
                icon=symbol,
                desc=label,
                high=fmt(day["temperature_2m_max"][i]),
                low=fmt(day["temperature_2m_min"][i]),
            )
        )
    return dict(
        temp=fmt(cur["temperature_2m"], "°C"),
        desc=desc,
        icon=icon,
        feels=fmt(cur["apparent_temperature"], "°C"),
        wind=fmt(cur["wind_speed_10m"], " km/h"),
        humidity=fmt(cur["relative_humidity_2m"], "%"),
        range=fmt(day["temperature_2m_max"][0])
        + " / "
        + fmt(day["temperature_2m_min"][0]),
        days=forecast,
        observed=cur["time"],
    )
