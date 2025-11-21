# APS 智慧排程系統 (Advanced Planning & Scheduling)

伺服器電源模組製造排程優化系統，使用 SimPy 離散事件模擬與 EPQ 批量優化理論。

## 📋 專案簡介

本系統針對伺服器電源模組小板製造流程，進行生產排程優化。主要功能包含：

- **離散事件模擬** (SimPy)：模擬波峰焊與爐後冷卻的連續流製程
- **EDD 排程規則** (Earliest Due Date)：按交期優先順序排程
- **批量優化** (EPQ)：平衡換線成本與庫存持有成本
- **資源管理**：載具與治具資源的動態調度
- **參數掃描**：多維度實驗找出最佳配置

## 🗂️ 專案結構

```
APS_withGemini/
├── main.py                    # 主程式：優化實驗執行
├── simulation_model.py        # SimPy 模擬核心
├── dashboard.py               # Streamlit 視覺化儀表板
├── aps_data.json              # 系統配置檔案
├── optimization_results.csv   # 優化實驗結果
├── simulation_results.csv     # 工單模擬明細
├── result_chart.png           # 結果視覺化圖表
├── docs/                      # 📚 文件資料夾
│   ├── README_EDD.md          # EDD 排程說明
│   ├── FLOW_PROCESS_FIX.md    # FLOW 製程邏輯修正
│   ├── GRID_SEARCH_GUIDE.md   # 網格搜尋指南
│   ├── SPRINT_1-2_REPORT.md   # Sprint 完成報告
│   └── UTF8_ENCODING_FIX.md   # UTF-8 編碼修正
└── test_files/                # 🧪 測試檔案資料夾
    ├── test_*.py              # 測試腳本
    ├── demo_*.py              # 示範腳本
    ├── verify_*.py            # 驗證腳本
    ├── generate_test_data.py  # 測試資料生成器
    ├── run_test_scenario.py   # 測試情境執行器
    └── test_data_*.json       # 測試資料集
```

## 🚀 快速開始

### 1. 環境設定

```powershell
# 建立虛擬環境
python -m venv .venv

# 啟動虛擬環境 (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 安裝套件
pip install simpy pandas plotly streamlit
```

### 2. 執行優化實驗

```powershell
# 執行完整優化實驗（84 組參數組合）
python main.py
```

**輸出檔案**：
- `optimization_results.csv` - 84 筆實驗結果
- `result_chart.png` - 成本曲線圖
- `simulation_results.csv` - 工單詳細記錄

### 3. 啟動視覺化儀表板

```powershell
# 啟動 Streamlit 儀表板
streamlit run dashboard.py
```

開啟瀏覽器訪問：http://localhost:8502

**儀表板功能**：
- 🎯 **決策全覽**：關鍵指標與最佳方案 U 型曲線
- 📈 **成本與時間權衡**：載具數量篩選與雙軸圖表
- 📋 **數據預覽**：完整實驗結果查詢

## 📊 系統架構

### 核心模組

#### 1. `main.py` - 主程式
- `prepare_production_queue()`：EDD 排序與拆單邏輯
- `run_single_simulation()`：執行單次模擬
- `run_optimization_experiments()`：網格搜尋優化
- `calculate_optimal_epq()`：EPQ 理論計算

#### 2. `simulation_model.py` - 模擬引擎
- `ManufacturingSystem`：SimPy 製造系統
- `process_batch()`：批次製程模擬
- `Monitor`：事件追蹤與記錄

#### 3. `dashboard.py` - 視覺化
- Streamlit 互動式儀表板
- Plotly 圖表渲染
- CSV 資料讀取與分析

### 配置檔案 (`aps_data.json`)

```json
{
  "scenario_info": {
    "name": "Server_Power_Supply_Batch_Optimization",
    "simulation_days": 30
  },
  "cost_parameters": {
    "setup_cost_s": 15000,
    "holding_cost_h_per_unit_year": 50
  },
  "optimization_experiments": {
    "carrier_counts": [10, 15, 20, 25],
    "jig_counts": [10, 15, 20],
    "forced_batch_sizes": [1000, 2500, 5000, 7500, 10000, 15000, 20000]
  },
  "orders": [
    {"order_id": "WO-001", "quantity": 20000, "due_date_day": 5}
  ]
}
```

## 🧪 測試資料生成

### 產生多情境測試資料

```powershell
cd test_files
python generate_test_data.py
```

**自動產生 5 種測試情境**：
1. **混合訂單測試** (20 筆工單)
2. **緊急交期壓力測試** (15 筆工單)
3. **大批量訂單測試** (10 筆工單)
4. **小批量訂單測試** (25 筆工單)
5. **產能壓力測試** (30 筆工單)

