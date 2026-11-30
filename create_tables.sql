-- Hourly air quality in Marseille (source: Open-Meteo)
CREATE TABLE IF NOT EXISTS air_quality (
    measured_at TIMESTAMP PRIMARY KEY,  -- hour in UTC
    pm10 REAL,                          -- µg/m³
    pm2_5 REAL,                         -- µg/m³
    no2 REAL                            -- µg/m³
);

-- Hourly weather in Marseille (source: Open-Meteo)
CREATE TABLE IF NOT EXISTS weather (
    measured_at TIMESTAMP PRIMARY KEY,  -- hour in UTC
    temperature REAL,                   -- °C
    wind_speed REAL,                    -- km/h
    wind_direction REAL,                -- degrees
    precipitation REAL                  -- mm
);