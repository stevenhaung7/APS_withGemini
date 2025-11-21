# FLOW 製程邏輯修正說明

## 問題描述

**發現問題**: 原始模擬將連續流水線（如過爐、冷卻帶）當作批次處理，導致時間計算嚴重高估。

### 錯誤案例
以 **爐後冷卻** 為例（167 張大板）：
- **錯誤計算**: 25分鐘/張 × 167張 = **4175分鐘** (69.6小時)
- **實際狀況**: 這是連續輸送帶，不是單一烤箱！

---

## 解決方案

### 1. 新增製程類型屬性

在 `aps_data.json` 的 `routes.steps` 中新增 `process_type` 屬性：

```json
{
  "step_name": "波峰焊",
  "process_type": "FLOW",  // 新增：製程類型
  "process_time_per_unit_min": 8,
  "cycle_time_per_unit_min": 1.5  // 新增：節拍時間
}
```

### 2. 定義兩種製程類型

| 製程類型 | 說明 | 計算公式 | 範例 |
|---------|------|---------|------|
| **BATCH** | 批次處理<br>(如壓合機) | `setup + (數量 × 單位時間)` | 壓合每張板都需要完整時間 |
| **FLOW** | 連續流水線<br>(如過爐、冷卻) | `setup + 第一片時間 + (數量-1) × 節拍時間` | 第一片進入後，後續片以節拍間隔產出 |

### 3. 修正計算邏輯

#### 修正前 (錯誤)
```python
# 所有步驟都當作批次處理
total_time = process_time_per_unit * num_large_boards
```

#### 修正後 (正確)
```python
process_type = step.get('process_type', 'BATCH')

if process_type == 'FLOW':
    # 連續流水線：第一片完整時間 + 後續片節拍時間
    cycle_time = step.get('cycle_time_per_unit_min', process_time_per_unit * 0.2)
    total_time = process_time_per_unit + (num_large_boards - 1) * cycle_time
else:
    # 批次處理：每片都需要完整時間
    total_time = process_time_per_unit * num_large_boards
```

---

## 修正效果對比

### 案例：167 張大板 (2500 個小板)

#### 波峰焊 (FLOW)
- **參數設定**:
  - 換線時間: 45 分鐘
  - 單片處理時間: 8 分鐘/張
  - 節拍時間: 1.5 分鐘/張

| 計算方式 | 公式 | 結果 |
|---------|------|------|
| ❌ 舊邏輯 | `45 + (8 × 167)` | **1381 分鐘** (23.0 小時) |
| ✅ 新邏輯 | `45 + 8 + (166 × 1.5)` | **302 分鐘** (5.0 小時) |
| **改善** | - | **節省 1079 分鐘** (78.1%) |

#### 爐後冷卻 (FLOW)
- **參數設定**:
  - 換線時間: 0 分鐘
  - 單片處理時間: 25 分鐘/張
  - 節拍時間: 2.0 分鐘/張

| 計算方式 | 公式 | 結果 |
|---------|------|------|
| ❌ 舊邏輯 | `0 + (25 × 167)` | **4175 分鐘** (69.6 小時) |
| ✅ 新邏輯 | `0 + 25 + (166 × 2.0)` | **357 分鐘** (6.0 小時) |
| **改善** | - | **節省 3818 分鐘** (91.4%) |

#### 總計改善

| 項目 | 舊邏輯 | 新邏輯 | 改善 |
|------|--------|--------|------|
| **總時間** | 5556 分鐘<br>(92.6 小時 ≈ 3.86 天) | 659 分鐘<br>(11.0 小時 ≈ 0.46 天) | **88.1%** |
| **產能提升** | - | - | **8.4 倍** |

---

## 物理邏輯說明

### FLOW 製程的實際運作

以 **爐後冷卻輸送帶** 為例：

```
時間軸：
0分    第1片進入冷卻帶 →
2分    第2片進入冷卻帶 → 第1片還在冷卻中
4分    第3片進入冷卻帶 → 第1、2片還在冷卻中
...
25分   第1片完成冷卻，離開輸送帶 ✓
27分   第2片完成冷卻，離開輸送帶 ✓
29分   第3片完成冷卻，離開輸送帶 ✓
...
357分  第167片完成冷卻，離開輸送帶 ✓
```

**關鍵特性**:
- **並行處理**: 多片板同時在輸送帶上冷卻
- **節拍產出**: 每 2 分鐘產出一片（節拍時間）
- **總耗時**: 第一片完整時間 (25分) + 後續 166 片 × 節拍 (2分) = 357 分

### BATCH 製程的實際運作

以 **壓合機** 為例（假設）：

```
時間軸：
0分    壓合第1片，30分鐘後完成 →
30分   第1片完成 ✓，開始壓合第2片 →
60分   第2片完成 ✓，開始壓合第3片 →
...
5010分 第167片完成 ✓
```

**關鍵特性**:
- **序列處理**: 一次只能處理一片
- **完整時間**: 每片都需要完整的處理時間
- **總耗時**: 數量 × 單位時間

---

## 配置檔案修改

### aps_data.json