### 執行測試情境

```powershell
cd test_files
python run_test_scenario.py
```

選擇情境編號 (1-5) 即可執行對應測試。

## 📈 優化結果範例

### 最佳方案（基於原始 4 筆訂單）

| 參數 | 數值 |
|------|------|
| **批量大小** | 20,000 個 |
| **載具數量** | 10 個 |
| **治具數量** | 10/15/20 (無差異) |
| **年度總成本** | $525,000 |
| **EPQ 理論成本** | $475,000 |
| **載具 CAPEX** | $50,000 |
| **平均製造週期** | 98.9 小時 |

### U 型成本曲線

- **批量太小** → 頻繁換線成本高
- **批量太大** → 庫存持有成本高
- **最佳批量** → 平衡點 (EPQ)

## 🌐 部署到雲端

### Streamlit Community Cloud（推薦）

1. **上傳專案到 GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/your-username/APS_withGemini.git
   git push -u origin main
   ```

2. **部署到 Streamlit Cloud**
   - 訪問 https://share.streamlit.io
   - 用 GitHub 帳號登入
   - 點選 "New app"
   - 選擇 repository: `APS_withGemini`
   - Main file path: `dashboard.py`
   - 點選 "Deploy"

3. **自動部署**
   - 每次 push 到 GitHub，Streamlit Cloud 會自動更新

### 其他部署選項

- **Hugging Face Spaces**: https://huggingface.co/spaces
- **Render**: https://render.com
- **Railway**: https://railway.app

## 🛠️ 進階使用

### 自訂工單測試

```python
from test_files.generate_test_data import create_custom_orders

specs = [
    {'id': 'WO-001', 'quantity': 25000, 'due_day': 7},
    {'id': 'WO-002', 'quantity': 18000, 'due_day': 4},
    {'id': 'WO-003', 'quantity': 30000, 'due_day': 10}
]

filepath = create_custom_orders(specs)
print(f"已產生自訂測試資料：{filepath}")
```

### 修改優化參數

編輯 `aps_data.json`：

```json
"optimization_experiments": {
  "carrier_counts": [5, 10, 15, 20, 25, 30],
  "jig_counts": [10, 15, 20, 25],
  "forced_batch_sizes": [500, 1000, 2500, 5000, 10000, 15000, 20000]
}
```

重新執行 `python main.py` 即可。

## 📚 文件說明

| 文件 | 說明 |
|------|------|
| `docs/README_EDD.md` | EDD 排程規則與拆單邏輯 |
| `docs/FLOW_PROCESS_FIX.md` | FLOW 製程計算邏輯修正 |
| `docs/GRID_SEARCH_GUIDE.md` | 網格搜尋實驗設計 |
| `docs/SPRINT_1-2_REPORT.md` | Sprint 1-2 完成報告 |

## 🔧 技術棧

- **Python 3.14**
- **SimPy 4.1.1** - 離散事件模擬
- **Pandas 2.3.3** - 資料處理
- **Plotly 6.5.0** - 互動式圖表
- **Streamlit 1.50.0** - Web 儀表板
- **Matplotlib** - 靜態圖表

## 📝 核心演算法

### 1. EDD 排程規則
```python
# 按交期排序（越早交期越優先）
sorted_orders = sorted(orders, key=lambda x: x['due_date_day'])
```

### 2. 批量拆分邏輯
```python
# 大訂單拆分為固定批量
if order_qty > batch_size:
    batches = math.ceil(order_qty / batch_size)
    for i in range(batches):
        batch_qty = min(batch_size, remaining_qty)
```

### 3. EPQ 最佳批量
```python
Q_opt = sqrt((2 * D * S) / (H * (1 - D/P)))
```
- `D` = 年需求量
- `S` = 換線成本
- `H` = 單位持有成本
- `P` = 年產能

### 4. FLOW 製程時間
```python
# 連續流總時間 = 換線 + 第一片時間 + (數量-1) × 節拍
total_time = setup + first_piece_time + (qty - 1) * cycle_time
```

## 🎯 應用場景

- ✅ 電子製造業批量排程
- ✅ SMT 產線資源優化
- ✅ 多工單交期管理
- ✅ 載具/治具資源配置
- ✅ 換線成本與庫存平衡

## 🤝 貢獻指南

歡迎提交 Issue 或 Pull Request！

## 📄 授權

MIT License

## 👨‍💻 作者

APS 專案團隊

---

**最後更新**: 2025-11-22
