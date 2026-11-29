# -*- coding: utf-8 -*-
"""MQTT 接收器：订阅 HAE 发来的健康 JSON，写入 health-monitor。"""

import json
import os
import threading
import time

import core

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.environ.get(
    "HEALTH_MQTT_CONFIG", os.path.join(BASE_DIR, "mqtt_config.json")
)


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def _on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        count = core.ingest(payload)
        print("mqtt ingested %d" % count, flush=True)
    except Exception as e:
        print("mqtt ingest error: %s" % e, flush=True)


def run(stop_event=None):
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print("paho-mqtt not installed", flush=True)
        return

    cfg = load_config()
    client_id = cfg.get("client_id", "pc-health")
    try:
        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION1, client_id=client_id
        )
    except (AttributeError, TypeError):
        client = mqtt.Client(client_id=client_id)

    if cfg.get("username"):
        client.username_pw_set(cfg["username"], cfg.get("password", ""))
    if cfg.get("tls"):
        client.tls_set()

    def on_connect(c, userdata, flags, rc):
        print("mqtt connected rc=%s" % rc, flush=True)
        if rc == 0:
            c.subscribe(cfg["topic"], qos=1)

    client.on_connect = on_connect
    client.on_message = _on_message
    client.reconnect_delay_set(min_delay=2, max_delay=60)

    broker = cfg["broker"]
    port = int(cfg.get("port", 8883))
    while stop_event is None or not stop_event.is_set():
        try:
            client.connect(broker, port, keepalive=60)
            client.loop_forever()
        except Exception as e:
            print("mqtt error: %s" % e, flush=True)
            time.sleep(10)


def start_background():
    if not os.path.exists(CONFIG_PATH):
        print("mqtt config not found; receiver disabled", flush=True)
        return None
    t = threading.Thread(target=run, daemon=True, name="mqtt-receiver")
    t.start()
    return t


if __name__ == "__main__":
    core.init_db()
    run()
