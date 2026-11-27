
"""HYDRA - Environmental intelligence dashboard for Rio Grande do Sul.

Current model weather data covers Porto Alegre only. Reference map markers
are not weather stations, measured observations or official alerts.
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

ROOT = Path(__file__).resolve().parent
SKY_FILE = ROOT / "assets" / "images" / "sky-background.png"
INMET_URL = "https://avisos.inmet.gov.br/"

WEEKDAYS = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")

REFERENCE_CITIES = (
    ("Porto Alegre", -30.0346, -51.2177),
    ("Caxias do Sul", -29.1678, -51.1794),
    ("Santa Maria", -29.6868, -53.8149),
    ("Pelotas", -31.7654, -52.3376),
    ("Passo Fundo", -28.2612, -52.4083),
    ("Uruguaiana", -29.7614, -57.0853),
)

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


# ============================================================
# DATA FORMATTING
# ============================================================

def safe_number(value: Any) -> float | None:
    """Convert a numeric value without inventing missing measurements."""
    if value is None or isinstance(value, bool):
        return None

    try:
        result = float(value)
    except (TypeError, ValueError):
        return None

    return result if math.isfinite(result) else None


def number_label(
    value: Any,
    unit: str = "",
    precision: int = 1,
) -> str:
    """Format a numeric value in Brazilian Portuguese."""
    result = safe_number(value)

    if result is None:
        return "Indisponível"

    return f"{result:.{precision}f}".replace(".", ",") + unit


def describe_weather(value: Any) -> tuple[str, str]:
    """Get the WMO weather description and its icon."""
    code = safe_number(value)

    if code is None or not code.is_integer():
        return "Condição indisponível", "🌥️"

    return WEATHER_CODES.get(
        int(code),
        ("Condição desconhecida", "🌥️"),
    )


def parse_day(value: Any) -> datetime | None:
    """Parse an ISO date safely."""
    try:
        return datetime.strptime(str(value), "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def day_label(value: Any) -> str:
    """Return a compact Portuguese day label."""
    day = parse_day(value)

    if day is None:
        return "Data indisponível"

    return f"{WEEKDAYS[day.weekday()]} {day:%d/%m}"


def valid_forecast(value: Any) -> list[dict[str, Any]]:
    """Keep valid dated records while preserving missing measurements."""
    if not isinstance(value, list):
        return []

    return [
        record
        for record in value
        if isinstance(record, dict)
        and parse_day(record.get("date")) is not None
    ]


# ============================================================
# REUSABLE UI COMPONENTS
# ============================================================

def section(title: str, description: str) -> None:
    """Render a consistent section heading."""
    st.html(
        '<div class="hydra-section">'
        f"<h2>{escape(title)}</h2>"
        f"<p>{escape(description)}</p>"
        "</div>"
    )


def metric_card(title: str, value: str, icon: str) -> None:
    """Render a compact high-contrast metric card."""
    st.html(
        '<div class="hydra-metric">'
        f'<div class="hydra-metric-icon">{icon}</div>'
        f'<div class="hydra-metric-label">{escape(title)}</div>'
        f'<div class="hydra-metric-value">{escape(value)}</div>'
        "</div>"
    )


def forecast_card(day: dict[str, Any]) -> None:
    """Render a daily weather forecast card."""
    description, icon = describe_weather(
        day.get("weather_code")
    )

    high = number_label(day.get("temperature_max"), "°")
    low = number_label(day.get("temperature_min"), "°")

    rain_probability = number_label(
        day.get("rain_probability"),
        "%",
        0,
    )

    rain = number_label(
        day.get("precipitation"),
        " mm",
    )

    st.html(
        '<div class="hydra-forecast">'
        '<div class="hydra-forecast-date">'
        f'{escape(day_label(day.get("date")))}'
        "</div>"
        f'<div class="hydra-forecast-icon">{icon}</div>'
        '<div class="hydra-forecast-condition">'
        f"{escape(description)}"
        "</div>"
        '<div class="hydra-forecast-temp">'
        f"{escape(high)}"
        f"<span> / {escape(low)}</span>"
        "</div>"
        '<div class="hydra-forecast-detail">'
        f"Chuva: {escape(rain_probability)}"
        "</div>"
        '<div class="hydra-forecast-detail">'
        f"Volume: {escape(rain)}"
        "</div>"
        "</div>"
    )


# ============================================================
# CHART DATA
# ============================================================

def create_chart_data(
    forecast: list[dict[str, Any]],
) -> pd.DataFrame:
    """Prepare seven-day chart data with Portuguese date labels."""
    rows = []

    for day in forecast[:7]:
        rows.append(
            {
                "Dia": day_label(day.get("date")),
                "Chuva (mm)": safe_number(
                    day.get("precipitation")
                ),
                "Vento máximo (km/h)": safe_number(
                    day.get("wind_speed_max")
                ),
                "Rajadas (km/h)": safe_number(
                    day.get("wind_gusts_max")
                ),
            }
        )

    return pd.DataFrame(rows)


# ============================================================
# GEOGRAPHIC MONITORING
# ============================================================

def create_map() -> folium.Map:
    """Show RS reference cities without implying official coverage."""
    result = folium.Map(
        location=[-30.2, -53.4],
        zoom_start=7,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # This geographic bounding box frames RS.
    # It does not represent a risk or alert polygon.
    result.fit_bounds(
        [[-33.8, -57.8], [-27.0, -49.3]],
        padding=(16, 16),
    )

    for city, latitude, longitude in REFERENCE_CITIES:
        connected = city == "Porto Alegre"

        color = "#147CAD" if connected else "#71869A"

        description = (
            "Consulta meteorológica modelada disponível"
            if connected
            else "Cidade de referência, sem consulta conectada"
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
                max_width=250,
            ),
        ).add_to(result)

    return result


# ============================================================
# API DATA
# ============================================================

@st.cache_data(ttl=900, show_spinner=False)
def load_weather() -> dict[str, Any]:
    """Retrieve model weather data with a fifteen-minute cache."""
    return extract_data()


# ============================================================
# STREAMLIT CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="HYDRA | Inteligência Ambiental",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# ATMOSPHERIC BACKGROUND
# ============================================================

background = "linear-gradient(125deg,#123B59,#1C5272)"

if SKY_FILE.is_file():
    encoded = base64.b64encode(
        SKY_FILE.read_bytes()
    ).decode("ascii")

    background = (
        "linear-gradient("
        "120deg,"
        "rgba(11,40,64,.93),"
        "rgba(21,66,94,.94)"
        "),"
        f"url('data:image/png;base64,{encoded}')"
    )


# ============================================================
# VISUAL DESIGN SYSTEM
# ============================================================

STYLES = r"""
<style>