```json
{
  "routes": [
    {
      "product_id": "PROD_LARGE_BOARD_X",
      "steps": [
        {
          "step_seq": 20,
          "step_name": "波峰焊",
          "resource_id": "RES_FURNACE_01",
          "setup_time_min": 45,
          "process_time_per_unit_min": 8,
          "cycle_time_per_unit_min": 1.5,  // ⭐ 新增
          "required_auxiliary": "RES_CARRIER_POOL",
          "process_type": "FLOW",  // ⭐ 新增
          "description": "連續流水線：總時間 = setup + 第一片時間 + (數量-1) × 節拍時間"
        },
        {
          "step_seq": 30,
          "step_name": "爐後冷卻",
          "resource_id": "COOLING_AREA",
          "setup_time_min": 0,
          "process_time_per_unit_min": 25,
          "cycle_time_per_unit_min": 2.0,  // ⭐ 新增
          "required_auxiliary": "RES_CARRIER_POOL",
          "process_type": "FLOW",  // ⭐ 新增
          "description": "連續冷卻：總時間 = setup + 第一片時間 + (數量-1) × 節拍時間"
        }
      ]
    }
  ]
}
```

### simulation_model.py

修改 `process_batch()` 函式中的加工時間計算邏輯：

```python
# 執行加工時間（依據製程類型計算）
process_type = step.get('process_type', 'BATCH')  # 預設為 BATCH

if process_type == 'FLOW':
    # 連續流水線：第一片需要完整時間，後續片僅需節拍時間
    cycle_time = step.get('cycle_time_per_unit_min', process_time_per_unit * 0.2)
    if num_large_boards > 0:
        total_process_time = process_time_per_unit + (num_large_boards - 1) * cycle_time
        print(f"  執行加工 (連續流): 第一片 {process_time_per_unit} 分 + "
              f"{num_large_boards-1} 片 × {cycle_time} 分/片 = {total_process_time:.1f} 分鐘")
    else:
        total_process_time = 0
else:
    # 批次製程：每片都需要完整時間
    total_process_time = process_time_per_unit * num_large_boards
    print(f"  執行加工 (批次): {process_time_per_unit} 分鐘/張 × "
          f"{num_large_boards} 張 = {total_process_time} 分鐘")

if total_process_time > 0:
    yield self.env.timeout(total_process_time)
```

---

## 驗證結果

### 執行 `verify_flow_logic.py`
```bash
python verify_flow_logic.py
```

**輸出**:
```
舊邏輯總時間: 5556.0 分鐘 (92.6 小時 ≈ 3.86 天)
新邏輯總時間: 659.0 分鐘 (11.0 小時 ≈ 0.46 天)

總時間節省: 4897.0 分鐘 (81.6 小時)
總改善率: 88.1%

✅ FLOW 製程邏輯驗證完成！
```

### 執行 `test_flow_fix.py`
```bash
python test_flow_fix.py
```

**輸出**:
```
[0.0] Step 20: 波峰焊
  執行加工 (連續流): 第一片 8 分 + 166 片 × 1.5 分/片 = 257.0 分鐘

[302.0] Step 30: 爐後冷卻
  執行加工 (連續流): 第一片 25 分 + 166 片 × 2.0 分/片 = 357.0 分鐘

[659.0] 完成訂單 TEST-FLOW-001
  總耗時: 659.0 分鐘

✅ 時間計算正確！FLOW 製程邏輯修正成功！
```

---

## 參數調整建議

### cycle_time_per_unit_min 設定指南

| 製程 | 單片時間 | 建議節拍時間 | 比例 | 說明 |
|------|---------|-------------|------|------|
| 波峰焊 | 8 分 | 1.5 分 | 18.8% | 快速連續過爐 |
| 冷卻帶 | 25 分 | 2.0 分 | 8.0% | 長距離並行冷卻 |

**調整原則**:
- 節拍時間 = 輸送帶速度的倒數
- 通常為單片時間的 10%-20%
- 越長的流水線，節拍時間比例越小

---

## 未來擴展

### 1. 壓合步驟 (如有)

如果有壓合步驟，應設定為 `BATCH` 類型：

```json
{
  "step_name": "散熱片壓合",
  "process_type": "BATCH",  // 批次處理
  "process_time_per_unit_min": 30
  // 不需要 cycle_time_per_unit_min
}
```

### 2. 混合型製程

某些步驟可能需要更複雜的模型：
- **批內並行**: 如多腔壓合機（一次壓多片，但仍為批次）
- **流水線批次**: 如分段烤箱（批次進入，但內部流動）

可在未來版本中擴展 `process_type` 為：
- `FLOW`: 連續流水線
- `BATCH`: 單件批次
- `PARALLEL_BATCH`: 批內並行
- `STAGED_FLOW`: 分段流水線

---

## 重要提醒

### ⚠️ 節拍時間的物理意義

`cycle_time_per_unit_min` 不是「單片加工時間」，而是「產出間隔時間」：

```
❌ 錯誤理解: 每片花 1.5 分鐘加工
✅ 正確理解: 每 1.5 分鐘產出一片（因為多片同時在輸送帶上）
```

### 📊 驗證方法

修改參數後，務必檢查：
1. **單批次總時間** 是否合理（不應超過數天）
2. **產能** 是否符合實際（每天能完成多少訂單）
3. **資源利用率** 是否正常（瓶頸資源應接近 100%）

---

## 修改檔案清單

| 檔案 | 修改內容 | 行數 |
|------|---------|------|
| `aps_data.json` | 新增 `process_type` 和 `cycle_time_per_unit_min` | 69-90 |
| `simulation_model.py` | 修改 `process_batch()` 加工時間計算邏輯 | 157-176 |
| `verify_flow_logic.py` | 新增驗證腳本 | (新檔案) |
| `test_flow_fix.py` | 新增測試腳本 | (新檔案) |
| `FLOW_PROCESS_FIX.md` | 本文檔 | (新檔案) |

---

**修正完成時間**: 2025-11-22  
**驗證狀態**: ✅ 通過  
**改善效果**: 總時間從 3.86 天降至 0.46 天 (88.1% 改善)
