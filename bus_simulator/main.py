import json
import os
import random
import time

import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST")
MQTT_PORT = int(os.getenv("MQTT_PORT"))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
PUBLISH_INTERVAL = int(os.getenv("PUBLISH_INTERVAL", "5"))

BUS_IDS = ["001", "002", "003", "004", "005"]

bus_state = {
    bus_id: {"soc": random.uniform(20.0, 30.0), "status": "charging"}
    for bus_id in BUS_IDS
}

def simulate_bus_data(bus_id):
    state = bus_state[bus_id]

    if state["status"] == "charging":
        state["soc"] = min(100.0, state["soc"] + random.uniform(0.1, 0.5))
        if state["soc"] >= 100.0:
            state["status"] = "idle"

    soc = round(state["soc"], 1)
    power_kw = round(random.uniform(40.0, 80.0) * (1 - soc / 200), 1) if state["status"] == "charging" else 0.0
    voltage_v = round(random.uniform(620.0, 680.0), 1)
    current_a = round((power_kw * 1000 / voltage_v) if voltage_v > 0 else 0, 1)
    temperature_c = round(random.uniform(22.0, 35.0), 1)

    return {
        "bus_id": bus_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "soc_percent": soc,
        "power_kw": power_kw,
        "voltage_v": voltage_v,
        "current_a": current_a,
        "temperature_c": temperature_c,
        "status": state["status"],
    }

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[MQTT] Connected to {MQTT_HOST}:{MQTT_PORT}")
    else:
        print(f"[MQTT] Connection failed, code {rc}")

def main():
    client = mqtt.Client(client_id="depot_simulator")
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect

    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            break
        except Exception as e:
            print(f"[MQTT] {e} — retrying in 5s...")
            time.sleep(5)

    client.loop_start()

    while True:
        for bus_id in BUS_IDS:
            data = simulate_bus_data(bus_id)
            topic = f"depot/bus/{bus_id}/data"
            client.publish(topic, json.dumps(data), qos=1)
            print(f"[{bus_id}] SoC={data['soc_percent']}% Power={data['power_kw']}kW Status={data['status']}")
        time.sleep(PUBLISH_INTERVAL)

main()
