# E-Bus Depot Simulation

A Dockerised demo stack that simulates electric bus charging telemetry, stores it in PostgreSQL, and visualises it in a live Streamlit dashboard.

## Architecture

Six services run together in a shared Docker network:

- **`bus_simulator`** — simulates 5 electric buses and publishes telemetry (SoC, power, voltage, temperature) to RabbitMQ over **MQTT (port 1883)** every 5 seconds.
- **`rabbitmq`** — acts as the message broker, receiving MQTT messages and routing them to an AMQP queue via the `amq.topic` exchange.
- **`data_consumer`** — subscribes to the AMQP queue and writes each telemetry record into PostgreSQL.
- **`postgres`** — stores all telemetry in the `bus_telemetry` table; a `latest_bus_status` view provides the most recent reading per bus.
- **`dashboard`** — a Streamlit app that queries PostgreSQL and displays live SoC, charging power, and temperature charts, refreshing every 5 seconds.
- **`nginx`** — reverse proxy that terminates TLS and exposes the dashboard on **HTTPS port 443** and the RabbitMQ management UI on **port 15671**.

## Quick Start

### 1. Generate SSL certificates (required for nginx)

```bash
mkdir -p nginx/certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/certs/myapp.key \
  -out    nginx/certs/myapp.crt \
  -subj "/CN=localhost"
```

### 2. Start the stack

```bash
docker compose up -d --build
```

### 3. Open the dashboard

- **Dashboard:** https://localhost  
- **RabbitMQ UI:** https://localhost:15671 (admin / password)

## Stopping

```bash
docker compose down          # keep volumes (data)
docker compose down -v       # also delete volumes
```
