import os 
from datetime import date, timedelta

import joblib
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from flask import Flask, jsonify

load_dotenv()

FEATURES = ["pm10", "wind_speed", "temperature", 
            "precipitation", "pm10_yesterday"]
THRESHOLD = 30.9

SQL = """
    -- Last two days: one row per day
    WITH daily_air AS (
        SELECT DATE(measured_at) AS day, AVG(pm10) AS pm10
        FROM air_quality
        GROUP BY day
    ),
    daily_weather AS (
        SELECT DATE(measured_at) AS day,
               AVG(wind_speed) AS wind_speed,
               AVG(temperature) AS temperature,
               SUM(precipitation) AS precipitation
        FROM weather
        GROUP BY day
    )
    SELECT a.day, a.pm10, w.wind_speed, w.temperature, w.precipitation
    FROM daily_air AS a
    JOIN daily_weather AS w ON a.day = w.day
    ORDER BY a.day DESC
    LIMIT 2;
"""

app = Flask(__name__)
model = joblib.load("pm10_model.joblib")

def read_last_two_days():
    connection = psycopg2.connect(os.getenv("DATABASE_URL"),
connect_timeout=5)
    with connection.cursor() as cursor:
        cursor.execute(SQL)
        rows = cursor.fetchall()
    connection.close()
    return rows

@app.route("/alerte")
def get_alerte():
    try:
        last_row, previous_row = read_last_two_days()
    except psycopg2.Error as error:
        print(f"Database error: {error}")
        return jsonify({"error": "Database unavailable, please try again later"}), 503
    last_day, pm10, wind_speed, temperature, precipitation = last_row
    pm10_yesterday = previous_row[1]

    tomorrow = date.today() + timedelta(days=1)
    forecast_day = last_day

    while forecast_day < tomorrow:
        features = pd.DataFrame(
            [[pm10, wind_speed, temperature, precipitation, pm10_yesterday]],
            columns=FEATURES,
        )
        prediction = max(model.predict(features)[0], 0)  # PM10 cannot be negative
        pm10_yesterday = pm10
        pm10 = prediction
        forecast_day += timedelta(days=1)

    predicted_pm10 = round(float(prediction), 1)

    return jsonify({
        "date": str(forecast_day),        
        "predicted_pm10": predicted_pm10,
        "peak": predicted_pm10 >= THRESHOLD,
    })

if __name__ == "__main__":
    print(" * Forecast: http://127.0.0.1:5001/alerte")
    app.run(port=5001)