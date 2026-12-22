# src/main.py
import json
from pathlib import Path
from storage import (
    append_record_csv,
    count_low_water_recursive,
    parse_sensor_record,
)

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "water_log.csv"


def prompt_alert_threshold(default_pct=25.0):
    """透過 CLI 讀取並驗證低水位告警百分比門檻（0 ~ 100）。"""
    while True:
        try:
            raw = input(f"請輸入低水位告警門檻 %（直接按 Enter 套用 {default_pct:.1f}%）：").strip()
            if raw == "":
                return float(default_pct)
            value = float(raw)
            if 0.0 < value < 100.0:
                return value
            print("請輸入介於 0 到 100 之間的數字。")
        except ValueError:
            print("格式錯誤，請輸入有效數值（例如 25 或 30.5）。")


def format_record_line(record):
    """將單筆感測紀錄格式化為含小數精度控制的文字摘要。"""
    water = record["water_pct"]
    temp = record["temp_c"]
    water_text = f"{water:.1f}%" if isinstance(water, (int, float)) else "讀取失敗"
    temp_text = f"{temp:.1f}°C" if isinstance(temp, (int, float)) else "讀取失敗"
    flag = "低水位告警" if record["low_water"] else "正常"
    return (
        f"[{record['timestamp']}] 水量: {water_text} | "
        f"環境溫度: {temp_text} ({record['dht_status']}) | 狀態: {flag}"
    )


def main():
    """電腦端主程式：設定門檻、批次處理 JSON 讀數並寫入 CSV。"""
    alert_pct = prompt_alert_threshold()

    # 內建測試批次（含你實測的 DHT11 濕度異常過濾與超音波缺水情境）
    sample_payloads = [
        '{"distance_cm": 5.2, "water_pct": 80.0, "temp_c": 25.0, "dht_status": "humidity_fault_ignored", "muted": false}',
        '{"distance_cm": 8.9, "water_pct": 18.3, "temp_c": 25.5, "dht_status": "humidity_fault_ignored", "muted": false}',
        '{"distance_cm": null, "water_pct": null, "temp_c": 25.0, "dht_status": "humidity_fault_ignored", "muted": false}',
    ]

    history = []
    for raw_json in sample_payloads:
        try:
            data = json.loads(raw_json)
            record = parse_sensor_record(data, alert_pct=alert_pct)
            history.append(record)
            append_record_csv(DEFAULT_CSV, record)
            print(format_record_line(record))
        except (json.JSONDecodeError, ValueError) as exc:
            print(f"略過異常資料：{exc}")

    low_count = count_low_water_recursive(history)
    print(f"共處理 {len(history)} 筆資料，低水位告警 {low_count} 次，已存檔至 {DEFAULT_CSV}")


if __name__ == "__main__":
    main()