:root {
    color-scheme: dark;
}

/* Main background */

.stApp {
    background-image: HYDRA_BACKGROUND;
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: #F4FAFF;
}

[data-testid="stHeader"] {
    background: rgba(13,45,70,.85);
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: rgba(13,45,70,.98);
    border-right: 1px solid rgba(197,228,246,.20);
}

[data-testid="stSidebar"] * {
    color: #EFF8FF;
}

[data-testid="stCaptionContainer"] p {
    color: #C9DFEE !important;
}

/* Content layout */

.block-container {
    max-width: 1330px;
    padding-top: 1.75rem;
    padding-bottom: 2.5rem;
}

/* Branding */

.hydra-brand {
    font-size: 1.9rem;
    font-weight: 850;
    letter-spacing: -.045em;
    color: white;
}

.hydra-kicker {
    font-size: .72rem;
    font-weight: 800;
    letter-spacing: .12em;
    color: #B1E9F7;
}

/* Weather overview */

.hydra-hero {
    background: linear-gradient(
        115deg,
        rgba(27,90,126,.96),
        rgba(17,58,85,.98)
    );

    border: 1px solid rgba(195,230,248,.25);
    border-radius: 21px;
    padding: 27px 31px;

    box-shadow: 0 12px 28px rgba(5,23,40,.18);
}

