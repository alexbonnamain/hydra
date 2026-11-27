
"""HYDRA - Environmental Intelligence Platform.

Integrated weather dashboard for Rio Grande do Sul, Brazil.

Current operational data:
    Open-Meteo modeled weather data for Porto Alegre.

Planned integrations:
    Statewide meteorological monitoring, hydrological stations,
    official warnings, flood intelligence, AI and notifications.

This application does not issue official emergency alerts.
"""

import base64
import math
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

import altair as alt
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from hydra.alerts.engine import analyze_weather
from hydra.ingestion.extractor import extract_data

# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent
BACKGROUND_FILE = ROOT / "assets" / "images" / "sky-background.png"

INMET_URL = "https://avisos.inmet.gov.br/"
DEFENSE_CIVIL_URL = "https://www.defesacivil.rs.gov.br/"
SGB_URL = "https://sace.sgb.gov.br/"

WEEKDAYS = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")

WEATHER_CODES = {
    0: ("Céu limpo", "☀️"),
    1: ("Predominantemente limpo", "🌤️"),
    2: ("Parcialmente nublado", "⛅"),
    3: ("Nublado", "☁️"),
    45: ("Neblina", "🌫️"),
    48: ("Neblina com geada", "🌫️"),
    51: ("Garoa leve", "🌦️"),
    53: ("Garoa moderada", "🌦️"),
    55: ("Garoa intensa", "🌧️"),
    56: ("Garoa congelante", "🌧️"),
    57: ("Garoa congelante intensa", "🌧️"),
    61: ("Chuva leve", "🌧️"),
    63: ("Chuva moderada", "🌧️"),
    65: ("Chuva forte", "🌧️"),
    66: ("Chuva congelante", "🌧️"),
    67: ("Chuva congelante intensa", "🌧️"),
    71: ("Neve leve", "🌨️"),
    73: ("Neve moderada", "🌨️"),
    75: ("Neve intensa", "❄️"),
    77: ("Grãos de neve", "🌨️"),
    80: ("Pancadas leves", "🌦️"),
    81: ("Pancadas moderadas", "🌧️"),
    82: ("Pancadas intensas", "⛈️"),
    85: ("Pancadas de neve", "🌨️"),
    86: ("Neve intensa em pancadas", "❄️"),
    95: ("Trovoada", "⛈️"),
    96: ("Trovoada com granizo", "⛈️"),
    99: ("Trovoada intensa com granizo", "⛈️"),
}

REFERENCE_CITIES = (
    ("Porto Alegre", -30.0346, -51.2177),
    ("Caxias do Sul", -29.1678, -51.1794),
    ("Santa Maria", -29.6868, -53.8149),
    ("Pelotas", -31.7654, -52.3376),
    ("Passo Fundo", -28.2612, -52.4083),
    ("Uruguaiana", -29.7614, -57.0853),
)


