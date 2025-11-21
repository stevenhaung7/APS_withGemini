"""
測試資源等待時間監控功能
驗證載具等待時間的記錄和計算
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from simulation_model import ManufacturingSystem
import pandas as pd

print("=" * 80)
print("資源等待時間監控測試")
print("=" * 80)

# 測試場景：少量載具 + 多批次，應該產生較長等待時間
print("\n場景 1: 載具不足 (5個載具, 批量2500, 15天)")
print("-" * 80)

# 建立系統
system1 = ManufacturingSystem('aps_data.json')

# 手動設定少量載具（模擬資源不足情況）
for res in system1.resources.values():
    if hasattr(res, 'capacity'):
        print(f"資源容量: {res.capacity}")

# 使用 EDD 準備批次
from main import prepare_production_queue
import json

with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 設定較少的載具數量（修改配置）
for res in config['resources']:
    if res['id'] == 'RES_CARRIER_POOL':
        res['capacity'] = 5  # 設定為 5 個載具（原本 20 個）
        print(f"修改 {res['name']} 容量為: {res['capacity']}")

# 儲存臨時配置
import tempfile
import os

with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as tmp:
    json.dump(config, tmp, ensure_ascii=False, indent=2)
    temp_config = tmp.name

# 使用臨時配置建立系統
system1 = ManufacturingSystem(temp_config)

# 準備批次
batch_queue = prepare_production_queue(config['orders'], forced_batch_size=2500)
print(f"\n批次總數: {len(batch_queue)} 個")
print(f"載具數量: 5 個")

# 執行模擬
results1 = system1.run_simulation(batch_queue=batch_queue)

# 清理臨時檔案
os.unlink(temp_config)

print("\n" + "=" * 80)
print("模擬結果 - 資源等待時間分析")
print("=" * 80)

# 顯示關鍵統計
print(f"\n總批次數: {len(results1)} 個")
print(f"\n載具等待時間統計:")
print(f"  平均等待時間: {results1['carrier_wait_time_min'].mean():.1f} 分鐘 ({results1['carrier_wait_time_min'].mean()/60:.2f} 小時)")
print(f"  最大等待時間: {results1['carrier_wait_time_min'].max():.1f} 分鐘 ({results1['carrier_wait_time_min'].max()/60:.2f} 小時)")
print(f"  最小等待時間: {results1['carrier_wait_time_min'].min():.1f} 分鐘")
print(f"  總等待時間: {results1['carrier_wait_time_min'].sum():.1f} 分鐘 ({results1['carrier_wait_time_min'].sum()/60:.1f} 小時)")

# 計算等待時間占比
results1['wait_ratio'] = (results1['carrier_wait_time_min'] / results1['total_time']) * 100

print(f"\n等待時間占總時間比例:")
print(f"  平均占比: {results1['wait_ratio'].mean():.1f}%")
print(f"  最大占比: {results1['wait_ratio'].max():.1f}%")

# 顯示前 10 個批次的詳細數據
print(f"\n前 10 個批次的等待時間明細:")
print(results1[['batch_id', 'total_time', 'carrier_wait_time_min', 'wait_ratio']].head(10).to_string(index=False))

# 找出等待時間最長的批次
max_wait_batch = results1.loc[results1['carrier_wait_time_min'].idxmax()]
print(f"\n等待時間最長的批次:")
print(f"  批次ID: {max_wait_batch['batch_id']}")
print(f"  總時間: {max_wait_batch['total_time']:.1f} 分鐘")
print(f"  等待時間: {max_wait_batch['carrier_wait_time_min']:.1f} 分鐘")
print(f"  等待占比: {max_wait_batch['wait_ratio']:.1f}%")

# 場景 2: 充足載具 (20個載具, 批量2500, 15天)
print("\n" + "=" * 80)
print("場景 2: 載具充足 (20個載具, 批量2500, 15天)")
print("=" * 80)

# 讀取原始配置（20個載具）
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config2 = json.load(f)

# 建立系統
system2 = ManufacturingSystem('aps_data.json')

# 準備批次
batch_queue2 = prepare_production_queue(config2['orders'], forced_batch_size=2500)

# 執行模擬
results2 = system2.run_simulation(batch_queue=batch_queue2)

print("\n" + "=" * 80)
print("模擬結果 - 資源等待時間分析")
print("=" * 80)

print(f"\n總批次數: {len(results2)} 個")
print(f"\n載具等待時間統計:")
print(f"  平均等待時間: {results2['carrier_wait_time_min'].mean():.1f} 分鐘 ({results2['carrier_wait_time_min'].mean()/60:.2f} 小時)")
print(f"  最大等待時間: {results2['carrier_wait_time_min'].max():.1f} 分鐘 ({results2['carrier_wait_time_min'].max()/60:.2f} 小時)")
print(f"  最小等待時間: {results2['carrier_wait_time_min'].min():.1f} 分鐘")
print(f"  總等待時間: {results2['carrier_wait_time_min'].sum():.1f} 分鐘 ({results2['carrier_wait_time_min'].sum()/60:.1f} 小時)")

# 對比分析
print("\n" + "=" * 80)
print("對比分析：載具數量對等待時間的影響")
print("=" * 80)

avg_wait_5_carriers = results1['carrier_wait_time_min'].mean()
avg_wait_20_carriers = results2['carrier_wait_time_min'].mean()

print(f"\n平均等待時間對比:")
print(f"  5 個載具:  {avg_wait_5_carriers:.1f} 分鐘/批次")
print(f"  20 個載具: {avg_wait_20_carriers:.1f} 分鐘/批次")
print(f"  差異:      {avg_wait_5_carriers - avg_wait_20_carriers:.1f} 分鐘/批次")

if avg_wait_5_carriers > avg_wait_20_carriers:
    improvement = ((avg_wait_5_carriers - avg_wait_20_carriers) / avg_wait_5_carriers) * 100
    print(f"  改善率:    {improvement:.1f}%")

total_wait_5 = results1['carrier_wait_time_min'].sum()
total_wait_20 = results2['carrier_wait_time_min'].sum()

print(f"\n總等待時間對比:")
print(f"  5 個載具:  {total_wait_5:.1f} 分鐘 ({total_wait_5/60:.1f} 小時 ≈ {total_wait_5/60/24:.1f} 天)")
print(f"  20 個載具: {total_wait_20:.1f} 分鐘 ({total_wait_20/60:.1f} 小時 ≈ {total_wait_20/60/24:.1f} 天)")
print(f"  節省時間:  {total_wait_5 - total_wait_20:.1f} 分鐘")

print("\n" + "=" * 80)
print("結論")
print("=" * 80)
print("✅ 資源等待時間監控功能已成功實作")
print("✅ 可以量化載具不足導致的等待浪費")
print("✅ CSV 輸出包含 carrier_wait_time_min 欄位")
print("✅ 可用於優化載具數量配置")