.hydra-hero h1 {
    font-size: clamp(1.9rem,3vw,2.8rem);
    margin: 8px 0;
    color: white;
}

.hydra-hero-location {
    font-size: .9rem;
    color: #D7EAF7;
}

.hydra-hero-reading {
    display: flex;
    align-items: center;
    gap: 20px;
    flex-wrap: wrap;
    margin: 17px 0;
}

.hydra-hero-temperature {
    font-size: clamp(2.7rem,5vw,4rem);
    font-weight: 850;
    letter-spacing: -.05em;
}

.hydra-hero-icon {
    font-size: 2.6rem;
}

.hydra-hero-condition {
    color: #E8F5FD;
    font-weight: 650;
}

.hydra-hero-meta {
    color: #CFDFEB;
    font-size: .8rem;
}

/* Section headings */

.hydra-section {
    margin: 29px 0 14px;
}

.hydra-section h2 {
    color: white;
    font-weight: 800;
    font-size: 1.26rem;
    margin: 0 0 4px;
}

.hydra-section p {
    color: #D5E7F4;
    font-size: .87rem;
    margin: 0;
}

/* Glass cards */

.hydra-metric,
.hydra-forecast,
.hydra-panel,
.hydra-source {
    background: rgba(17,54,81,.97);
    border: 1px solid rgba(193,231,249,.20);
    border-radius: 16px;

    box-shadow: 0 8px 24px rgba(3,23,42,.11);
}

/* Metrics */

.hydra-metric {
    padding: 18px;
    min-height: 127px;
}

.hydra-metric-icon {
    font-size: 1.4rem;
}

.hydra-metric-label {
    font-size: .83rem;
    color: #D5E8F5;
    margin-top: 6px;
}

.hydra-metric-value {
    font-size: clamp(1.35rem,2vw,1.85rem);
    font-weight: 850;
    color: white;
    margin-top: 5px;
}

/* Forecast cards */

.hydra-forecast {
    padding: 17px 10px;
    text-align: center;
    min-height: 204px;
}

.hydra-forecast-date {
    font-weight: 800;
    font-size: .83rem;
    color: #EDF7FF;
}

.hydra-forecast-icon {
    font-size: 2rem;
    margin: 10px 0 5px;
}

.hydra-forecast-condition {
    font-size: .78rem;
    color: #D8EAF4;
    min-height: 37px;
}

.hydra-forecast-temp {
    font-size: 1.07rem;
    font-weight: 800;
    margin: 9px 0;
    color: white;
}

.hydra-forecast-temp span {
    color: #BFD7E9;
    font-weight: 600;
}

.hydra-forecast-detail {
    color: #B2E9F8;
    font-size: .77rem;
    margin-top: 4px;
}

/* Information panels */

.hydra-panel {
    padding: 20px;
}

.hydra-panel strong {
    color: white;
}

.hydra-panel p {
    color: #DBEAF4;
    font-size: .88rem;
    line-height: 1.55;
    margin: 7px 0 0;
}

/* Data sources */

.hydra-source-grid {
    display: grid;
    grid-template-columns: repeat(2,minmax(0,1fr));
    gap: 12px;
}

.hydra-source {
    padding: 17px;
}

.hydra-source strong {
    display: block;
    color: white;
    margin-bottom: 6px;
}

.hydra-source span {
    color: #D7EAF4;
    font-size: .82rem;
}

.hydra-source .connected {
    color: #9DEBC9;
}

.hydra-source .pending {
    color: #FFD28D;
}

/* Streamlit components */

[data-testid="stVerticalBlockBorderWrapper"] > div {
    background: rgba(17,54,81,.96) !important;
    border-color: rgba(193,231,249,.22) !important;
    border-radius: 16px !important;
}

