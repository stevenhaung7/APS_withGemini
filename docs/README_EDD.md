# Sprint 1-2: EDD 排序與拆單邏輯 - 使用指南

## 📚 快速開始

### 基本用法

```python
from main import run_single_simulation

# 執行模擬（自動應用 EDD 排序）
kpi = run_single_simulation(
    config_file='aps_data.json',
    carrier_count=15,
    jig_count=15,
    simulation_days=10,
    forced_batch_size=5000  # 批量大小
)

print(f"完成批次: {kpi['completed_orders']}")
print(f"總產出: {kpi['total_throughput']}")
```

### 手動使用 EDD 排序

```python
from main import prepare_production_queue
import json

# 載入訂單
config = json.load(open('aps_data.json', 'r', encoding='utf-8'))

# 方案 1: 僅排序，不拆單
sorted_orders = prepare_production_queue(config['orders'], forced_batch_size=None)

# 方案 2: 排序 + 拆單
batch_queue = prepare_production_queue(config['orders'], forced_batch_size=3000)

# 查看結果
for batch in batch_queue[:5]:
    print(f"{batch['order_id']}: {batch['quantity']} 個, 交期 D{batch['due_date_day']}")
```

## 🧪 測試程式

### 1. 快速驗證
```bash
python quick_verify.py
```
驗證 EDD 排序與拆單邏輯是否正確。

### 2. 完整測試
```bash
python test_edd.py
```
執行單元測試，驗證排序規則和拆單數量。

### 3. 整合測試
```bash
python test_simulation.py
```
執行完整模擬，驗證系統整合。

### 4. 功能示範
```bash
python demo_edd.py
```
展示完整的 EDD 排序與拆單流程，含結果分析。

## 📋 核心函式說明

### `prepare_production_queue(orders, forced_batch_size=None)`

準備生產批次佇列（應用 EDD 排序與拆單）。

**參數:**
- `orders` (List[Dict]): 原始訂單列表
- `forced_batch_size` (int, optional): 強制批量大小。若為 None 則不拆單。

**返回:**
- `List[Dict]`: 排序並拆分後的批次佇列

**範例:**
```python
batch_queue = prepare_production_queue(orders, forced_batch_size=5000)
```

**批次物件結構:**
```python
{
    'order_id': 'WO-001_B1',           # 批次 ID
    'batch_id': 'WO-001_B1',           # 批次 ID（同上）
    'original_order_id': 'WO-001',    # 原始訂單編號
    'product_id': 'PROD_SB_MODEL_X',  # 產品編號
    'quantity': 5000,                  # 批次數量
    'due_date_day': 5,                 # 交期（繼承自原訂單）
    'priority': 5,                     # 優先級（繼承自原訂單）
    'batch_number': 1,                 # 全域批次編號
    'sub_batch_index': 1,              # 子批次序號
    'total_sub_batches': 4             # 該訂單總拆分批次數
}
```

### `run_single_simulation(..., forced_batch_size=None)`

執行單次模擬（自動應用 EDD 排序）。

**新增參數:**
- `forced_batch_size` (int, optional): 強制批量大小

**內部流程:**
1. 載入配置與訂單
2. 調用 `prepare_production_queue()` 準備 EDD 批次佇列
3. 建立模擬系統
4. 執行模擬（傳入批次佇列）
5. 回傳 KPI

## 🎯 EDD 排序規則

訂單依以下順序排序：
1. **主鍵**: `due_date_day` (交期日，由小到大)
2. **次鍵**: `priority` (優先級，由小到大)

**範例:**
```
原始訂單:
  WO-001: D5, P5
  WO-002: D6, P3
  WO-003: D6, P5
  WO-004: D10, P5

排序後:
  1. WO-001 (D5, P5)
  2. WO-002 (D6, P3)  ← 同交期，優先級較高
  3. WO-003 (D6, P5)
  4. WO-004 (D10, P5)
```