st.set_page_config(
    page_title="HYDRA | Inteligência Ambiental",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DATA HELPERS
# ============================================================

def safe_number(value: Any) -> float | None:
    """Return a finite number or None for missing measurements."""
    if value is None or isinstance(value, bool):
        return None

    try:
        result = float(value)
    except (TypeError, ValueError):
        return None

    return result if math.isfinite(result) else None


def format_number(
    value: Any,
    unit: str = "",
    digits: int = 1,
) -> str:
    """Format numerical values for Brazilian Portuguese."""
    result = safe_number(value)

    if result is None:
        return "Indisponível"

    return f"{result:.{digits}f}".replace(".", ",") + unit


def weather_description(value: Any) -> tuple[str, str]:
    """Return the Portuguese description and icon for a WMO code."""
    result = safe_number(value)

    if result is None or not result.is_integer():
        return "Condição indisponível", "🌥️"

    return WEATHER_CODES.get(
        int(result),
        ("Condição desconhecida", "🌥️"),
    )


def parse_date(value: Any) -> datetime | None:
    """Parse an ISO date without raising for invalid values."""
    try:
        return datetime.strptime(str(value), "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def format_date(value: Any) -> str:
    """Return a short Brazilian Portuguese date label."""
    date = parse_date(value)

    if date is None:
        return "Data indisponível"

    return f"{WEEKDAYS[date.weekday()]} {date:%d/%m}"


def valid_forecast(value: Any) -> list[dict[str, Any]]:
    """Keep valid daily records without inventing missing values."""
    if not isinstance(value, list):
        return []

    return [
        item
        for item in value
        if isinstance(item, dict)
        and parse_date(item.get("date")) is not None
    ]


def forecast_data_frame(
    forecast: list[dict[str, Any]],
) -> pd.DataFrame:
    """Build a seven-day dataset for visualizations."""
    rows = []

    for day in forecast[:7]:
        rows.append(
            {
                "Dia": format_date(day.get("date")),
                "Precipitação (mm)": safe_number(
                    day.get("precipitation")
                ),
                "Probabilidade (%)": safe_number(
                    day.get("rain_probability")
                ),
                "Vento (km/h)": safe_number(
                    day.get("wind_speed_max")
                ),
                "Rajadas (km/h)": safe_number(
                    day.get("wind_gusts_max")
                ),
            }
        )

    return pd.DataFrame(rows)


@st.cache_data(ttl=900, show_spinner=False)
def load_weather() -> dict[str, Any]:
    """Fetch current weather and daily forecast data."""
    return extract_data()


# ============================================================
# REUSABLE COMPONENTS
# ============================================================

def section(
    identifier: str,
    title: str,
    description: str,
) -> None:
    """Render a section with an anchor for sidebar navigation."""
    st.html(
        f'<div id="{escape(identifier)}" class="hydra-section">'
        f"<h2>{escape(title)}</h2>"
        f"<p>{escape(description)}</p>"
        "</div>"
    )


def metric_card(
    title: str,
    value: str,
    icon: str,
) -> None:
    """Render a weather measurement card."""
    st.html(
        '<div class="hydra-metric">'
        f'<div class="hydra-metric-icon">{icon}</div>'
        f'<div class="hydra-metric-title">{escape(title)}</div>'
        f'<div class="hydra-metric-value">{escape(value)}</div>'
        "</div>"
    )


def forecast_card(day: dict[str, Any]) -> None:
    """Render a single daily forecast card."""
    condition, icon = weather_description(
        day.get("weather_code")
    )

    maximum = format_number(
        day.get("temperature_max"),
        "°",
    )

    minimum = format_number(
        day.get("temperature_min"),
        "°",
    )

    rainfall = format_number(
        day.get("precipitation"),
        " mm",
    )

    probability = format_number(
        day.get("rain_probability"),
        "%",
        0,
    )

    gusts = format_number(
        day.get("wind_gusts_max"),
        " km/h",
    )

    st.html(
        '<div class="hydra-forecast">'
        f'<div class="forecast-date">{escape(format_date(day.get("date")))}</div>'
        f'<div class="forecast-icon">{icon}</div>'
        f'<div class="forecast-condition">{escape(condition)}</div>'
        f'<div class="forecast-temp">{escape(maximum)}'
        f'<span> / {escape(minimum)}</span></div>'
        f'<div class="forecast-detail">Chuva: {escape(probability)}</div>'
        f'<div class="forecast-detail">Volume: {escape(rainfall)}</div>'
        f'<div class="forecast-detail">Rajadas: {escape(gusts)}</div>'
        "</div>"
    )


def status_card(
    title: str,
    status: str,
    description: str,
    connected: bool = False,
) -> None:
    """Render the integration status of a data provider."""
    status_class = (
        "status-connected"
        if connected
        else "status-pending"
    )

    st.html(
        '<div class="hydra-source">'
        f"<strong>{escape(title)}</strong>"
        f'<div class="{status_class}">{escape(status)}</div>'
        f"<p>{escape(description)}</p>"
        "</div>"
    )


# ============================================================
# GEOGRAPHIC MONITORING
# ============================================================

def create_map() -> folium.Map:
    """Show geographical reference cities in Rio Grande do Sul."""
    result = folium.Map(
        location=[-30.0, -53.4],
        zoom_start=7,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    result.fit_bounds(
        [[-33.8, -57.8], [-27.0, -49.3]],
        padding=(15, 15),
    )

    for city, latitude, longitude in REFERENCE_CITIES:
        connected = city == "Porto Alegre"

        color = (
            "#20B5E4"
            if connected
            else "#71899D"
        )

        description = (
            "Consulta meteorológica configurada"
            if connected
            else "Cidade de referência sem consulta conectada"
        )

        folium.CircleMarker(
            location=[latitude, longitude],
            radius=9 if connected else 6,
            color=color,
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.88,
            tooltip=city,
            popup=folium.Popup(
                f"<strong>{escape(city)}</strong>"
                f"<p>{escape(description)}</p>",
                max_width=260,
            ),
        ).add_to(result)

    return result


# ============================================================
# WEATHER CHARTS
# ============================================================

def rainfall_chart(
    chart_data: pd.DataFrame,
) -> alt.Chart:
    """Create the seven-day precipitation chart."""
    days = chart_data["Dia"].tolist()

    return (
        alt.Chart(chart_data)
        .mark_bar(
            color="#7ED6F5",
            cornerRadiusTopLeft=5,
            cornerRadiusTopRight=5,
        )
        .encode(
            x=alt.X(
                "Dia:N",
                sort=days,
                title=None,
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y(
                "Precipitação (mm):Q",
                title="Precipitação (mm)",
            ),
            tooltip=[
                "Dia:N",
                alt.Tooltip(
                    "Precipitação (mm):Q",
                    format=".1f",
                ),
            ],
        )
        .properties(height=295)
    )


def wind_chart(
    chart_data: pd.DataFrame,
) -> alt.Chart:
    """Create the seven-day wind and gust forecast chart."""
    days = chart_data["Dia"].tolist()

    long_data = chart_data.melt(
        id_vars="Dia",
        value_vars=[
            "Vento (km/h)",
            "Rajadas (km/h)",
        ],
        var_name="Indicador",
        value_name="Velocidade",
    )

    return (
        alt.Chart(long_data)
        .mark_line(
            point=True,
            strokeWidth=3,
        )
        .encode(
            x=alt.X(
                "Dia:N",
                sort=days,
                title=None,
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y(
                "Velocidade:Q",
                title="Velocidade (km/h)",
            ),
            color=alt.Color(
                "Indicador:N",
                scale=alt.Scale(
                    domain=[
                        "Vento (km/h)",
                        "Rajadas (km/h)",
                    ],
                    range=[
                        "#70C9F6",
                        "#FFC479",
                    ],
                ),
            ),
            tooltip=[
                "Dia:N",
                "Indicador:N",
                alt.Tooltip(
                    "Velocidade:Q",
                    format=".1f",
                ),
            ],
        )
        .properties(height=295)
    )


# ============================================================
# DESIGN SYSTEM
# ============================================================

background = "linear-gradient(125deg,#123C5D,#1E5276)"

if BACKGROUND_FILE.is_file():
    encoded_background = base64.b64encode(
        BACKGROUND_FILE.read_bytes()
    ).decode("ascii")

    background = (
        "linear-gradient("
        "125deg,"
        "rgba(12,43,67,.93),"
        "rgba(21,67,96,.94)"
        "),"
        f"url('data:image/png;base64,{encoded_background}')"
    )

STYLES = r"""
<style>

:root {
    color-scheme: dark;
}

.stApp {
    background-image: HYDRA_BACKGROUND;
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: #F5FAFF;
}

[data-testid="stHeader"] {
    background: rgba(11,39,62,.83);
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: rgba(12,42,66,.98);
    border-right: 1px solid rgba(194,230,246,.18);
}

[data-testid="stSidebar"] * {
    color: #F0F8FF;
}

[data-testid="stCaptionContainer"] p {
    color: #D1E4F0 !important;
}

/* Main layout */

.block-container {
    max-width: 1480px;
    padding: 1.8rem 2rem 3rem;
}

/* Branding */

.hydra-brand {
    font-size: 2rem;
    font-weight: 850;
    letter-spacing: -.045em;
    color: #FFFFFF;
}

.hydra-kicker {
    font-size: .73rem;
    letter-spacing: .15em;
    font-weight: 800;
    color: #A8E7F6;
}

/* Navigation */

.hydra-nav a {
    display: block;
    padding: 9px 12px;
    margin: 5px 0;
    border-radius: 10px;
    text-decoration: none;
    color: #E8F7FF !important;
    font-size: .87rem;
    font-weight: 600;
}

.hydra-nav a:hover {
    background: rgba(85,184,217,.18);
}

/* Hero */

.hydra-hero {
    background: linear-gradient(
        120deg,
        rgba(29,94,130,.97),
        rgba(18,58,88,.98)
    );

    border: 1px solid rgba(200,233,248,.24);
    border-radius: 24px;
    padding: 30px 34px;
    box-shadow: 0 16px 32px rgba(2,20,38,.18);
}

.hydra-hero h1 {
    font-size: clamp(2rem,3.4vw,3rem);
    margin: 10px 0 5px;
    color: white;
}

.hydra-location {
    color: #D7EAF7;
    font-size: .95rem;
}

.hydra-reading {
    display: flex;
    align-items: center;
    gap: 23px;
    flex-wrap: wrap;
    margin: 20px 0 15px;
}

.hydra-temperature {
    font-size: clamp(3rem,5vw,4.6rem);
    font-weight: 850;
    letter-spacing: -.05em;
}

.hydra-weather-icon {
    font-size: 3.2rem;
}

.hydra-weather-condition {
    font-size: 1rem;
    font-weight: 700;
    color: #EAF7FF;
}

.hydra-meta {
    font-size: .80rem;
    color: #D5E5F1;
}

/* Section headings */

.hydra-section {
    margin: 33px 0 15px;
    scroll-margin-top: 90px;
}

.hydra-section h2 {
    color: #FFFFFF;
    font-size: 1.35rem;
    font-weight: 820;
    margin: 0 0 5px;
}

.hydra-section p {
    color: #D3E7F3;
    font-size: .88rem;
    margin: 0;
}

/* Cards */

.hydra-metric,
.hydra-forecast,
.hydra-panel,
.hydra-source {
    background: rgba(17,54,82,.97);
    border: 1px solid rgba(194,232,249,.20);
    border-radius: 17px;
    box-shadow: 0 9px 25px rgba(3,23,42,.11);
}

/* Metrics */

.hydra-metric {
    min-height: 132px;
    padding: 19px;
}

.hydra-metric-icon {
    font-size: 1.5rem;
}

.hydra-metric-title {
    color: #D7E8F4;
    font-size: .85rem;
    margin-top: 6px;
}

.hydra-metric-value {
    color: white;
    font-size: clamp(1.3rem,2vw,1.85rem);
    font-weight: 850;
    margin-top: 7px;
    overflow-wrap: anywhere;
}

/* Forecast cards */

.hydra-forecast {
    padding: 17px 12px;
    min-height: 235px;
    text-align: center;
}

.forecast-date {
    color: #EDF8FF;
    font-size: .85rem;
    font-weight: 800;
}

.forecast-icon {
    font-size: 2.15rem;
    margin: 11px 0 7px;
}

.forecast-condition {
    color: #D8EAF5;
    font-size: .79rem;
    line-height: 1.4;
    min-height: 39px;
}

.forecast-temp {
    color: #FFFFFF;
    font-size: 1.15rem;
    font-weight: 850;
    margin: 10px 0;
}

.forecast-temp span {
    color: #C1D8E6;
    font-weight: 600;
}

.forecast-detail {
    color: #AEE7F8;
    font-size: .78rem;
    margin-top: 5px;
}

/* Panels */

.hydra-panel {
    padding: 21px;
}

.hydra-panel strong {
    color: white;
    font-size: 1rem;
}

.hydra-panel p {
    color: #D9E9F5;
    font-size: .88rem;
    line-height: 1.6;
    margin: 10px 0 0;
}

/* Data source cards */

.hydra-source {
    padding: 19px;
    min-height: 125px;
}

.hydra-source strong {
    color: #FFFFFF;
    font-size: .98rem;
}

.hydra-source p {
    color: #D5E8F4;
    font-size: .82rem;
    line-height: 1.5;
    margin-top: 9px;
}

.status-connected {
    color: #9BEACA;
    font-size: .78rem;
    font-weight: 800;
    margin-top: 8px;
}

.status-pending {
    color: #FFD38C;
    font-size: .78rem;
    font-weight: 800;
    margin-top: 8px;
}

/* Streamlit containers */

[data-testid="stVerticalBlockBorderWrapper"] > div {
    background: rgba(17,54,82,.95) !important;
    border-color: rgba(194,232,249,.21) !important;
    border-radius: 16px !important;
}

.stApp hr {
    border-color: rgba(194,232,249,.20);
}

.stButton button,
.stLinkButton a {
    border-radius: 10px;
    font-weight: 750;
}

/* Responsive layout */

@media(max-width:720px) {
    .block-container {
        padding: 1rem .8rem 2rem;
    }

    .hydra-hero {
        padding: 22px;
    }

    .hydra-forecast {
        padding: 15px 8px;
    }
}

/* Accessibility */

@media(prefers-reduced-motion:reduce) {
    * {
        animation: none !important;
        transition: none !important;
    }
}

</style>
"""

st.html(
    STYLES.replace(
        "HYDRA_BACKGROUND",
        background,
    )
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.html(
        '<div class="hydra-brand">🌦️ HYDRA</div>'
        '<div class="hydra-kicker">'
        'ENVIRONMENTAL INTELLIGENCE'
        "</div>"
    )

    st.divider()

    st.markdown("**Abrangência do projeto**")
    st.write("Rio Grande do Sul · Brasil")
    st.caption("Consulta atual: Porto Alegre")

    st.divider()

    st.markdown("**Navegação**")

    st.html(
        '<nav class="hydra-nav">'
        '<a href="#visao-geral">⌂ Visão geral</a>'
        '<a href="#mapa-estadual">⌖ Mapa estadual</a>'
        '<a href="#previsao">☁ Previsão meteorológica</a>'
        '<a href="#analises">◫ Chuva e vento</a>'
        '<a href="#alertas">⚠ Central de alertas</a>'
        '<a href="#hidrologia">≈ Hidrologia</a>'
        '<a href="#inteligencia">✧ HYDRA AI</a>'
        '<a href="#fontes">◈ Fontes de dados</a>'
        "</nav>"
    )

    st.divider()

    if st.button(
        "↻ Atualizar dados",
        use_container_width=True,
    ):
        load_weather.clear()
        st.rerun()

    st.caption(
        "Plataforma experimental. "
        "Não substitui avisos oficiais."
    )


# ============================================================
# LOAD WEATHER DATA
# ============================================================

try:
    with st.spinner("Consultando dados meteorológicos..."):
        weather = load_weather()

except (
    RuntimeError,
    ValueError,
    TypeError,
    KeyError,
    OSError,
) as error:
    st.error(
        "Não foi possível carregar os dados meteorológicos."
    )
    st.caption(str(error))
    st.stop()

if not isinstance(weather, dict):
    st.error(
        "A resposta meteorológica possui formato inválido."
    )
    st.stop()

forecast = valid_forecast(
    weather.get("forecast")
)

condition, current_icon = weather_description(
    weather.get("weather_code")
)

city = escape(
    str(weather.get("city") or "Porto Alegre")
)

state = escape(
    str(weather.get("state") or "Rio Grande do Sul")
)

timestamp = escape(
    str(weather.get("timestamp") or "Indisponível")
)


# ============================================================
# 01 - ENVIRONMENTAL OVERVIEW
# ============================================================

st.html('<div id="visao-geral"></div>')

st.html(
    '<div class="hydra-hero">'
    '<div class="hydra-kicker">'
    "INTELIGÊNCIA METEOROLÓGICA · DADOS MODELADOS"
    "</div>"
    f"<h1>{city}</h1>"
    f'<div class="hydra-location">{state} · Brasil</div>'
    '<div class="hydra-reading">'
    '<div class="hydra-temperature">'
    f'{escape(format_number(weather.get("temperature"), " °C"))}'
    "</div>"
    f'<div class="hydra-weather-icon">{current_icon}</div>'
    '<div class="hydra-weather-condition">'
    f"{escape(condition)}"
    "</div>"
    "</div>"
    '<div class="hydra-meta">'
    f"Fonte: Open-Meteo · Horário do modelo: {timestamp}"
    "</div>"
    "</div>"
)

section(
    "condicoes",
    "Condições meteorológicas",
    "Indicadores da localização atualmente configurada.",
)

metrics = (
    (
        "Temperatura",
        format_number(weather.get("temperature"), " °C"),
        "🌡️",
    ),
    (
        "Sensação térmica",
        format_number(weather.get("apparent_temperature"), " °C"),
        "🌤️",
    ),
    (
        "Umidade relativa",
        format_number(weather.get("humidity"), "%", 0),
        "💧",
    ),
    (
        "Velocidade do vento",
        format_number(weather.get("wind_speed"), " km/h"),
        "🌬️",
    ),
    (
        "Rajadas atuais",
        format_number(weather.get("wind_gusts"), " km/h"),
        "💨",
    ),
    (
        "Precipitação atual",
        format_number(weather.get("precipitation"), " mm"),
        "🌧️",
    ),
)

for start in range(0, len(metrics), 3):
    columns = st.columns(3)

    for column, (title, value, icon) in zip(
        columns,
        metrics[start:start + 3],
        strict=True,
    ):
        with column:
            metric_card(
                title,
                value,
                icon,
            )


# ============================================================
# 02 - STATEWIDE GEOGRAPHIC MAP
# ============================================================

section(
    "mapa-estadual",
    "Mapa ambiental do Rio Grande do Sul",
    "Visão geográfica inicial para expansão estadual.",
)

st.html(
    '<div class="hydra-panel">'
    "<strong>Monitoramento geográfico experimental</strong>"
    "<p>"
    "O mapa apresenta municípios de referência. "
    "Somente Porto Alegre possui consulta meteorológica "
    "configurada nesta versão. "
    "Os demais pontos não representam sensores ou alertas oficiais."
    "</p>"
    "</div>"
)

st_folium(
    create_map(),
    height=490,
    use_container_width=True,
    returned_objects=[],
    key="hydra_integrated_map",
)

st.caption(
    "Mapa base: © OpenStreetMap contributors. "
    "Camadas oficiais de risco ainda não integradas."
)


# ============================================================
# 03 - DAILY FORECAST
# ============================================================

section(
    "previsao",
    "Previsão meteorológica",
    "Até 16 dias de previsão modelada para Porto Alegre.",
)

if not forecast:
    st.info("Previsão diária indisponível.")

else:
    for start in range(0, min(len(forecast), 8), 4):
        columns = st.columns(4)

        for column, day in zip(
            columns,
            forecast[start:start + 4],
            strict=False,
        ):
            with column:
                forecast_card(day)

    if len(forecast) > 8:
        with st.expander("Consultar os demais dias da previsão"):
            for start in range(8, len(forecast), 4):
                columns = st.columns(4)

                for column, day in zip(
                    columns,
                    forecast[start:start + 4],
                    strict=False,
                ):
                    with column:
                        forecast_card(day)


# ============================================================
# 04 - WEATHER ANALYTICS
# ============================================================

section(
    "analises",
    "Análises meteorológicas",
    "Precipitação e vento previstos nos próximos sete dias.",
)

chart_data = forecast_data_frame(forecast)

if chart_data.empty:
    st.info("Dados insuficientes para gerar os gráficos.")

else:
    st.markdown("**Precipitação diária prevista**")

    if chart_data["Precipitação (mm)"].notna().any():
        st.altair_chart(
            rainfall_chart(chart_data),
            width="stretch",
        )
    else:
        st.info("Precipitação prevista indisponível.")

    st.markdown("**Velocidade do vento e rajadas**")

    wind_fields = [
        "Vento (km/h)",
        "Rajadas (km/h)",
    ]

    if chart_data[wind_fields].notna().any().any():
        st.altair_chart(
            wind_chart(chart_data),
            width="stretch",
        )
    else:
        st.info("Dados de vento indisponíveis.")

    st.caption(
        "Valores previstos estão sujeitos a alterações. "
        "Não são medições diretas das estações."
    )


# ============================================================
# 05 - EXPERIMENTAL MONITORING CENTER
# ============================================================

section(
    "alertas",
    "Central de monitoramento",
    "Análise experimental das condições meteorológicas.",
)

wind_speed = safe_number(weather.get("wind_speed"))
weather_code = safe_number(weather.get("weather_code"))

if (
    wind_speed is None
    or weather_code is None
    or not weather_code.is_integer()
):
    alert = {
        "status": "information",
        "title": "Dados insuficientes",
        "message": (
            "Não há informações suficientes "
            "para executar a análise experimental."
        ),
        "source": "HYDRA",
    }

else:
    try:
        alert = analyze_weather(weather)

    except (
        KeyError,
        ValueError,
        TypeError,
        RuntimeError,
    ):
        alert = {
            "status": "information",
            "title": "Análise indisponível",
            "message": (
                "Não foi possível concluir a análise "
                "meteorológica experimental."
            ),
            "source": "HYDRA",
        }

alert_icon = (
    "⚠️"
    if alert.get("status") == "attention"
    else "ℹ️"
)

st.html(
    '<div class="hydra-panel">'
    "<strong>"
    f'{alert_icon} {escape(str(alert.get("title", "Monitoramento")))}'
    "</strong>"
    "<p>"
    f'{escape(str(alert.get("message", "Informação indisponível.")))}'
    "</p>"
    "<p>"
    f'Fonte: {escape(str(alert.get("source", "HYDRA")))}. '
    "A classificação experimental não constitui alerta oficial."
    "</p>"
    "</div>"
)

st.link_button(
    "Consultar alertas oficiais do INMET",
    INMET_URL,
)


# ============================================================
# 06 - HYDROLOGICAL INTELLIGENCE
# ============================================================

section(
    "hidrologia",
    "Inteligência hidrológica",
    "Preparação para monitoramento de rios e bacias do RS.",
)

hydrology_columns = st.columns(3)

with hydrology_columns[0]:
    metric_card(
        "Nível dos rios",
        "Aguardando dados",
        "🌊",
    )

with hydrology_columns[1]:
    metric_card(
        "Tendência hidrológica",
        "Aguardando dados",
        "📈",
    )

with hydrology_columns[2]:
    metric_card(
        "Estações conectadas",
        "Não integradas",
        "📡",
    )

st.html(
    '<div class="hydra-panel">'
    "<strong>HYDRA Flood Intelligence · Em desenvolvimento</strong>"
    "<p>"
    "Este módulo será responsável por integrar níveis dos rios, "
    "chuva acumulada, bacias hidrográficas, tendências de elevação "
    "e referências hidrológicas oficiais. "
    "Nenhum risco de inundação está sendo calculado aqui."
    "</p>"
    "</div>"
)


# ============================================================
# 07 - AI AND NOTIFICATION MODULES
# ============================================================

section(
    "inteligencia",
    "HYDRA AI & Alert Bot",
    "Inteligência artificial e notificações em planejamento.",
)

ai_column, bot_column = st.columns(2)

with ai_column:
    st.html(
        '<div class="hydra-panel">'
        "<strong>✧ HYDRA AI Assistant</strong>"
        "<p>"
        "Futuro assistente para consultar informações meteorológicas, "
        "hidrológicas e históricas utilizando linguagem natural, "
        "com identificação das fontes e horários."
        "</p>"
        "</div>"
    )

with bot_column:
    st.html(
        '<div class="hydra-panel">'
        "<strong>✉ HYDRA Alert Bot</strong>"
        "<p>"
        "Futuro serviço de notificações para celular, "
        "com alertas personalizados, rastreabilidade "
        "e integração a fontes oficiais."
        "</p>"
        "</div>"
    )

st.caption(
    "Esses módulos ainda não possuem chatbot, "
    "notificações ativas ou serviços de IA conectados."
)


# ============================================================
# 08 - DATA SOURCES
# ============================================================

section(
    "fontes",
    "Fontes de dados e integrações",
    "Transparência sobre os serviços disponíveis e planejados.",
)

left, right = st.columns(2)

with left:
    status_card(
        "🌦️ Open-Meteo",
        "CONECTADO",
        "Dados meteorológicos modelados de Porto Alegre.",
        connected=True,
    )

    status_card(
        "🌊 ANA / SGB",
        "INTEGRAÇÃO PENDENTE",
        "Monitoramento de níveis dos rios e bacias hidrográficas.",
    )

with right:
    status_card(
        "⚠️ INMET",
        "INTEGRAÇÃO PENDENTE",
        "Avisos meteorológicos oficiais.",
    )

    status_card(
        "🛡️ Defesa Civil RS",
        "INTEGRAÇÃO PENDENTE",
        "Alertas oficiais e informações hidrometeorológicas.",
    )

st.info(
    "O HYDRA tem como objetivo monitorar todo o Rio Grande do Sul. "
    "Por enquanto, a conexão meteorológica está configurada para "
    "Porto Alegre. Não há cobertura hidrológica estadual ativa."
)

official_columns = st.columns(2)

with official_columns[0]:
    st.link_button(
        "Defesa Civil RS",
        DEFENSE_CIVIL_URL,
        use_container_width=True,
    )

with official_columns[1]:
    st.link_button(
        "Monitoramento hidrológico do SGB",
        SGB_URL,
        use_container_width=True,
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "HYDRA · Environmental Intelligence Platform · "
    "Rio Grande do Sul, Brasil"
)

st.caption(
    "Plataforma experimental de monitoramento ambiental. "
    "Não constitui serviço oficial de emergência."
)
