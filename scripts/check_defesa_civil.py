"""
HYDRA - Defesa Civil RS API investigation.

Retrieve the documented current hydrometeorological station data.

This script:
- Sends one documented GraphQL request.
- Uses a connection timeout.
- Preserves the raw response.
- Records request metadata.
- Does not modify the dashboard.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "defesa_civil"
)

API_URL = (
    "https://redehidrometeorologica."
    "defesacivil.rs.gov.br/graphql"
)

TIMEOUT_SECONDS = 20

# The GraphQL selection must match the official documentation.
QUERY = """
query Tags_data {
  tags_data(clients: ["casa-militar-defesa-civil-rs"]) {
    qualle_meteorologia {
      codigo
      name {
        prefix
        general
        local
      }
      show
      timestamp
      position {
        bacia
        latitude
        longitude
        regiao
        altitude
        filtros {
          outros {
            crepdec {
              nome {
                value
              }
              codigo {
                value
              }
            }
          }
        }
      }
      data {
        rio {
          rio_alarmes {
            inundacao {
              ativo {
                value
              }
              status {
                value
              }
            }
          }
          rio_nome {
            value
          }
          rio_nivel {
            value
          }
          rio_nivel_tendencia {
            value
          }
          rio_area_drenagem {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        chuva {
          acumulado {
            min005 {
              value
            }
            h001 {
              value
            }
            h003 {
              value
            }
            h006 {
              value
            }
            h012 {
              value
            }
            h024 {
              value
            }
            h048 {
              value
            }
            h168 {
              value
            }
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        pressaoatmos {
          atual {
            value
          }
          historico {
            diaanterior {
              media {
                value
              }
            }
            diaatual {
              media {
                value
              }
            }
          }
          tendencia {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        senstermica {
          atual {
            value
          }
          historico {
            diaatual {
              media {
                value
              }
            }
            diaanterior {
              media {
                value
              }
            }
          }
          tendencia {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        radiacaosolar {
          atual {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        temperatura {
          atual {
            value
          }
          historico {
            diaanterior {
              media {
                value
              }
            }
            diaatual {
              media {
                value
              }
              maxima {
                value
              }
              minima {
                value
              }
            }
          }
          tendencia {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        umidade {
          atual {
            value
          }
          historico {
            diaanterior {
              media {
                value
              }
            }
            diaatual {
              media {
                value
              }
            }
          }
          tendencia {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
        vento {
          direcao {
            value
          }
          velocidade_maxima {
            value
          }
          velocidade_media {
            value
          }
          homologacao {
            relacao {
              valido {
                value
              }
            }
          }
        }
      }
      type
      filter {
        relacao {
          tem_chuva_acumulada
          tem_nivel_do_rio
          tem_pressao_atmosferica
          tem_sensacao_termica
          tem_umidade
          tem_vazao_do_rio
          tem_vento
        }
      }
      resource {
        estacao {
          estado {
            manutencao {
              value
            }
          }
        }
      }
    }
    proximaAtualizacaoEm
  }
}
"""


def main() -> None:
    """Request current station data and preserve the API response."""
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    checked_at = datetime.now(timezone.utc)
    timestamp = checked_at.strftime("%Y%m%dT%H%M%SZ")

    metadata = {
        "source": "Defesa Civil RS",
        "endpoint": API_URL,
        "query": "Tags_data",
        "checked_at_utc": checked_at.isoformat(),
        "http_status": None,
        "content_type": None,
        "response_file": None,
        "station_count": None,
        "graphql_errors": None,
        "error": None,
    }

    payload = json.dumps(
        {"query": QUERY}
    ).encode("utf-8")

    request = Request(
        API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "HYDRA-Source-Research/0.1",
        },
        method="POST",
    )

    try:
        with urlopen(
            request,
            timeout=TIMEOUT_SECONDS,
        ) as response:
            raw_response = response.read()

            metadata["http_status"] = response.status
            metadata["content_type"] = response.headers.get(
                "Content-Type"
            )

            response_name = f"{timestamp}.json"
            response_path = OUTPUT_DIR / response_name

            response_path.write_bytes(raw_response)
            metadata["response_file"] = response_name

            try:
                result = json.loads(raw_response)
            except json.JSONDecodeError:
                metadata["error"] = (
                    "The response is not valid JSON."
                )
            else:
                if not isinstance(result, dict):
                    metadata["error"] = (
                        "Unexpected JSON response structure."
                    )
                else:
                    metadata["graphql_errors"] = result.get(
                        "errors"
                    )

                    data = result.get("data") or {}

                    if isinstance(data, dict):
                        current = data.get("tags_data") or {}

                        if isinstance(current, dict):
                            stations = current.get(
                                "qualle_meteorologia"
                            )

                            if isinstance(stations, list):
                                metadata["station_count"] = len(
                                    stations
                                )

    except HTTPError as error:
        metadata["http_status"] = error.code
        metadata["error"] = str(error)

        error_body = error.read()

        if error_body:
            error_name = f"{timestamp}.error.bin"
            (OUTPUT_DIR / error_name).write_bytes(
                error_body
            )
            metadata["error_response_file"] = error_name

    except (URLError, TimeoutError, OSError) as error:
        metadata["error"] = str(error)

    metadata_name = f"{timestamp}.metadata.json"
    metadata_path = OUTPUT_DIR / metadata_name

    metadata_path.write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 56)
    print("HYDRA | Defesa Civil RS API Investigation")
    print("=" * 56)
    print(f"HTTP status: {metadata['http_status']}")
    print(f"Content type: {metadata['content_type']}")
    print(f"Station count: {metadata['station_count']}")
    print(f"Response file: {metadata['response_file']}")
    print(f"Metadata file: {metadata_path}")

    if metadata["graphql_errors"]:
        print("GraphQL errors returned:")
        print(
            json.dumps(
                metadata["graphql_errors"],
                ensure_ascii=False,
                indent=2,
            )
        )

    if metadata["error"]:
        print(f"Error: {metadata['error']}")

    print()
    print("Dashboard integration: NOT PERFORMED")
    print("Source verification: REQUIRES REVIEW")


if __name__ == "__main__":
    main()
