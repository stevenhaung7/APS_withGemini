"""
測試完整模擬流程（使用 EDD 排序）
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from main import run_single_simulation
import pandas as pd

print("=" * 80)
print("測試完整模擬流程 - EDD 排序生產")
print("=" * 80)

# 測試場景 1: 小批量 (2500)
print("\n場景 1: 批量 2500, 載具 15, 治具 15, 模擬 10 天")
print("-" * 80)
kpi = run_single_simulation(
    config_file='aps_data.json',
    carrier_count=15,
    jig_count=15,
    simulation_days=10,
    forced_batch_size=2500
)

print(f"\n模擬結果：")
print(f"  完成批次數: {kpi['completed_orders']} 個")
print(f"  總產出: {kpi['total_throughput']:,} 個")
print(f"  平均製造週期: {kpi['avg_lead_time']/60:.1f} 小時")
print(f"  最大製造週期: {kpi['max_lead_time']/60:.1f} 小時")
print(f"  最小製造週期: {kpi['min_lead_time']/60:.1f} 小時")

# 顯示前 10 個完成的批次（驗證是否按交期優先）
results_df = kpi['results_dataframe']
if not results_df.empty:
    print(f"\n前 10 個完成的批次：")
    print(results_df[['batch_id', 'output_quantity', 'total_time']].head(10).to_string(index=False))

# 測試場景 2: 不拆單
print("\n" + "=" * 80)
print("場景 2: 不拆單, 載具 20, 治具 20, 模擬 15 天")
print("-" * 80)
kpi2 = run_single_simulation(
    config_file='aps_data.json',
    carrier_count=20,
    jig_count=20,
    simulation_days=15,
    forced_batch_size=None
)

print(f"\n模擬結果：")
print(f"  完成訂單數: {kpi2['completed_orders']} 筆")
print(f"  總產出: {kpi2['total_throughput']:,} 個")
print(f"  平均製造週期: {kpi2['avg_lead_time']/60:.1f} 小時")

results_df2 = kpi2['results_dataframe']
if not results_df2.empty:
    print(f"\n完成的訂單：")
    print(results_df2[['batch_id', 'output_quantity', 'total_time']].to_string(index=False))

print("\n" + "=" * 80)
print("模擬測試完成！")
print("=" * 80)
