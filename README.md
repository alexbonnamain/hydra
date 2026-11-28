# 🌦️ HYDRA
## Environmental Intelligence Platform

**Weather Intelligence · Hydrological Monitoring · Flood Risk Analysis · Artificial Intelligence**

[![Python](https://img.shields.io/badge/Python-Engineering-blue?logo=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Interface-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io/)
[![Open-Meteo](https://img.shields.io/badge/Weather-Open--Meteo-2B8CBE)](https://open-meteo.com/)
[![Status](https://img.shields.io/badge/Project-In%20Development-orange)]()


---

# 🇬🇧 ENGLISH VERSION

**Geographic Scope:** Rio Grande do Sul, Brazil  
**Initial Monitoring Region:** Porto Alegre and surrounding river basins  
**Planned Coverage:** Statewide environmental monitoring  
**Primary Language:** Python

## 1. Overview

HYDRA is an environmental intelligence platform designed to collect, organize, analyze, and visualize meteorological and hydrological information.

The project starts with weather monitoring in Porto Alegre, Rio Grande do Sul, Brazil, with the long-term goal of expanding its coverage to the entire state.

Its purpose is to bring together different environmental data sources to provide a clearer understanding of weather conditions, river behavior, rainfall patterns, and potential flood-related risks.

HYDRA is being developed as a modular Python application, with an emphasis on data engineering, reliable information processing, geospatial visualization, and environmental monitoring.

The platform is currently under active development.

## 2. Vision

The long-term vision is to develop an integrated environmental intelligence system capable of connecting meteorological observations, hydrological measurements, geographic information, and automated analytical processes.

Rather than functioning only as a weather dashboard, HYDRA aims to become a platform that helps users understand environmental conditions across different regions and river basins.

## 3. Core Objectives

- Collect meteorological data from reliable external sources.
- Monitor rainfall, temperature, humidity, wind, and severe weather conditions.
- Integrate hydrological observations from official monitoring networks.
- Monitor river levels and their variations over time.
- Identify environmental conditions that may contribute to flooding.
- Visualize geographic information through interactive maps.
- Maintain historical environmental datasets.
- Develop an automated notification system.
- Introduce an AI assistant for contextual environmental data analysis.

## 4. Main Modules

### 4.1 Weather Intelligence

Responsible for collecting and presenting meteorological information.

Planned capabilities:

- Current weather conditions.
- Temperature and apparent temperature.
- Relative humidity.
- Rainfall measurements.
- Precipitation probability.
- Wind speed and gusts.
- Daily weather forecasts.
- Thunderstorm condition monitoring.

**Current implementation:** Open-Meteo data extraction and a Streamlit dashboard with weather indicators and forecasts.

### 4.2 Hydrological Intelligence

Designed to monitor rivers, water levels, and hydrological conditions across Rio Grande do Sul.

Planned capabilities:

- River level monitoring.
- Hydrological station monitoring.
- Water level trends.
- River basin organization.
- Historical measurements.
- Monitoring thresholds published for individual stations.

### 4.3 Flood Intelligence

Designed to analyze environmental conditions associated with flooding.

Potential analytical inputs:

- Accumulated rainfall.
- Rainfall intensity.
- Upstream precipitation.
- River level measurements.
- Rate of water level variation.
- Official hydrological thresholds.
- Geographic characteristics of monitored areas.

The objective is to develop transparent, traceable analytical indicators based on validated data.

### 4.4 Environmental Risk Map

A geographic visualization module designed to display:

- Monitoring stations.
- River basins.
- Municipal boundaries.
- Environmental monitoring locations.
- Official alert areas, when authoritative geographic data is available.
- Relevant environmental events.

### 4.5 HYDRA AI Assistant

A planned conversational interface that will allow users to query environmental information using natural language.

Example questions:

- What is the current hydrological situation in the Taquari basin?
- Which monitored rivers are rising?
- How much rainfall was recorded in the last 24 hours?
- Which municipalities have active official alerts?
- What are the latest available measurements?

AI-generated answers will be grounded in available data and will identify their sources and timestamps.

### 4.6 HYDRA Alert Bot

A planned notification service designed to distribute relevant monitoring information.

Potential capabilities:

- Telegram notifications.
- Rainfall monitoring notifications.
- Significant river level changes.
- New official alerts.
- Regional monitoring updates.
- Configurable notification preferences.

Critical notification logic will not depend on generative AI.

---

## 5. Data Sources

HYDRA is designed to integrate multiple environmental information providers.

| Source | Intended purpose | Status |
|---|---|---|
| Open-Meteo | Weather observations and forecasts | Integrated |
| INMET | Official meteorological warnings | Under investigation |
| Defesa Civil RS | Hydrometeorological monitoring and official alerts | Planned |
| ANA | Hydrological stations and water resources data | Planned |
| SGB / SACE | River monitoring and hydrological alerts | Planned |
| CEMADEN | Environmental risk monitoring | Planned |

Official sources:

- [Open-Meteo](https://open-meteo.com/)
- [INMET](https://www.gov.br/inmet/)
- [Defesa Civil RS](https://www.defesacivil.rs.gov.br/)
- [ANA](https://www.gov.br/ana/)
- [SGB / SACE](https://sace.sgb.gov.br/)
- [CEMADEN](https://www.gov.br/cemaden/)

Data availability, licensing, update frequency, and integration permissions will be evaluated before each source is incorporated.

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Interactive dashboard |
| Open-Meteo API | Weather data extraction |
| Folium | Interactive geographic maps |
| Streamlit-Folium | Map integration with Streamlit |
| Pandas | Data processing |
| PostgreSQL | Planned relational database |
| PostGIS | Planned geospatial data management |
| FastAPI | Planned backend API |
| Pytest | Automated testing |
| Ruff | Code quality and linting |
| Git | Version control |

Not every technology listed above is currently implemented.

## 7. Project Architecture

HYDRA follows a modular architecture designed to separate data acquisition, processing, analysis, and presentation.

```text
hydra/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   ├── images/
│   └── icons/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── geo/
│
├── docs/
│
├── sql/
│
├── src/
│   └── hydra/
│       ├── __init__.py
│       ├── main.py
│       │
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── extractor.py
│       │   ├── defense_civil.py
│       │   ├── ana.py
│       │   ├── sgb.py
│       │   └── inmet.py
│       │
│       ├── processing/
│       ├── hydrology/
│       ├── risk/
│       ├── alerts/
│       ├── ai/
│       ├── notifications/
│       └── database/
│
├── tests/
│
├── dashboard.py
├── pyproject.toml
├── README.md
└── .env.example
```

The structure represents the planned architecture. Modules will be introduced progressively as their implementations become available.

## 8. Installation and Setup

### Requirements

- Python
- Git
- Visual Studio Code (recommended)

### Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd hydra
```

### Create a virtual environment

Windows:

```powershell
python -m venv .venv
```

### Activate the environment

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Git Bash:

```bash
source .venv/Scripts/activate
```

### Install dependencies

Install the packages required by the current implementation:

```bash
python -m pip install streamlit pandas folium streamlit-folium
```

### Run the dashboard

```bash
python -m streamlit run dashboard.py
```

The application will be available at:

```text
http://localhost:8501
```

## 9. Development Standards

HYDRA follows a set of engineering principles:

- Modular and maintainable code.
- Clear separation of responsibilities.
- English identifiers, comments, and docstrings.
- Brazilian Portuguese user interface.
- Input validation and explicit error handling.
- Source and timestamp traceability.
- Automated code quality checks.
- Secure handling of credentials.
- Tests for critical analytical functions.

Run Ruff:

```bash
python -m ruff check .
```

Compile Python files:

```bash
python -m compileall -q src dashboard.py
```

Run tests:

```bash
python -m pytest
```

## 10. Security and Reliability

The platform is being designed with particular attention to data integrity and responsible information handling.

Future implementations should include:

- Environment variables for credentials.
- No secrets committed to version control.
- Validation of external API responses.
- Logging and error monitoring.
- Handling of missing and delayed observations.
- Clear distinction between observed, forecast, and estimated data.
- Protection against duplicate notifications.
- Source attribution and measurement timestamps.

## 11. Roadmap

| Phase | Objective | Status |
|---|---|---|
| 01 | Initial project foundation | In progress |
| 02 | Weather data extraction | Implemented |
| 03 | Dashboard and visualization | In progress |
| 04 | Geographic monitoring | Planned |
| 05 | Official hydrological integrations | Planned |
| 06 | Flood intelligence engine | Planned |
| 07 | Historical environmental database | Planned |
| 08 | Telegram notification system | Planned |
| 09 | AI environmental assistant | Planned |
| 10 | Statewide monitoring expansion | Planned |

## 12. Important Disclaimer

HYDRA is an experimental environmental intelligence project under development.

Its analytical indicators are intended for informational and research purposes.

HYDRA does not replace official meteorological warnings, hydrological bulletins, emergency services, or instructions issued by competent authorities.

Official alerts must always be consulted through their respective issuing institutions.

## 13. Project Philosophy

HYDRA is being built around a simple principle:

**Environmental information becomes more useful when different data sources can be connected, understood, and analyzed together.**

The objective is not simply to display weather measurements, but to develop a reliable foundation for environmental intelligence.

---

# 🇧🇷 VERSÃO EM PORTUGUÊS

**Abrangência Geográfica:** Rio Grande do Sul, Brasil  
**Região Inicial de Monitoramento:** Porto Alegre e bacias hidrográficas próximas  
**Cobertura Planejada:** Monitoramento ambiental estadual  
**Linguagem Principal:** Python

## 1. Apresentação

O HYDRA é uma plataforma de inteligência ambiental desenvolvida para coletar, organizar, analisar e visualizar informações meteorológicas e hidrológicas.

O projeto começa com o monitoramento meteorológico de Porto Alegre, Rio Grande do Sul, Brasil, com o objetivo de expandir sua abrangência para todo o estado.

A proposta é reunir diferentes fontes de dados ambientais para proporcionar uma compreensão mais clara das condições meteorológicas, do comportamento dos rios, dos padrões de precipitação e dos possíveis riscos relacionados a alagamentos e inundações.

O HYDRA está sendo desenvolvido como uma aplicação modular em Python, com foco em engenharia de dados, processamento confiável de informações, visualização geoespacial e monitoramento ambiental.

O projeto está em desenvolvimento ativo.

## 2. Visão

A visão de longo prazo é desenvolver um sistema integrado de inteligência ambiental capaz de conectar observações meteorológicas, medições hidrológicas, informações geográficas e processos automatizados de análise.

Mais do que um painel de previsão do tempo, o HYDRA pretende se tornar uma plataforma que ajude a compreender as condições ambientais de diferentes regiões e bacias hidrográficas.

## 3. Objetivos principais

- Coletar dados meteorológicos de fontes externas confiáveis.
- Monitorar chuva, temperatura, umidade, vento e condições de tempo severo.
- Integrar observações hidrológicas de redes oficiais.
- Monitorar níveis dos rios e suas variações ao longo do tempo.
- Identificar condições ambientais que possam contribuir para alagamentos.
- Visualizar informações geográficas por meio de mapas interativos.
- Manter históricos de dados ambientais.
- Desenvolver um sistema automatizado de notificações.
- Implementar um assistente de IA para análise contextual dos dados ambientais.

## 4. Módulos principais

### 4.1 Inteligência Meteorológica

Responsável pela coleta e apresentação de informações meteorológicas.

Funcionalidades previstas:

- Condições meteorológicas atuais.
- Temperatura e sensação térmica.
- Umidade relativa.
- Medições de precipitação.
- Probabilidade de chuva.
- Velocidade do vento e rajadas.
- Previsão meteorológica diária.
- Monitoramento de condições de tempestades.

**Implementação atual:** extração de dados da Open-Meteo e dashboard Streamlit com indicadores meteorológicos e previsões.

### 4.2 Inteligência Hidrológica

Módulo destinado ao monitoramento de rios, níveis da água e condições hidrológicas em todo o Rio Grande do Sul.

Funcionalidades planejadas:

- Monitoramento dos níveis dos rios.
- Acompanhamento de estações hidrológicas.
- Tendências de elevação e redução.
- Organização por bacias hidrográficas.
- Histórico de medições.
- Monitoramento de cotas oficiais de cada estação.

### 4.3 Inteligência de Alagamentos

Módulo destinado à análise de condições ambientais associadas a alagamentos e inundações.

Possíveis variáveis de análise:

- Precipitação acumulada.
- Intensidade da chuva.
- Chuva nas regiões a montante.
- Medições dos níveis dos rios.
- Velocidade de variação dos níveis.
- Limiares hidrológicos oficiais.
- Características geográficas das áreas monitoradas.

O objetivo é desenvolver indicadores analíticos transparentes, rastreáveis e fundamentados em dados validados.

### 4.4 Mapa de Monitoramento Ambiental

Módulo geográfico destinado a apresentar:

- Estações de monitoramento.
- Bacias hidrográficas.
- Limites municipais.
- Pontos de monitoramento ambiental.
- Áreas de alerta oficial, quando houver dados geográficos confiáveis.
- Ocorrências ambientais relevantes.

### 4.5 Assistente HYDRA AI

Interface conversacional planejada para permitir consultas em linguagem natural sobre informações ambientais.

Exemplos:

- Qual é a situação hidrológica atual da bacia do Taquari?
- Quais rios monitorados estão subindo?
- Quanto choveu nas últimas 24 horas?
- Quais municípios possuem alertas oficiais ativos?
- Quais são as últimas medições disponíveis?

As respostas deverão ser fundamentadas nos dados disponíveis, identificando suas fontes e horários de atualização.

### 4.6 HYDRA Alert Bot

Serviço de notificações planejado para distribuir informações relevantes de monitoramento.

Possíveis funcionalidades:

- Notificações pelo Telegram.
- Avisos de chuva intensa.
- Alterações significativas nos níveis dos rios.
- Publicação de novos alertas oficiais.
- Atualizações regionais de monitoramento.
- Preferências personalizadas de notificação.

A lógica de notificações críticas não dependerá de inteligência artificial generativa.

## 5. Fontes de dados

O HYDRA foi projetado para integrar diferentes provedores de informações ambientais.

| Fonte | Finalidade | Situação |
|---|---|---|
| Open-Meteo | Dados e previsões meteorológicas | Integrada |
| INMET | Avisos meteorológicos oficiais | Em investigação |
| Defesa Civil RS | Monitoramento hidrometeorológico e alertas oficiais | Planejada |
| ANA | Estações hidrológicas e recursos hídricos | Planejada |
| SGB / SACE | Monitoramento e alertas hidrológicos | Planejada |
| CEMADEN | Monitoramento de riscos ambientais | Planejada |

Fontes oficiais:

- [Open-Meteo](https://open-meteo.com/)
- [INMET](https://www.gov.br/inmet/)
- [Defesa Civil RS](https://www.defesacivil.rs.gov.br/)
- [ANA](https://www.gov.br/ana/)
- [SGB / SACE](https://sace.sgb.gov.br/)
- [CEMADEN](https://www.gov.br/cemaden/)

A disponibilidade, o licenciamento, a frequência de atualização e as permissões de integração serão avaliados antes da incorporação de cada fonte.

## 6. Tecnologias

| Tecnologia | Finalidade |
|---|---|
| Python | Linguagem principal |
| Streamlit | Interface interativa |
| Open-Meteo API | Extração de dados meteorológicos |
| Folium | Mapas geográficos interativos |
| Streamlit-Folium | Integração de mapas com Streamlit |
| Pandas | Processamento de dados |
| PostgreSQL | Banco de dados planejado |
| PostGIS | Gerenciamento de dados geoespaciais |
| FastAPI | API backend planejada |
| Pytest | Testes automatizados |
| Ruff | Qualidade e análise estática do código |
| Git | Controle de versão |

Nem todas as tecnologias listadas estão implementadas atualmente.

## 7. Arquitetura do projeto

O HYDRA utiliza uma arquitetura modular, planejada para separar aquisição, processamento, análise e apresentação dos dados.

```text
hydra/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   ├── images/
│   └── icons/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── geo/
│
├── docs/
│
├── sql/
│
├── src/
│   └── hydra/
│       ├── __init__.py
│       ├── main.py
│       │
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── extractor.py
│       │   ├── defense_civil.py
│       │   ├── ana.py
│       │   ├── sgb.py
│       │   └── inmet.py
│       │
│       ├── processing/
│       ├── hydrology/
│       ├── risk/
│       ├── alerts/
│       ├── ai/
│       ├── notifications/
│       └── database/
│
├── tests/
│
├── dashboard.py
├── pyproject.toml
├── README.md
└── .env.example
```

Essa estrutura representa a arquitetura planejada. Os módulos serão introduzidos progressivamente, conforme suas implementações forem desenvolvidas.

## 8. Instalação e configuração

### Requisitos

- Python.
- Git.
- Visual Studio Code (recomendado).

### Clonar o repositório

```bash
git clone YOUR_REPOSITORY_URL
cd hydra
```

### Criar o ambiente virtual

Windows:

```powershell
python -m venv .venv
```

### Ativar o ambiente

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Git Bash:

```bash
source .venv/Scripts/activate
```

### Instalar dependências

Instale os pacotes necessários para a implementação atual:

```bash
python -m pip install streamlit pandas folium streamlit-folium
```

### Executar o dashboard

```bash
python -m streamlit run dashboard.py
```

A aplicação estará disponível em:

```text
http://localhost:8501
```

## 9. Padrões de desenvolvimento

O HYDRA segue princípios de engenharia voltados à qualidade e manutenção do software:

- Código modular e sustentável.
- Separação clara de responsabilidades.
- Identificadores, comentários e docstrings em inglês.
- Interface do usuário em português brasileiro.
- Validação de entradas e tratamento explícito de erros.
- Rastreabilidade das fontes e dos horários.
- Verificações automatizadas de qualidade.
- Gerenciamento seguro de credenciais.
- Testes de funções analíticas críticas.

Verificar o Ruff:

```bash
python -m ruff check .
```

Verificar a compilação:

```bash
python -m compileall -q src dashboard.py
```

Executar testes:

```bash
python -m pytest
```

## 10. Segurança e confiabilidade

O projeto está sendo desenvolvido com atenção especial à integridade dos dados e ao uso responsável das informações.

As próximas implementações deverão contemplar:

- Variáveis de ambiente para credenciais.
- Nenhum segredo versionado no Git.
- Validação das respostas de APIs externas.
- Registro de logs e monitoramento de falhas.
- Tratamento de observações ausentes ou atrasadas.
- Distinção entre dados observados, previstos e estimados.
- Proteção contra notificações duplicadas.
- Identificação das fontes e dos horários das medições.

## 11. Roadmap

| Fase | Objetivo | Situação |
|---|---|---|
| 01 | Fundação inicial do projeto | Em andamento |
| 02 | Extração de dados meteorológicos | Implementada |
| 03 | Dashboard e visualização | Em andamento |
| 04 | Monitoramento geográfico | Planejado |
| 05 | Integrações hidrológicas oficiais | Planejado |
| 06 | Motor de inteligência de alagamentos | Planejado |
| 07 | Banco histórico de dados ambientais | Planejado |
| 08 | Sistema de notificações Telegram | Planejado |
| 09 | Assistente de inteligência artificial | Planejado |
| 10 | Expansão do monitoramento estadual | Planejado |

## 12. Aviso importante

O HYDRA é um projeto experimental de inteligência ambiental em desenvolvimento.

Seus indicadores analíticos possuem finalidade informativa e de pesquisa.

O HYDRA não substitui avisos meteorológicos oficiais, boletins hidrológicos, serviços de emergência ou orientações emitidas pelas autoridades competentes.

Os alertas oficiais devem sempre ser consultados diretamente nas instituições responsáveis pela sua emissão.

## 13. Filosofia do projeto

O HYDRA está sendo desenvolvido com base em um princípio simples:

**A informação ambiental se torna mais útil quando diferentes fontes de dados podem ser conectadas, compreendidas e analisadas em conjunto.**

O objetivo não é apenas apresentar medições meteorológicas, mas construir uma base confiável para inteligência ambiental.

---

**HYDRA — Environmental Intelligence Platform**

*Built with Python. Designed for environmental awareness. Developed with engineering discipline.*


---

## Copyright & Usage

**Copyright © 2026 Alexandre Bonnamain. All rights reserved.**

This project is publicly available for portfolio and evaluation purposes. No permission is granted to reproduce, modify, distribute, sublicense, or commercially exploit the original source code without prior written authorization, except as permitted by applicable law or the hosting platform's terms.