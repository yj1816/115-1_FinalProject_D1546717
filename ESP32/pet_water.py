import json
import time
import dht
import machine
import network
from umqtt.simple import MQTTClient
import wifi_config

TRIG_PIN = 12
ECHO_PIN = 14
DHT_PIN = 4

FULL_WATER_CM = 4.0
EMPTY_WATER_CM = 10.0
LOW_WATER_THRESHOLD = 25.0
PUBLISH_INTERVAL_SEC = 5

CLIENT_ID = wifi_config.STUDENT_ID.encode()
TOPIC_STATE = (wifi_config.STUDENT_ID + "/aita/esp32/sensor").encode()
TOPIC_CMD = (wifi_config.STUDENT_ID + "/aita/esp32/cmd").encode()

trig = machine.Pin(TRIG_PIN, machine.Pin.OUT)
echo = machine.Pin(ECHO_PIN, machine.Pin.IN)
dht_sensor = dht.DHT11(machine.Pin(DHT_PIN))

muted = False
low_water_active = False

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return wlan
    print("連線 Wi-Fi 中...")
    wlan.connect(wifi_config.WIFI_SSID, wifi_config.WIFI_PASSWORD)
    for _ in range(30):
        if wlan.isconnected():
            print("Wi-Fi 已連線:", wlan.ifconfig()[0])
            return wlan
        time.sleep(0.5)
    raise RuntimeError("Wi-Fi 連線逾時")

def measure_distance_cm():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        duration = machine.time_pulse_us(echo, 1, 30000)
        if duration < 0:
            return None
        return round((duration * 0.0343) / 2, 1)
    except OSError:
        return None

def calc_water_percent(distance_cm):
    if distance_cm is None:
        return None
    span = EMPTY_WATER_CM - FULL_WATER_CM
    if span <= 0:
        return 0.0
    pct = ((EMPTY_WATER_CM - distance_cm) / span) * 100.0
    pct = max(0.0, min(100.0, pct))
    return round(pct, 1)

def read_dht_temp_only():
    try:
        dht_sensor.measure()
        temp_c = dht_sensor.temperature()
        hum = dht_sensor.humidity()
        if hum < 20:
            return temp_c, "humidity_fault_ignored"
        return temp_c, "ok"
    except OSError:
        return None, "sensor_read_error"

def on_mqtt_message(topic, msg):
    global muted
    print("收到遠端指令:", topic, msg)
    command = msg.decode("utf-8").strip().lower()
    if command == "mute":
        muted = True
    elif command == "unmute":
        muted = False

def connect_mqtt():
    client = MQTTClient(
        client_id=CLIENT_ID,
        server=wifi_config.MQTT_BROKER,
        port=wifi_config.MQTT_PORT,
        user=wifi_config.MQTT_USER,
        password=wifi_config.MQTT_PASSWORD,
        keepalive=60,
    )
    client.set_callback(on_mqtt_message)
    client.connect()
    client.subscribe(TOPIC_CMD)
    print("MQTT 已連線並訂閱:", TOPIC_CMD)
    return client

def run():
    global low_water_active
    connect_wifi()
    client = connect_mqtt()

    while True:
        try:
            client.check_msg()
            dist = measure_distance_cm()
            water_pct = calc_water_percent(dist)
            temp_c, dht_status = read_dht_temp_only()

            if water_pct is not None:
                low_water_active = water_pct < LOW_WATER_THRESHOLD

            payload = {
                "distance_cm": dist,
                "water_pct": water_pct,
                "temp_c": temp_c,
                "dht_status": dht_status,
                "low_water": low_water_active,
                "muted": muted,
            }
            client.publish(TOPIC_STATE, json.dumps(payload))
            print("上報資料:", payload)
        except Exception as err:
            print("通訊或感測異常，準備重連:", err)
            time.sleep(2)
            try:
                connect_wifi()
                client = connect_mqtt()
            except Exception as re_err:
                print("重連失敗:", re_err)

        time.sleep(PUBLISH_INTERVAL_SEC)

if __name__ == "__main__":
    run()
