# Mistral gagnant

Forecasting PM10 air pollution in Marseille, and answering one question:
**does the mistral really lower air pollution?**

## Context

PM10 are particles smaller than 10 micrometres, harmful to health.
This project collects air quality and weather data for Marseille every day,
stores them in PostgreSQL, forecasts tomorrow's PM10 and exposes an alert through an API.

```mermaid
flowchart LR
    A[Open-Meteo API] --> B[collect.py<br>daily, GitHub Actions]
    B --> C[(PostgreSQL<br>Neon)]
    C --> D[analysis.ipynb<br>SQL and model]
    D --> E[pm10_model.joblib]
    E --> F[api.py<br>GET /alerte]
    C --> F
```

## Database schemaresponse = requests.get(url)
data = response.json()

print(data["hourly"]["pm10"])

Two tables, one row per hour (UTC). The primary key `measured_at` prevents duplicates.

```mermaid
erDiagram
    air_quality ||--|| weather : "same hour"
    air_quality {
        timestamp measured_at PK
        real pm10
        real pm2_5
        real no2
    }
    weather {
        timestamp measured_at PK
        real temperature
        real wind_speed
        real wind_direction
        real precipitation
    }
```

The tables are linked by the hour (`measured_at`); there is no foreign key.

## Results

Data from 2025-11-17 to 2026-11-28 (377 days).

### Does the mistral really lower air pollution?

**Yes.** On mistral days, PM10 is about 40% lower than on days without strong wind.

| Type of day | Days | Average PM10 (µg/m³) |
|---|---|---|
| Mistral (north-west wind, 20 km/h or more) | 59 | **7.5** |
| Other strong wind | 22 | 11.3 |
| No strong wind | 296 | 12.7 |

A mistral day has an average wind of at least 20 km/h, blowing from the north-west for at least 12 hours.
However, the season also matters: summer is the most polluted season and has almost no mistral.

### Forecast model

Linear regression, trained on 287 days (until 2026-08-31) and tested on the next 88 days.
The days are never shuffled. The baseline is "tomorrow = today".

| | Baseline | Model |
|---|---|---|
| Mean absolute error (µg/m³) | 2.46 | **2.27** |
| False alerts (threshold 30.9) | 0 | 0 |
| Detected days (trial threshold 15) | 4 / 9 | 4 / 9 |
| False alerts (trial threshold 15) | 5 | **3** |

The model beats the baseline: its error is 7.6% lower.

**Peak threshold:** no day exceeds 50 µg/m³, so my supervisor set the threshold to 30.9 µg/m³ (the yearly maximum).
Only one day reaches it: 2026-07-16.

## Limits

- The gap with the baseline is small, and almost half of it comes from one very rainy day.
- The test period has no real peak, so peak detection cannot be measured.
- Open-Meteo data come from the CAMS model, which smooths local peaks.
- We only have one year of data, and the test period only covers autumn.
- The database stops at yesterday at best, so the API chains one-day forecasts to reach tomorrow. The error grows with the distance: 2.27 for one day, 3.13 for two days.
- Tomorrow's weather is unknown to the model. Using a weather forecast would be the next improvement.

## Project structure

| File | Role |
|---|---|
| `create_tables.sql` | Creates the two tables |
| `collect.py` | Collects the data and stores them |
| `.github/workflows/collect.yml` | Runs the collection every day |
| `logs/github_actions.log` | Logs of the scheduled runs |
| `analysis.ipynb` | SQL exploration, model and evaluation |
| `pm10_model.joblib` | Saved model |
| `api.py` | Alert API |

## How to run

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-full.txt
```

1. Create a `.env` file containing `DATABASE_URL=<your PostgreSQL connection string>`
2. Run `create_tables.sql` in your database
3. Load one year of data: `python collect.py history`
4. Start the API: `python api.py`
5. Open http://127.0.0.1:5001/alerte

Example of response:

```json
{"date": "2026-12-01", "peak": false, "predicted_pm10": 13.1}
```

If the database is unavailable, the API answers with code 503:

```json
{"error": "Database unavailable, please try again later"}
```