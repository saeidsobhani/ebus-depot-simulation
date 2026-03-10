import json
import os
import time

import pika
import psycopg2

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT"))
PG_DB   = os.getenv("PG_DB")
PG_USER = os.getenv("PG_USER")
PG_PASS = os.getenv("PG_PASS")

AMQP_EXCHANGE    = "amq.topic"
AMQP_QUEUE       = "bus_telemetry_queue"
AMQP_ROUTING_KEY = "depot.bus.#"

def connect_postgres():
    while True:
        try:
            conn = psycopg2.connect(
                host=PG_HOST, port=PG_PORT,
                dbname=PG_DB, user=PG_USER, password=PG_PASS
            )
            conn.autocommit = True
            print(f"[DB] Connected to {PG_HOST}/{PG_DB}")
            return conn
        except Exception as e:
            print(f"[DB] {e} — retrying in 3s...")
            time.sleep(3)


def connect_rabbitmq():
    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS),
        heartbeat=60,
    )
    while True:
        try:
            conn = pika.BlockingConnection(params)
            print(f"[AMQP] Connected to {RABBITMQ_HOST}:{RABBITMQ_PORT}")
            return conn
        except Exception as e:
            print(f"[AMQP] {e} — retrying in 3s...")
            time.sleep(3)


def insert_telemetry(pg_conn, data):
    sql = """
        INSERT INTO bus_telemetry
            (bus_id, recorded_at, soc_percent, power_kw, voltage_v,
             current_a, temperature_c, status)
        VALUES
            (%(bus_id)s, %(timestamp)s, %(soc_percent)s, %(power_kw)s,
             %(voltage_v)s, %(current_a)s, %(temperature_c)s, %(status)s)
    """
    with pg_conn.cursor() as cur:
        cur.execute(sql, data)


def main():
    pg_conn = connect_postgres()
    mq_conn = connect_rabbitmq()
    channel = mq_conn.channel()

    channel.queue_declare(queue=AMQP_QUEUE, durable=True)
    channel.queue_bind(exchange=AMQP_EXCHANGE, queue=AMQP_QUEUE, routing_key=AMQP_ROUTING_KEY)
    print(f"[AMQP] Listening on '{AMQP_QUEUE}'")

    def on_message(ch, method, properties, body):
        try:
            data = json.loads(body)
            insert_telemetry(pg_conn, data)
            ch.basic_ack(delivery_tag=method.delivery_tag)
            print(f"[DB] bus={data['bus_id']} SoC={data['soc_percent']}%")
        except Exception as e:
            print(f"[ERROR] {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=AMQP_QUEUE, on_message_callback=on_message)
    channel.start_consuming()

main()
