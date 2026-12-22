# pet_water.py
import json
import time
import dht
import machine
import network
from umqtt.simple import MQTTClient

try:
    import wifi_config as cfg
except ImportError:
    raise RuntimeError("找不到 wifi_config.py，請先建立並填入 Wi-Fi 與 Broker 設定")

# 腳位設定（對應 Q3 接線表）
TRIG_PIN = 12
ECHO_PIN = 14
DHT_PIN = 4
BUZZER_PIN = 5

# 容器與告警預設參數（未確定碗前可隨時修改）
FULL_CM = 4.0
EMPTY_CM = 10.0
ALERT_PCT = 25.0
PUBLISH_INTERVAL_SEC = 5

# MQTT Topic 規劃（對齊課程 Broker 學號與允許子路徑）
BASE_TOPIC = f"{cfg.STUDENT_ID}/aita/esp32"
DATA_TOPIC = f"{BASE_TOPIC}/dht11".encode()
CMD_TOPIC = f"{BASE_TOPIC}/cmd".encode()
CLIENT_ID = cfg.STUDENT_ID.encode()

trig = machine.Pin(TRIG_PIN, machine.Pin.OUT)
echo = machine.Pin(ECHO_PIN, machine.Pin.IN)
trig.value(0)

dht_sensor = dht.DHT11(machine.Pin(DHT_PIN))
buzzer = machine.Pin(BUZZER_PIN, machine.Pin.OUT)
buzzer.value(0)

muted = False


def measure_distance_cm(timeout_us=30000):
    """使用超音波模組量測水面距離（公分），逾時或異常回傳 None。"""
    try:
        trig.value(0)
        time.sleep_us(2)
        trig.value(1)
        time.sleep_us(10)
        trig.value(0)

        duration_us = machine.time_pulse_us(echo, 1, timeout_us)
        if duration_us < 0:
            return None

        distance_cm = (duration_us * 0.0343) / 2.0
        if distance_cm < 2.0 or distance_cm > 400.0:
            return None
        return round(distance_cm, 1)
    except OSError:
        return None


def calc_water_percent(distance_cm, full_cm=FULL_CM, empty_cm=EMPTY_CM):
    """依滿水與空碗距離換算剩餘水量百分比（0.0 ~ 100.0）。"""
    if distance_cm is None or empty_cm <= full_cm:
        return None
    raw_pct = ((empty_cm - distance_cm) / (empty_cm - full_cm)) * 100.0
    clamped_pct = max(0.0, min(100.0, raw_pct))
    return round(clamped_pct, 1)


def read_dht_temp_only():
    """讀取 DHT11 溫度，並過濾低於規格下限（如 16%、17%）的異常濕度。"""
    try:
        dht_sensor.measure()
        temp_c = float(dht_sensor.temperature())
        raw_hum = dht_sensor.humidity()

        if raw_hum < 20 or raw_hum > 90:
            return round(temp_c, 1), "humidity_fault_ignored"
        return round(temp_c, 1), "ok"
    except OSError:
        return None, "sensor_read_error"


def connect_wifi(max_wait_sec=15):
    """連線至 Wi-Fi，失敗時回傳 False 不讓程式崩潰。"""
    wlan = network.WLAN(network.STA_IF)
    if wlan.isconnected():
        return True

    wlan.active(False)
    time.sleep(1)
    wlan.active(True)
    wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
    waited = 0
    while not wlan.isconnected() and waited < max_wait_sec:
        time.sleep(1)
        waited += 1
    return wlan.isconnected()


def on_mqtt_message(topic, msg):
    """處理來自 Node-RED Dashboard 的遠端控制指令。"""
    global muted
    command = msg.decode("utf-8").strip().lower()
    if topic == CMD_TOPIC:
        if command == "mute":
            muted = True
            buzzer.value(0)
        elif command == "unmute":
            muted = False
        elif command == "buzzer_test":
            buzzer.value(1)
            time.sleep_ms(300)
            buzzer.value(0)


def connect_mqtt():
    """建立 MQTT 連線並訂閱控制 Topic，失敗回傳 None。"""
    try:
        client = MQTTClient(
            CLIENT_ID,
            cfg.MQTT_BROKER,
            port=cfg.MQTT_PORT,
            user=cfg.MQTT_USER,
            password=cfg.MQTT_PASSWORD,
            keepalive=60,
        )
        client.set_callback(on_mqtt_message)
        client.connect()
        client.subscribe(CMD_TOPIC)
        print("MQTT 連線成功:", DATA_TOPIC)
        return client
    except Exception as exc:
        print("MQTT 連線失敗:", exc)
        return None


def update_buzzer(water_pct):
    """依剩餘水量與靜音狀態控制主動式蜂鳴器。"""
    is_low = water_pct is not None and water_pct < ALERT_PCT
    if is_low and not muted:
        buzzer.value(1)
    else:
        buzzer.value(0)
    return is_low


def run():
    """ESP32 主迴圈：定時感測、控制蜂鳴器並上報 MQTT。"""
    connect_wifi()
    client = connect_mqtt()
    last_publish = 0

    while True:
        if client is not None:
            try:
                client.check_msg()
            except Exception:
                client = None

        now = time.time()
        if now - last_publish >= PUBLISH_INTERVAL_SEC:
            last_publish = now

            distance_cm = measure_distance_cm()
            water_pct = calc_water_percent(distance_cm)
            temp_c, dht_status = read_dht_temp_only()
            low_water = update_buzzer(water_pct)

            payload = {
                "distance_cm": distance_cm,
                "water_pct": water_pct,
                "temp_c": temp_c,
                "dht_status": dht_status,
                "low_water": low_water,
                "muted": muted,
            }
            print("上報資料:", json.dumps(payload))

            if not connect_wifi():
                continue

            if client is None:
                client = connect_mqtt()

            if client is not None:
                try:
                    client.publish(DATA_TOPIC, json.dumps(payload))
                except Exception as exc:
                    print("MQTT 發布失敗:", exc)
                    client = None

        time.sleep_ms(200)


if __name__ == "__main__":
    run()
