
# HYDRA — Environmental Data Sources

## Purpose

This document records the environmental data sources investigated
for the HYDRA Environmental Intelligence Platform.

Each source must be evaluated before integration into the dashboard.

The evaluation includes:

- Source institution
- API endpoint
- Access method and authentication
- Response format
- Data availability
- Measurement units
- Timestamps
- Data quality indicators
- Usage restrictions
- Integration status

---

## 1. Defesa Civil RS — Hydrometeorological Network

### Source Information

**Institution:** Defesa Civil do Estado do Rio Grande do Sul

**API endpoint:** https://redehidrometeorologica.defesacivil.rs.gov.br/graphql

**Protocol:** GraphQL over HTTPS

**Query tested:** Tags_data

**Response format:** JSON

**HTTP status:** 200

**Stations returned:** 130

**Test date:** 2026-11-27

**Authentication:** No separate API key was required during the local test.

**Update frequency:** Five-minute blocks, according to the API documentation.

**Usage limit:** 120 requests per minute per IP, according to the API documentation.

**Public redistribution permissions:** Pending confirmation.

### Verified Station

**Station code:** DCRS-00054

**Station name:** Barra do Ribeiro - Lago Guaíba

**Basin:** RS - Lago Guaíba

**Observation timestamp:** 2026-11-27 13:30:00 (America/Sao_Paulo)

### Recorded Measurements

| Measurement | Value |
|---|---|
| Water level | 0.58 m |
| Rainfall accumulation (24 h) | 0 mm |
| Water-level validation flag | true |
| Rainfall validation flag | true |
| Flood threshold enabled | true |
| Flood status code | 0 |
| Station under maintenance | false |

### Interpretation

The API returned a numerical water-level measurement
for station DCRS-00054.

Flood status code 0 is documented as normality
under the provider's station-specific classification.

This must not be interpreted as a guarantee of safety
for Porto Alegre or the entire Guaíba basin.

The station's vertical datum and numerical flood
thresholds have not yet been independently verified.

### Other Investigated Stations

| Station code | Station name | Water-level value |
|---|---|---|
| DCRS-00033 | Porto Alegre - Ipanema | Unavailable |
| DCRS-00054 | Barra do Ribeiro - Lago Guaíba | 0.58 m |
| DCRS-00122 | Porto Alegre - Cristal | Unavailable |

The unavailable measurements were represented by null values
in the saved response.

A null measurement must not be interpreted as zero.

### Raw Data

**Original API response:**

`data/raw/defesa_civil/20261127T163312Z.json`

**Request metadata:**

`data/raw/defesa_civil/20261127T163312Z.metadata.json`

### Integration Status

- API connectivity: Verified
- JSON response: Verified
- Station identification: Verified
- Numerical measurement: Verified for the saved response
- Provider validation flags: Positive
- Public redistribution permissions: Pending confirmation
- Dashboard integration: Not started

---

## 2. INMET — Meteorological Data

**Institution:** Instituto Nacional de Meteorologia

**Website:** https://portal.inmet.gov.br/

**Station data page:** https://tempo.inmet.gov.br/TabelaEstacoes/

### Investigation Result

The webpage was accessible through the browser during
one test, but automated requests failed.

Python returned a connection reset error.

curl also reported:

`Recv failure: Connection was reset`

A subsequent browser attempt returned a service
unavailable message.

### Integration Status

- Automated access: Not verified
- Observed measurements: Not obtained
- API documentation: Further investigation required
- Dashboard integration: Not started

---

## 3. CEMADEN — Rainfall Monitoring

**Institution:** Centro Nacional de Monitoramento e Alertas de Desastres Naturais

**Website:** https://www.gov.br/cemaden/

**Interactive map:** https://mapainterativo.cemaden.gov.br/

### Investigation Status

The interactive map was visited, but relevant station
measurements for Rio Grande do Sul were not confirmed
during the local investigation.

Automated access and data reuse conditions remain
under investigation.

### Integration Status

Not integrated.

---

## 4. Open-Meteo — Weather Forecast Data

**Website:** https://open-meteo.com/

### Current Use

HYDRA currently retrieves modeled meteorological data
and forecasts for Porto Alegre.

This source must remain clearly distinguished from
observed measurements.

### Integration Status

Connected to the existing experimental dashboard.

Usage terms and attribution requirements must be
reviewed before public deployment.

---

## 5. SGB / SACE — Hydrological Monitoring

**Institution:** Serviço Geológico do Brasil

**Website:** https://sace.sgb.gov.br/

### Required Information

- Station identifiers
- Water-level observations
- Timestamps
- Measurement references
- Update frequency
- Data quality
- API access conditions
- Data redistribution permissions

### Integration Status

Not integrated.

---

## Data Integrity Requirements

1. Never classify modeled precipitation as observed rainfall.
2. Never interpret missing measurements as zero.
3. Never interpret missing warnings as proof of safety.
4. Preserve station identifiers and source timestamps.
5. Record whether the provider has validated the measurement.
6. Display unavailable and outdated measurements explicitly.
7. Keep experimental classifications separate from official information.
8. Verify usage conditions before publishing third-party data.
9. Never compare water levels from different stations without verifying their measurement references.
10. Preserve original responses for reproducible analysis.

---

## Next Steps

1. Create a typed parser for Defesa Civil RS station records.
2. Validate station DCRS-00054 with recorded JSON fixtures.
3. Add automated tests for missing and invalid measurements.
4. Confirm data reuse and publication conditions.
5. Design a hydrological service independent of the dashboard.
6. Integrate validated observations into HYDRA only after testing.