## 🔄 拆單邏輯

### 拆分規則
- 按照 `forced_batch_size` 將訂單拆分為多個子批次
- 最後一個批次可能小於 `forced_batch_size`
- 每個子批次繼承原訂單的所有屬性

### 命名規則
```
原訂單 ID: WO-001
批次 1: WO-001_B1
批次 2: WO-001_B2
批次 3: WO-001_B3
...
```

### 範例
```python
# 訂單: 20,000 個，批量: 3,000
# 結果: 7 個批次
#   WO-001_B1: 3,000
#   WO-001_B2: 3,000
#   WO-001_B3: 3,000
#   WO-001_B4: 3,000
#   WO-001_B5: 3,000
#   WO-001_B6: 3,000
#   WO-001_B7: 2,000  ← 最後一批
```

## 📊 模擬行為

### 優先生產順序
模擬器嚴格按照 EDD 批次佇列的順序生產：
1. 優先處理交期最早的訂單
2. 同交期則優先處理優先級高的
3. 同一訂單的子批次依序生產

### 實測結果
```
測試場景: 批量 3000, 模擬 10 天

訂單清單:
  WO-001: 20,000 個, D5  → 7 批次
  WO-002: 15,000 個, D6  → 5 批次
  WO-003: 30,000 個, D10 → 10 批次
  WO-004: 10,000 個, D12 → 4 批次

完成情況:
  ✓ WO-001: 完成 6/7 批次 (85%)
  - WO-002: 0/5 (尚未開始)
  - WO-003: 0/10 (尚未開始)
  - WO-004: 0/4 (尚未開始)
```

## 🔍 結果追溯

每個完成的批次都保留完整的追溯資訊：

```python
results_df = kpi['results_dataframe']

for _, row in results_df.iterrows():
    batch_id = row['batch_id']         # 例: WO-001_B1
    
    # 可從 batch_id 解析出原訂單
    original_order = batch_id.split('_B')[0]  # WO-001
    sub_batch_num = batch_id.split('_B')[1]   # 1
```

## 💡 進階技巧

### 批次分組統計
```python
from collections import defaultdict

# 按原訂單分組
batches_by_order = defaultdict(list)
for batch in batch_queue:
    batches_by_order[batch['original_order_id']].append(batch)

# 統計每個訂單的批次數
for order_id, batches in batches_by_order.items():
    print(f"{order_id}: {len(batches)} 個批次")
```

### 自訂排序規則
```python
# 如需修改排序規則，編輯 prepare_production_queue() 中的排序鍵：
sorted_orders = sorted(orders, key=lambda x: (
    x.get('due_date_day', 999),  # 主鍵: 交期
    x.get('priority', 5),         # 次鍵: 優先級
    # 可新增更多排序鍵...
))
```

## 📖 相關文件

- **SPRINT_1-2_REPORT.md**: 完整的實作報告與技術文件
- **aps_data.json**: 配置檔案範例

## ⚠️ 注意事項

1. **批量大小建議**: 
   - 太小（<1000）: 換線次數過多，效率低
   - 太大（>20000）: 單批次製造週期過長，可能超過交期

2. **交期設定**: 
   - `due_date_day` 必須 > 0
   - 建議設定合理的交期間隔以便觀察優先順序效果

3. **模擬時長**: 
   - 確保 `simulation_days` 足夠完成至少部分批次
   - 建議根據批次數量調整模擬天數

## 🚀 下一步

Sprint 1-2 完成後，系統已支援：
- ✅ EDD 排序規則
- ✅ 拆單邏輯
- ✅ 交期優先生產

後續可擴展的功能：
- [ ] 其他排程規則（SPT, LPT, CR）
- [ ] 動態批量調整
- [ ] 延遲分析與報警
- [ ] 甘特圖視覺化

---

**版本**: Sprint 1-2  
**更新日期**: 2025-11-22  
**狀態**: ✅ 已完成並測試通過
