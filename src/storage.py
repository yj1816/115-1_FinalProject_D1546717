# src/storage.py
import csv
from datetime import datetime
from pathlib import Path

CSV_FIELDS = [
    "timestamp",
    "distance_cm",
    "water_pct",
    "temp_c",
    "dht_status",
    "low_water",
    "muted",
]


def parse_sensor_record(payload_dict, alert_pct=25.0):
    """將單筆感測 dict 整理為標準格式並判斷低水位狀態。"""
    if not isinstance(payload_dict, dict):
        raise ValueError("感測資料必須是 dict 格式")

    distance_cm = payload_dict.get("distance_cm")
    water_pct = payload_dict.get("water_pct")
    temp_c = payload_dict.get("temp_c")
    dht_status = str(payload_dict.get("dht_status", "unknown"))
    muted = bool(payload_dict.get("muted", False))

    is_low = (
        isinstance(water_pct, (int, float))
        and float(water_pct) < float(alert_pct)
    )

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "distance_cm": distance_cm,
        "water_pct": water_pct,
        "temp_c": temp_c,
        "dht_status": dht_status,
        "low_water": is_low,
        "muted": muted,
    }


def append_record_csv(csv_path, record):
    """將單筆整理後的感測紀錄附加寫入 CSV 檔案。"""
    target = Path(csv_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        file_exists = target.exists() and target.stat().st_size > 0
        with open(target, "a", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)
        return True
    except OSError as exc:
        print(f"寫入 CSV 失敗：{exc}")
        return False


def count_low_water_recursive(records, index=0):
    """遞迴走訪歷史紀錄 list，統計低水位告警發生總次數。"""
    # 明確終止條件：索引到達序列尾端時回傳 0
    if index >= len(records):
        return 0
    current = 1 if records[index].get("low_water") else 0
    return current + count_low_water_recursive(records, index + 1)
