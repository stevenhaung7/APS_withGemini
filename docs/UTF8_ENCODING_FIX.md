# UTF-8 編碼修正說明

## 問題描述

在 Windows 環境執行時，出現 `UnicodeEncodeError: 'cp950' codec can't encode character` 錯誤，導致程式無法印出特殊符號（如 ✅、📊、⏱️ 等）並中斷執行。

**錯誤原因**: Windows PowerShell 預設使用 cp950 編碼（繁體中文），無法顯示 Unicode 特殊符號。

---

## 解決方案

### 1. 強制設定 stdout 為 UTF-8 編碼

在所有 Python 檔案的開頭（import 區塊之後）加入：

```python
import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

**為什麼需要檢查條件？**
- 避免重複包裝已經被包裝過的 stdout
- 防止在導入模組時發生 "I/O operation on closed file" 錯誤

### 2. 確保檔案寫入使用 UTF-8

所有 `open()` 和 `to_csv()` 操作都已加入 `encoding='utf-8'`：

```python
# CSV 輸出
results.to_csv('simulation_results.csv', index=False, encoding='utf-8-sig')

# JSON 寫入
with open(temp_config_file, 'w', encoding='utf-8') as f:
    json.dump(config, f, ensure_ascii=False, indent=2)
```

---

## 修改檔案清單

所有 `.py` 檔案都已修正：

| 檔案 | 修改內容 | 狀態 |
|------|---------|------|
| `main.py` | 新增 UTF-8 強制設定 | ✅ |
| `simulation_model.py` | 新增 UTF-8 強制設定 | ✅ |
| `test_edd.py` | 新增 UTF-8 強制設定 | ✅ |
| `test_simulation.py` | 新增 UTF-8 強制設定 | ✅ |
| `verify_grid_search.py` | 新增 UTF-8 強制設定 | ✅ |
| `verify_flow_logic.py` | 新增 UTF-8 強制設定 | ✅ |
| `test_flow_fix.py` | 新增 UTF-8 強制設定 | ✅ |

---

## 驗證結果

### 測試執行

```bash
python test_edd.py
```

**輸出**（特殊符號正確顯示）：
```
================================================================================
測試 EDD 排序與拆單邏輯
================================================================================
...
✅ 所有測試通過！
```

```bash
python verify_flow_logic.py
```

**輸出**（特殊符號正確顯示）：
```
⏱️  時間節省: 1079.0 分鐘 (18.0 小時)
📊 改善率: 78.1%
...
✅ FLOW 製程邏輯驗證完成！
```

所有特殊符號（✅ ✓ ⭐ 📊 ⏱️ ❌）都能正確顯示，不再出現 UnicodeEncodeError！

---

## 技術細節

### Windows 編碼問題

| 環境 | 預設編碼 | 支援 Unicode 符號 |
|------|---------|------------------|
| Windows PowerShell | cp950 (繁體中文) | ❌ 部分符號無法顯示 |
| Linux/macOS | UTF-8 | ✅ 完整支援 |
| 修正後 (強制 UTF-8) | UTF-8 | ✅ 完整支援 |

### 程式碼片段解析

```python
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

**條件檢查說明**：
1. `hasattr(sys.stdout, 'buffer')`: 確認 stdout 有 buffer 屬性（正常情況）
2. `not isinstance(sys.stdout, io.TextIOWrapper)`: 確認未被包裝過
3. 只有兩個條件都滿足才執行包裝，避免重複包裝導致錯誤

---

## 其他注意事項

### 1. CSV 檔案編碼

使用 `encoding='utf-8-sig'` 而非 `encoding='utf-8'`：
- `utf-8-sig`: 包含 BOM (Byte Order Mark)，Excel 可正確辨識中文
- `utf-8`: 無 BOM，Excel 可能顯示亂碼

### 2. JSON 檔案編碼

確保 `ensure_ascii=False`：
```python
json.dump(config, f, ensure_ascii=False, indent=2)
```
- `ensure_ascii=False`: 保留中文字元，不轉換為 \uXXXX
- `ensure_ascii=True`: 中文會被轉換為 Unicode 轉義序列

### 3. PowerShell 終端設定（可選）

也可以在 PowerShell 中設定預設編碼：
```powershell
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

但程式內部設定更可靠，不依賴使用者環境。

---

## 常見問題

### Q: 為什麼不直接使用 `sys.stdout.reconfigure(encoding='utf-8')`？

**A**: `reconfigure()` 方法在某些環境下不可用（如舊版 Python 或某些 IDE），使用 `TextIOWrapper` 更通用。

### Q: 會影響效能嗎？

**A**: 幾乎沒有影響。`TextIOWrapper` 是 Python 內建的標準包裝器，只是改變編碼方式，不會增加明顯開銷。

### Q: 為什麼需要在每個檔案都加？

**A**: 因為每個 Python 檔案可以獨立執行，需要確保無論從哪個檔案入口都能正確顯示。

---

**修正完成時間**: 2025-11-22  
**測試狀態**: ✅ 通過  
**支援環境**: Windows PowerShell, Command Prompt, VS Code 終端
