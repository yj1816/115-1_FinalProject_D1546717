# MQTT Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546717/aita/esp32/dht11` | ESP32 → Broker → Node-RED | `{"distance_cm":5.9,"water_pct":68.3,"temp_c":null,"dht_status":"sensor_read_error","low_water":false,"muted":false}` | 0 | 否 | 每 5 秒上報一次水位與狀態 |
| `D1546717/aita/esp32/cmd` | Dashboard → Broker → ESP32 | `mute` / `unmute` | 1 | 是 | 遠端靜音控制指令 |

## 參數選擇與失效處理說明
- **命名與 Retain 策略**：配合課程 Broker 權限以學號 `D1546717` 為前綴；即時感測資料不保留舊值（避免誤判裝置在線），控制指令設為 Retain 供重連同步靜音狀態。
- **失效處理**：Wi-Fi 斷線時自動重置網卡重連；超音波逾時回傳 `null`；DHT11 濕度異常（鎖死 `16%–17%` 或讀取逾時）自動標記並過濾，不影響主迴圈運作。
