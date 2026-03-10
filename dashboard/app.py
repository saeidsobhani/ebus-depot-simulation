import os
import time

import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

st.set_page_config(page_title="E-Bus Depot", layout="wide")

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT"))
PG_DB   = os.getenv("PG_DB")
PG_USER = os.getenv("PG_USER")
PG_PASS = os.getenv("PG_PASS")

@st.cache_resource
def get_connection():
    return psycopg2.connect(
        host=PG_HOST, port=PG_PORT,
        dbname=PG_DB, user=PG_USER, password=PG_PASS
    )


def query(sql):
    conn = get_connection()
    conn.autocommit = True
    return pd.read_sql(sql, conn)

def get_latest_status():
    return query("SELECT * FROM latest_bus_status ORDER BY bus_id")

def get_history(minutes=10):
    return query(f"""
        SELECT bus_id, recorded_at, soc_percent, power_kw, temperature_c
        FROM bus_telemetry
        WHERE recorded_at >= NOW() - INTERVAL '{minutes} minutes'
        ORDER BY recorded_at ASC
    """)

def get_total_rows():
    return query("SELECT COUNT(*) AS n FROM bus_telemetry")["n"].iloc[0]


STATUS_COLOR = {"charging": "🟢", "idle": "🔵", "fault": "🔴"}

st.title("🚌 E-Bus Depot — Live Charging Monitor")

latest = get_latest_status()
history = get_history()
total = get_total_rows()

cols = st.columns(4)
cols[0].metric("Buses", len(latest))
cols[1].metric("Charging", int((latest["status"] == "charging").sum()))
cols[2].metric("Idle", int((latest["status"] == "idle").sum()))
cols[3].metric("DB rows", int(total))

st.divider()

st.subheader("Current State of Charge")
bus_cols = st.columns(len(latest))

for col, (_, row) in zip(bus_cols, latest.iterrows()):
    soc = float(row["soc_percent"])
    icon = STATUS_COLOR.get(row["status"], "⚪")
    with col:
        st.markdown(f"### {icon} Bus {row['bus_id']}")
        st.progress(soc / 100)
        st.markdown(
            f"**SoC:** {soc:.1f}%  \n"
            f"**Power:** {float(row['power_kw']):.1f} kW  \n"
            f"**Status:** {row['status']}"
        )
        if row["recorded_at"]:
            st.caption(pd.Timestamp(row["recorded_at"]).strftime("%H:%M:%S"))

st.divider()

if history.empty:
    st.info("Collecting data...")
else:
    left, right = st.columns(2)

    with left:
        st.subheader("State of Charge (last 10 min)")
        fig = px.line(history, x="recorded_at", y="soc_percent", color="bus_id",
                      labels={"recorded_at": "Time", "soc_percent": "SoC (%)", "bus_id": "Bus"}, height=350)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Charging Power (last 10 min)")
        fig = px.line(history, x="recorded_at", y="power_kw", color="bus_id",
                      labels={"recorded_at": "Time", "power_kw": "Power (kW)", "bus_id": "Bus"}, height=350)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Battery Temperature")
    fig = px.line(history, x="recorded_at", y="temperature_c", color="bus_id",
                  labels={"recorded_at": "Time", "temperature_c": "Temp (°C)", "bus_id": "Bus"}, height=280)
    st.plotly_chart(fig, use_container_width=True)

st.caption("Refreshes every 5 seconds")
time.sleep(5)
st.rerun()
