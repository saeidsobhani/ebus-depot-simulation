CREATE TABLE IF NOT EXISTS bus_telemetry (
    id            SERIAL PRIMARY KEY,
    bus_id        VARCHAR(10)  NOT NULL,
    recorded_at   TIMESTAMPTZ  NOT NULL,
    soc_percent   NUMERIC(5,1),
    power_kw      NUMERIC(6,1),
    voltage_v     NUMERIC(6,1),
    current_a     NUMERIC(6,1),
    temperature_c NUMERIC(5,1),
    status        VARCHAR(20),
    received_at   TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bus_telemetry_bus_id      ON bus_telemetry (bus_id);
CREATE INDEX IF NOT EXISTS idx_bus_telemetry_recorded_at ON bus_telemetry (recorded_at DESC);

CREATE OR REPLACE VIEW latest_bus_status AS
SELECT DISTINCT ON (bus_id)
    bus_id, recorded_at, soc_percent, power_kw, status
FROM bus_telemetry
ORDER BY bus_id, recorded_at DESC;
