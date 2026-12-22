# 寵物飲水提醒系統（Pet Water Alert）

以 ESP32、超音波測距、DHT11（僅取溫度）、MQTT、Node-RED 與 Python 打造的寵物低水位告警與遠端靜音系統。

## 1. 解決的情境（使用者故事）
身為〔平時需要出門上課或工作的飼主〕，我希望〔寵物水碗剩餘水量低於 25% 時，線上儀表板與系統能即時提醒，並可遠端靜音〕，因為〔避免寵物沒水喝，也避免半夜補水前持續收到告警〕。

## 2. 硬體清單（BOM）與接線對照表

| 元件名稱 | 型號 | 數量 | 接腳對應 | 電壓 |
| :--- | :--- | :---: | :--- | :---: |
| 微控制器 | ESP32 DevKit V1 | 1 | 內建 LED ➔ GPIO2 | 3.3V |
| 超音波模組 | HC-SR04 | 1 | TRIG ➔ GPIO12 / ECHO ➔ GPIO14 | 5V |
| 溫濕度模組 | DHT11（僅測溫） | 1 | DATA ➔ GPIO4 | 3.3V |
| 連接與供電 | 麵包板、杜邦線、USB 線 | 1 組 | 共地與訊號連接 | 5V |

## 3. 系統架構圖與裝置爆炸圖
![系統與網路架構圖](docs/architecture.png)
![裝置設備爆炸圖](docs/exploded_view.png)

## 4. MQTT Topic 規劃表
完整說明請見 [`docs/topics.md`](docs/topics.md)。

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546717/aita/esp32/dht11` | ESP32 → Node-RED | `{"water_pct":68.3,"low_water":false}` | 0 | 否 | 每 5 秒上報水位與狀態 |
| `D1546717/aita/esp32/cmd` | Dashboard → ESP32 | `mute` / `unmute` | 1 | 是 | 遠端靜音控制指令 |

## 5. 安裝與執行步驟
1. 同步 Python 環境並執行電腦端程式：
   ```bash
   uv sync
   uv run src/main.py
   ```
2. ESP32 端：將 `ESP32/wifi_config.example.py` 複製為 `wifi_config.py` 並填入 Wi-Fi 與 Broker 設定，與 `ESP32/pet_water.py`、`ESP32/main.py` 一併上傳至 ESP32。
3. Node-RED 端：匯入 `node-red/flow.json`，填入 Broker 帳密後按 Deploy，開啟 Dashboard 檢視水位儀表、趨勢圖與遠端靜音按鈕。

## 6. 遇到的問題與解決過程
- **DHT11 濕度感測異常**：實測濕度卡在 `16%–17%` 且哈氣無變化，改以超音波測距算水量為主、DHT11 僅取溫度並過濾異常濕度。
- **麵包板電源排中間斷開**：長麵包板上下兩半電源線未導通導致感測器逾時，將感測器與 ESP32 移至同一半邊供電解決。
- **MQTT 連線名稱限制**：Topic 與 Client ID 須以學號 `D1546717` 開頭且移除 `qos=1`，調整後連線正常。

## 7. 參考資料與 AI 使用聲明
- 參考資料：課程教材（W01–W12 Python 與 ESP32 MicroPython / Node-RED 講義）。
- AI 使用聲明：使用 AI 工具協助規劃專案架構、撰寫程式草稿、Node-RED Flow 與簡報大綱；所有硬體接線、異常門檻調整與實機測試皆由本人執行與驗證。

## 8. GitHub 儲存庫
- https://github.com

## 8. GitHub 儲存庫
- https://github.com/yj1816/115-1_FinalProject_D1546717
