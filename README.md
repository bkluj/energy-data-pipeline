# Energy Data Pipeline

A Python data pipeline that downloads electricity load data from the ENTSO-E Transparency Platform, stores the raw responses, and turns them into validated, tabular data.

## 1. Project Overview

**ENTSO-E** (European Network of Transmission System Operators for Electricity) publishes market and grid data for European power systems through the [Transparency Platform](https://transparency.entsoe.eu/) and its REST API.

This project currently processes one dataset: **Actual Total Load** (document type `A65`, process type `A16`), the realised electricity consumption of a bidding zone, reported in megawatts (MW) at 15-, 30- or 60-minute resolution. The default configuration fetches data for Poland (bidding zone `10YPL-AREA-----S`).

The pipeline currently:

1. Requests Actual Total Load data from the ENTSO-E API for a given time range.
2. Checks that the response is a data document and not an error document.
3. Saves the raw XML to a local, date-partitioned directory without overwriting existing files.
4. Parses the XML time series into typed records with UTC interval boundaries.
5. Runs data quality checks on the records.
6. Converts the records into a Pandas DataFrame.

This is a learning and portfolio project focused on Data Engineering fundamentals: API ingestion, raw data storage, parsing, validation and testing. It is developed in small iterations; cloud and orchestration components are planned but not yet implemented (see [Roadmap](#10-roadmap)).

## 2. Current Architecture

```mermaid
flowchart LR
    API[ENTSO-E REST API] -->|HTTP GET| FETCH[fetch_actual_load]
    FETCH --> VAL[validate_actual_load_response]
    VAL -->|valid document| RAW[(Local raw XML<br/>data/raw/...)]
    RAW --> PARSE[parse_actual_load]
    PARSE --> DQ[validate_load_records]
    DQ --> DF[records_to_dataframe]
    DF --> OUT[Pandas DataFrame]

    subgraph Planned
        direction LR
        PQ[Parquet files] --> GCS[(Google Cloud Storage)] --> BQ[(BigQuery)] --> DBT[dbt models]
    end

    OUT -.-> PQ
```

| Stage | Status | Entry point |
|---|---|---|
| Fetch, validate and save raw XML | Implemented | `scripts/manual_fetch.py` |
| Parse, quality-check and convert a saved file | Implemented | `scripts/inspect_raw_xml.py` |
| Parquet export, GCS, BigQuery, dbt, Airflow | Planned | - |

The two stages are run separately: one script downloads data, the other processes a file that is already on disk.

## 3. Technology Stack

| Tool | Purpose |
|---|---|
| Python 3.12 | Language runtime |
| [uv](https://docs.astral.sh/uv/) | Dependency management and virtual environment |
| httpx | HTTP client for the ENTSO-E API |
| python-dotenv | Loads the API key from a local `.env` file |
| xml.etree.ElementTree (standard library) | XML parsing |
| Pandas | Tabular representation of parsed records |
| pytest | Unit testing |
| Ruff | Linting and formatting |

## 4. Project Structure

```text
energy-data-pipeline/
├── scripts/
│   ├── manual_fetch.py          # Download one day of data and save the raw XML
│   └── inspect_raw_xml.py       # Process a saved XML file and print a summary
├── src/energy_pipeline/
│   ├── entsoe/
│   │   ├── client.py            # Request parameters and HTTP call to the API
│   │   ├── validation.py        # Response document type checks
│   │   └── parser.py            # XML -> LoadRecord parsing
│   ├── quality/
│   │   └── checks.py            # Data quality checks on parsed records
│   ├── storage.py               # Raw file paths and write-once saving
│   └── processing.py            # Records -> DataFrame, local processing flow
├── tests/unit/                  # pytest unit tests, one file per module
├── data/raw/                    # Downloaded XML files (git-ignored)
├── pyproject.toml
└── uv.lock
```

| Module | Responsibility |
|---|---|
| `entsoe/client.py` | Builds API query parameters and performs the HTTP request. |
| `entsoe/validation.py` | Distinguishes data documents from acknowledgement (error) documents. Defines `EntsoeResponseError`. |
| `entsoe/parser.py` | Converts a `GL_MarketDocument` into a list of `LoadRecord` objects (`interval_start_utc`, `interval_end_utc`, `load_mw`). |
| `quality/checks.py` | Validates parsed records. Defines `DataQualityError`. |
| `storage.py` | Builds raw file paths and saves raw XML without overwriting. |
| `processing.py` | Converts records to a DataFrame and chains parsing, checks and conversion for a saved file. |

## 5. Key Functions

| Function | Module | Responsibility | Input | Output | Role in pipeline |
|---|---|---|---|---|---|
| `build_actual_load_params()` | `entsoe/client.py` | Builds API query parameters; rejects naive datetimes and `start >= end`. | `start`, `end` (timezone-aware `datetime`), `bidding_zone` (EIC code) | `dict[str, str]` | Request preparation |
| `fetch_actual_load()` | `entsoe/client.py` | Sends the GET request with the API key; raises on HTTP errors. | `start`, `end`, `bidding_zone`, `api_key` | Response body as `bytes` | Ingestion |
| `validate_actual_load_response()` | `entsoe/validation.py` | Checks that the response is well-formed XML with a `GL_MarketDocument` root. | XML `bytes` | `None`; raises `EntsoeResponseError` | Gate before saving and parsing |
| `build_raw_path()` | `storage.py` | Builds `<base_dir>/entsoe/actual_load/<COUNTRY>/<YYYY-MM-DD>.xml`. | `base_dir` (`Path`), `country` (letters only), `day` (`date`) | `Path` | Raw storage layout |
| `save_raw_xml()` | `storage.py` | Writes bytes unchanged; creates parent directories; never overwrites. | `content` (`bytes`), `path` (`Path`) | Saved `Path`; raises `FileExistsError` | Raw storage |
| `parse_actual_load()` | `entsoe/parser.py` | Validates the document, then converts every `TimeSeries` / `Period` / `Point` into records with UTC intervals. | XML `bytes` | `list[LoadRecord]` in document order | Parsing |
| `validate_load_records()` | `quality/checks.py` | Checks records for emptiness, invalid values, invalid intervals and duplicates. | `list[LoadRecord]` | `None`; raises `DataQualityError` | Data quality |
| `records_to_dataframe()` | `processing.py` | Converts records to a DataFrame, keeping input order. | `list[LoadRecord]` | `pd.DataFrame` with `interval_start_utc`, `interval_end_utc` (UTC), `load_mw` (`float64`) | Transformation |
| `process_raw_xml()` | `processing.py` | Reads a saved file and runs parsing, quality checks and conversion. | `path` (`Path`) | `pd.DataFrame` | Local processing entry point |

## 6. Installation and Setup

**Prerequisites:** [uv](https://docs.astral.sh/uv/getting-started/installation/) and an ENTSO-E API security token. A token can be requested after registering on the Transparency Platform (see the platform's API documentation for the current procedure).

```bash
git clone https://github.com/bkluj/energy-data-pipeline.git
cd energy-data-pipeline
uv sync
```

`uv sync` creates `.venv/`, installs Python 3.12 if needed, and installs runtime and development dependencies from `uv.lock`.

Create a `.env` file in the repository root:

```dotenv
ENTSOE_API_KEY=your-token-here
```

`.env` is listed in `.gitignore` and must not be committed.

## 7. Usage

### Fetch electricity load data

```bash
uv run python scripts/manual_fetch.py
```

The script fetches Actual Total Load for Poland for 2026-11-15 00:00 to 2026-11-16 00:00 UTC. The date range, bidding zone and country code are set as variables at the top of the script.

Expected output: the response size and the first 300 bytes of the XML, followed by one of:

- `Saved raw XML to: .../data/raw/entsoe/actual_load/PL/2026-11-15.xml`
- `File already exists, not overwriting: ...` if the file was downloaded before
- `Invalid ENTSO-E response, not saving: ...` (exit code 1) if the API returned an error document

The script raises `ValueError` if `ENTSOE_API_KEY` is not set, and `httpx.HTTPStatusError` for non-2xx HTTP responses.

### Inspect a previously downloaded XML file

```bash
uv run python scripts/inspect_raw_xml.py data/raw/entsoe/actual_load/PL/2026-11-15.xml
```

The file is parsed, quality-checked and converted to a DataFrame. Example output for a day at 15-minute resolution (values are illustrative):

```text
File: data/raw/entsoe/actual_load/PL/2026-11-15.xml
Records: 96
First interval start (UTC): 2026-11-15 00:00:00+00:00
Last interval end (UTC): 2026-11-16 00:00:00+00:00
Load [MW]: min ..., mean ..., max ...

       interval_start_utc          interval_end_utc  load_mw
2026-11-15 00:00:00+00:00 2026-11-15 00:15:00+00:00  ...
...
```

The first 10 rows are printed. If the file is missing, is not a valid data document, or fails a quality check, the script prints the reason and exits with code 1.

The same flow can be used from Python:

```python
from pathlib import Path
from energy_pipeline.processing import process_raw_xml

df = process_raw_xml(Path("data/raw/entsoe/actual_load/PL/2026-11-15.xml"))
```

### Run unit tests

```bash
uv run pytest
```

Unit tests do not call the ENTSO-E API and do not need an API key; XML documents are constructed in the tests.

## 8. Data Validation

Validation happens in several layers, each raising a specific exception.

| Layer | Where | What is checked | On failure |
|---|---|---|---|
| Request parameters | `build_actual_load_params()` | Datetimes are timezone-aware; `start < end` | `ValueError` |
| HTTP | `fetch_actual_load()` | Non-2xx status codes | `httpx.HTTPStatusError` |
| XML response | `validate_actual_load_response()` | Well-formed XML; root is `GL_MarketDocument`. ENTSO-E can return an `Acknowledgement_MarketDocument` (e.g. "no matching data") with HTTP 200, so the status code alone is not sufficient. The reason text is included in the error. | `EntsoeResponseError`; the file is not saved |
| Time-series parsing | `parse_actual_load()` | At least one `TimeSeries`, `Period` and `Point`; required fields present; timezone-aware period boundaries with `start < end`; supported resolution (`PT15M`, `PT30M`, `PT60M`); supported `curveType`; integer positions >= 1; numeric quantities; no point extends beyond its period | `EntsoeResponseError` |
| Data quality | `validate_load_records()` | Dataset not empty; load values finite and non-negative; interval start before end; no duplicate intervals | `DataQualityError` |

**Interval calculation.** Each point's interval is `period_start + (position - 1) * resolution`. All timestamps are converted to UTC.

**Duplicate detection.** A duplicate is two records with the same `(interval_start_utc, interval_end_utc)`. Records carry no bidding-zone or series identifier, so overlapping intervals from different `TimeSeries` in one response are also reported as duplicates.

**Assumptions:**

- One input file contains a single logical load series for one bidding zone.
- A `TimeSeries` without a `curveType` element is treated as `A01`.
- Validation stops at the first failure and reports it; invalid records are not filtered out or corrected.
- Records are neither sorted nor modified; the DataFrame keeps document order.

## 9. Testing

```bash
uv run pytest            # run all unit tests
uv run ruff check .      # lint
uv run ruff format .     # format
```

There are 37 unit tests in `tests/unit/`, covering request parameter building, response validation, raw storage, parsing, data quality checks, DataFrame conversion and the local processing flow. The HTTP call in `fetch_actual_load()` is not covered by unit tests. Ruff runs with its default configuration.

## 10. Roadmap

- [x] ENTSO-E API client for Actual Total Load
- [x] Detection of error documents returned with HTTP 200
- [x] Write-once raw XML storage
- [x] XML time-series parser with UTC intervals
- [x] Data quality checks
- [x] Pandas DataFrame conversion and local processing script
- [ ] Parquet export
- [ ] Idempotent processing and historical backfill
- [ ] Docker and CI/CD
- [ ] Apache Airflow orchestration
- [ ] Google Cloud Storage
- [ ] BigQuery
- [ ] dbt transformations

## 11. Limitations

- **Single logical series.** Records do not store bidding zone or series identifiers. Data from several zones or independent series must not be combined before validation.
- **Limited `curveType` support.** Only `A01` (one point per interval) is supported. `A03` (points omitted when the value does not change) is rejected rather than expanded.
- **No automatic gap filling.** Missing intervals are not detected or filled; the data is processed as delivered.
- **Fixed fetch parameters.** `manual_fetch.py` has the date range and bidding zone set in the code; there is no command-line interface for them yet.
- **Single file at a time.** There is no batch processing, scheduling, retry logic or persistent output format yet. The DataFrame is only printed by the inspection script.
- **Not yet implemented:** all items marked as planned in the roadmap.
