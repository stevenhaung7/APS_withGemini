"""
簡單測試資源等待時間監控功能
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from simulation_model import ManufacturingSystem
from main import prepare_production_queue
import json

print("=" * 80)
print("資源等待時間監控測試")
print("=" * 80)

# 讀取配置
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 建立系統（使用預設載具數量）
system = ManufacturingSystem('aps_data.json')

# 準備少量批次進行測試
test_orders = config['orders'][:2]  # 只取前兩個訂單
batch_queue = prepare_production_queue(test_orders, forced_batch_size=2500)

print(f"\n測試設定:")
print(f"  訂單數: {len(test_orders)} 個")
print(f"  批次數: {len(batch_queue)} 個")
print(f"  模擬時長: 10 天")

# 執行模擬（縮短時間）
config['scenario_info']['simulation_days'] = 10
import tempfile
import os

with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as tmp:
    json.dump(config, tmp, ensure_ascii=False, indent=2)
    temp_config = tmp.name

system = ManufacturingSystem(temp_config)
results = system.run_simulation(batch_queue=batch_queue)
os.unlink(temp_config)

print("\n" + "=" * 80)
print("模擬結果 - 資源等待時間分析")
print("=" * 80)

# 檢查是否有 carrier_wait_time_min 欄位
if 'carrier_wait_time_min' in results.columns:
    print("\n[OK] carrier_wait_time_min 欄位已成功加入")
    
    print(f"\n載具等待時間統計:")
    print(f"  平均: {results['carrier_wait_time_min'].mean():.1f} 分鐘")
    print(f"  最大: {results['carrier_wait_time_min'].max():.1f} 分鐘")
    print(f"  最小: {results['carrier_wait_time_min'].min():.1f} 分鐘")
    print(f"  總計: {results['carrier_wait_time_min'].sum():.1f} 分鐘")
    
    # 顯示所有批次的等待時間
    print(f"\n所有批次的載具等待時間:")
    print(results[['batch_id', 'total_time', 'carrier_wait_time_min']].to_string(index=False))
    
    # 儲存到 CSV 驗證
    results.to_csv('test_carrier_wait_results.csv', index=False, encoding='utf-8-sig')
    print(f"\n[OK] 結果已儲存至 test_carrier_wait_results.csv")
    print(f"[OK] CSV 包含 carrier_wait_time_min 欄位")
    
else:
    print("\n[ERROR] carrier_wait_time_min 欄位未找到")
    print(f"可用欄位: {list(results.columns)}")

print("\n" + "=" * 80)
print("測試完成")
print("=" * 80)
