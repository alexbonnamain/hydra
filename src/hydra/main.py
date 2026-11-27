"""
HYDRA - Environmental Data Engineering Pipeline.

Main application entry point.
"""

from ingestion.extractor import extract_data


def main() -> None:
    """Run the HYDRA environmental data pipeline."""

    print("=" * 50)
    print("HYDRA | Environmental Data Engineering")
    print("=" * 50)

    print("Fetching current weather data...")

    weather = extract_data()

    print("-" * 50)
    print(f"City: {weather['city']}")
    print(f"Source: {weather['source']}")
    print(f"Timestamp: {weather['timestamp']}")
    print(f"Temperature: {weather['temperature']} °C")
    print(f"Humidity: {weather['humidity']}%")
    print(f"Weather code: {weather['weather_code']}")
    print(f"Wind speed: {weather['wind_speed']} km/h")
    print("-" * 50)

    print("Environmental data extraction completed.")


if __name__ == "__main__":
    main()