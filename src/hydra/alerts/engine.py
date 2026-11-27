
"""
HYDRA - Environmental Alert Engine.

Analyze weather data and generate informational monitoring messages.

This module does not issue official weather warnings.
"""

from math import isfinite
from typing import Any

THUNDERSTORM_CODES = {95, 96, 99}

WIND_SPEED_THRESHOLD = 40.0


def analyze_weather(weather: dict[str, Any]) -> dict[str, str]:
    """Analyze current weather conditions and return a monitoring message."""

    try:
        weather_code = int(weather["weather_code"])
        wind_speed = float(weather["wind_speed"])

    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            "Invalid or missing weather information."
        ) from error

    if not isfinite(wind_speed) or wind_speed < 0:
        raise ValueError(
            "Wind speed must be a valid non-negative number."
        )

    source = str(weather.get("source", "Open-Meteo"))

    # ======================================
    # THUNDERSTORM DETECTION
    # ======================================

    if weather_code in THUNDERSTORM_CODES:
        return {
            "status": "attention",
            "title": "Condição de tempestade detectada",
            "message": (
                "Os dados meteorológicos indicam condições "
                "de tempestade para a localização monitorada. "
                "Consulte os avisos meteorológicos oficiais "
                "para obter informações adicionais."
            ),
            "source": source,
        }

    # ======================================
    # WIND SPEED MONITORING
    # ======================================

    if wind_speed >= WIND_SPEED_THRESHOLD:
        return {
            "status": "attention",
            "title": "Velocidade do vento elevada",
            "message": (
                f"A velocidade atual modelada do vento é "
                f"{wind_speed:.1f} km/h. "
                "Acompanhe as atualizações meteorológicas "
                "e os avisos oficiais."
            ),
            "source": source,
        }

    # ======================================
    # NORMAL MONITORING
    # ======================================

    return {
        "status": "information",
        "title": "Monitoramento meteorológico",
        "message": (
            "Os dados meteorológicos atuais não correspondem "
            "às condições experimentais monitoradas por este "
            "módulo. Isso não significa que condições "
            "meteorológicas severas sejam impossíveis."
        ),
        "source": source,
    }