.stApp hr {
    border-color: rgba(193,231,249,.20);
}

.stButton button,
.stLinkButton a {
    border-radius: 10px;
    font-weight: 700;
}

/* Mobile layout */

@media (max-width:700px) {
    .block-container {
        padding-left: .85rem;
        padding-right: .85rem;
    }

    .hydra-hero {
        padding: 19px;
    }

    .hydra-source-grid {
        grid-template-columns: 1fr;
    }
}

/* Accessibility */

@media (prefers-reduced-motion:reduce) {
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
# SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:
    st.html(
        '<div class="hydra-brand">🌦️ HYDRA</div>'
        '<div class="hydra-kicker">'
        'INTELIGÊNCIA AMBIENTAL'
        '</div>'
    )

    st.divider()

    st.caption("ABRANGÊNCIA DO PROJETO")
    st.write("Rio Grande do Sul · Brasil")
    st.caption("Dados atuais configurados: Porto Alegre")

    st.divider()

    page = st.radio(
        "Navegação",
        (
            "Visão geral",
            "Mapa estadual",
            "Previsão e análises",
            "Fontes e alertas",
        ),
        label_visibility="visible",
    )

    st.divider()

    if st.button(
        "↻ Atualizar dados",
        width="stretch",
    ):
        load_weather.clear()
        st.rerun()

    st.caption(
        "HYDRA é experimental e não emite alertas oficiais."
    )


# ============================================================
# WEATHER DATA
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
        "A fonte meteorológica retornou um formato inesperado."
    )
    st.stop()

forecast = valid_forecast(
    weather.get("forecast")
)


# ============================================================
# PAGE: OVERVIEW
# ============================================================

if page == "Visão geral":
    description, weather_icon = describe_weather(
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

    temperature = escape(
        number_label(
            weather.get("temperature"),
            " °C",
        )
    )

    st.html(
        '<div class="hydra-hero">'
        '<div class="hydra-kicker">'
        'DADOS METEOROLÓGICOS MODELADOS'
        '</div>'
        f"<h1>{city}</h1>"
        f'<div class="hydra-hero-location">{state} · Brasil</div>'
        '<div class="hydra-hero-reading">'
        '<div class="hydra-hero-temperature">'
        f"{temperature}"
        "</div>"
        '<div class="hydra-hero-icon">'
        f"{weather_icon}"
        "</div>"
        '<div class="hydra-hero-condition">'
        f"{escape(description)}"
        "</div>"
        "</div>"
        '<div class="hydra-hero-meta">'
        f"Fonte: Open-Meteo · Horário do modelo: {timestamp}"
        "</div>"
        "</div>"
    )

    section(
        "Condições meteorológicas",
        "Indicadores atuais da localização configurada.",
    )

    metrics = (
        (
            "Temperatura",
            number_label(
                weather.get("temperature"),
                " °C",
            ),
            "🌡️",
        ),
        (
            "Sensação térmica",
            number_label(
                weather.get("apparent_temperature"),
                " °C",
            ),
            "🌤️",
        ),
        (
            "Umidade relativa",
            number_label(
                weather.get("humidity"),
                "%",
                0,
            ),
            "💧",
        ),
        (
            "Velocidade do vento",
            number_label(
                weather.get("wind_speed"),
                " km/h",
            ),
            "🌬️",
        ),
        (
            "Rajadas atuais",
            number_label(
                weather.get("wind_gusts"),
                " km/h",
            ),
            "💨",
        ),
        (
            "Precipitação atual",
            number_label(
                weather.get("precipitation"),
                " mm",
            ),
            "🌧️",
        ),
    )

    for start in range(0, len(metrics), 3):
        columns = st.columns(3)

        for column, (title, value, symbol) in zip(
            columns,
            metrics[start:start + 3],
            strict=True,
        ):
            with column:
                metric_card(
                    title,
                    value,
                    symbol,
                )

    section(
        "Abrangência do HYDRA",
        "Cobertura estadual em desenvolvimento.",
    )

    st.html(
        '<div class="hydra-panel">'
        '<strong>Monitoramento inicial: Porto Alegre</strong>'
        '<p>O objetivo é ampliar a plataforma para municípios '
        'e bacias hidrográficas de todo o Rio Grande do Sul. '
        'Até que novas fontes sejam integradas, nenhuma cobertura '
        'estadual deve ser presumida.</p>'
        "</div>"
    )


# ============================================================
# PAGE: STATE MAP
# ============================================================

elif page == "Mapa estadual":
    section(
        "Mapa ambiental do Rio Grande do Sul",
        "Referências geográficas para expansão estadual.",
    )

    st.html(
        '<div class="hydra-panel">'
        '<strong>Mapa exploratório · Sem alertas integrados</strong>'
        '<p>O ponto azul representa Porto Alegre, onde a consulta '
        'meteorológica está configurada. Os pontos cinzas identificam '
        'apenas cidades de referência; não são sensores ou alertas '
        'oficiais.</p>'
        "</div>"
    )

    st_folium(
        create_map(),
        height=590,
        use_container_width=True,
        returned_objects=[],
        key="hydra_rs_map",
    )

    st.caption(
        "Base cartográfica: © OpenStreetMap contributors. "
        "Uso sujeito à política de tiles."
    )

    st.markdown(
        "🔵 **Porto Alegre:** consulta conectada · "
        "⚪ **Cinza:** referência geográfica"
    )

    st.info(
        "A integração de estações hidrológicas e polígonos "
        "oficiais está planejada."
    )


# ============================================================
# PAGE: FORECAST AND ANALYTICS
# ============================================================

elif page == "Previsão e análises":
    section(
        "Previsão meteorológica",
        "Previsão modelada para Porto Alegre · até 16 dias.",
    )

    if not forecast:
        st.info(
            "Não há dados válidos para exibir a previsão."
        )

    else:
        for start in range(
            0,
            min(len(forecast), 8),
            4,
        ):
            columns = st.columns(4)

            for column, day in zip(
                columns,
                forecast[start:start + 4],
                strict=False,
            ):
                with column:
                    forecast_card(day)

        if len(forecast) > 8:
            with st.expander(
                "Ver os demais dias da previsão"
            ):
                for start in range(
                    8,
                    len(forecast),
                    4,
                ):
                    columns = st.columns(4)

                    for column, day in zip(
                        columns,
                        forecast[start:start + 4],
                        strict=False,
                    ):
                        with column:
                            forecast_card(day)

    section(
        "Chuva e vento",
        "Gráficos dos próximos sete dias com rótulos em português.",
    )

    chart_data = create_chart_data(forecast)

    if chart_data.empty:
        st.info(
            "Não há dados para os gráficos."
        )

    else:
        order = chart_data["Dia"].tolist()

        # ----------------------------------------------------
        # Rainfall chart
        # ----------------------------------------------------

        rain_chart = (
            alt.Chart(chart_data)
            .mark_bar(
                color="#7AD4F2",
                cornerRadiusTopLeft=4,
                cornerRadiusTopRight=4,
            )
            .encode(
                x=alt.X(
                    "Dia:N",
                    sort=order,
                    title=None,
                    axis=alt.Axis(labelAngle=0),
                ),
                y=alt.Y(
                    "Chuva (mm):Q",
                    title="Precipitação (mm)",
                ),
                tooltip=[
                    "Dia:N",
                    alt.Tooltip(
                        "Chuva (mm):Q",
                        format=".1f",
                    ),
                ],
            )
            .properties(height=280)
        )

        st.markdown(
            "**Precipitação prevista**"
        )

        if chart_data["Chuva (mm)"].notna().any():
            st.altair_chart(
                rain_chart,
                width="stretch",
            )
        else:
            st.info(
                "Dados de precipitação indisponíveis."
            )

        # ----------------------------------------------------
        # Wind chart
        # ----------------------------------------------------

        wind_data = chart_data.melt(
            id_vars="Dia",
            value_vars=[
                "Vento máximo (km/h)",
                "Rajadas (km/h)",
            ],
            var_name="Indicador",
            value_name="Velocidade",
        )

        wind_chart = (
            alt.Chart(wind_data)
            .mark_line(
                point=True,
                strokeWidth=2.8,
            )
            .encode(
                x=alt.X(
                    "Dia:N",
                    sort=order,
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
                            "Vento máximo (km/h)",
                            "Rajadas (km/h)",
                        ],
                        range=[
                            "#69BFF0",
                            "#FFC16F",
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
            .properties(height=280)
        )

        st.markdown(
            "**Vento e rajadas previstos**"
        )

        if wind_data["Velocidade"].notna().any():
            st.altair_chart(
                wind_chart,
                width="stretch",
            )
        else:
            st.info(
                "Dados de vento indisponíveis."
            )

        st.caption(
            "Previsões são estimativas e podem mudar "
            "a cada atualização."
        )


# ============================================================
# PAGE: DATA SOURCES AND ALERTS
# ============================================================

else:
    section(
        "Central de monitoramento",
        "Análise experimental e acesso a avisos oficiais.",
    )

    wind = safe_number(
        weather.get("wind_speed")
    )

    code = safe_number(
        weather.get("weather_code")
    )

    if (
        wind is None
        or code is None
        or not code.is_integer()
    ):
        alert = {
            "status": "information",
            "title": "Dados insuficientes",
            "message": (
                "Não há dados suficientes para a análise experimental."
            ),
            "source": "HYDRA",
        }

    else:
        try:
            alert = analyze_weather(weather)

        except (
            KeyError,
            TypeError,
            ValueError,
            RuntimeError,
        ):
            alert = {
                "status": "information",
                "title": "Análise indisponível",
                "message": (
                    "Não foi possível concluir a análise experimental."
                ),
                "source": "HYDRA",
            }

    symbol = (
        "⚠️"
        if alert.get("status") == "attention"
        else "ℹ️"
    )

    st.html(
        '<div class="hydra-panel">'
        '<strong>'
        f'{symbol} {escape(str(alert.get("title", "Monitoramento")))}'
        "</strong>"
        '<p>'
        f'{escape(str(alert.get("message", "Informação indisponível.")))}'
        "</p>"
        '<p>'
        f'Fonte: {escape(str(alert.get("source", "HYDRA")))}. '
        'Esta análise não é um aviso oficial.'
        "</p>"
        "</div>"
    )

    st.link_button(
        "Consultar avisos oficiais do INMET",
        INMET_URL,
    )

    section(
        "Fontes e abrangência",
        "Transparência sobre dados atuais e integrações planejadas.",
    )

    st.html(
        '<div class="hydra-source-grid">'

        '<div class="hydra-source">'
        '<strong>🌦️ Open-Meteo</strong>'
        '<span class="connected">'
        'Conectado · Porto Alegre'
        '</span>'
        '</div>'

        '<div class="hydra-source">'
        '<strong>⚠️ INMET</strong>'
        '<span class="pending">'
        'Integração de alertas pendente'
        '</span>'
        '</div>'

        '<div class="hydra-source">'
        '<strong>🌊 ANA / SGB</strong>'
        '<span class="pending">'
        'Integração hidrológica pendente'
        '</span>'
        '</div>'

        '<div class="hydra-source">'
        '<strong>🛡️ Defesa Civil RS</strong>'
        '<span class="pending">'
        'Integração pendente'
        '</span>'
        '</div>'

        '</div>'
    )

    st.info(
        "A cobertura de todo o RS está em desenvolvimento. "
        "Dados modelados da Open-Meteo não substituem avisos oficiais."
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "HYDRA · Inteligência ambiental experimental · "
    "Não constitui serviço oficial de emergência."
)
