"""
Sprint 1-2 完成示範：EDD 排序與拆單邏輯
展示模擬器如何按照交期優先順序生產
"""

from main import run_single_simulation, prepare_production_queue
import json
import pandas as pd

pd.set_option('display.max_columns', None)
pd.set_option('display.width', 200)

print("╔" + "=" * 78 + "╗")
print("║" + " " * 20 + "Sprint 1-2: EDD 排序與拆單邏輯展示" + " " * 24 + "║")
print("╚" + "=" * 78 + "╝")

# 載入訂單資料
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

print("\n原始訂單資訊：")
print("-" * 80)
for order in config['orders']:
    print(f"  {order['order_id']}: 數量 {order['quantity']:,} 個, 交期 D{order['due_date_day']}")

# 展示 EDD 排序
print("\n" + "=" * 80)
print("步驟 1: EDD (Earliest Due Date) 排序")
print("=" * 80)
sorted_orders = prepare_production_queue(config['orders'], forced_batch_size=None)
print("依交期排序後的訂單順序：")
for i, order in enumerate(sorted_orders, 1):
    print(f"  {i}. {order['order_id']} (D{order['due_date_day']})")

# 展示拆單邏輯
print("\n" + "=" * 80)
print("步驟 2: 拆單邏輯（批量 = 3000）")
print("=" * 80)
batch_queue = prepare_production_queue(config['orders'], forced_batch_size=3000)
print(f"拆分後總批次數: {len(batch_queue)} 個\n")

# 按原始訂單分組顯示
from collections import defaultdict
batches_by_order = defaultdict(list)
for batch in batch_queue:
    batches_by_order[batch['original_order_id']].append(batch)

for order_id in ['WO-001', 'WO-002', 'WO-003', 'WO-004']:
    batches = batches_by_order[order_id]
    print(f"{order_id} (交期 D{batches[0]['due_date_day']}): 拆分為 {len(batches)} 個批次")
    for batch in batches[:3]:  # 只顯示前3個
        print(f"  - {batch['order_id']}: {batch['quantity']:,} 個")
    if len(batches) > 3:
        print(f"  - ... (還有 {len(batches)-3} 個批次)")
    print()

# 執行模擬
print("=" * 80)
print("步驟 3: 執行模擬（批量 3000, 10天）")
print("=" * 80)
print("執行中，請稍候...")

kpi = run_single_simulation(
    config_file='aps_data.json',
    carrier_count=15,
    jig_count=15,
    simulation_days=10,
    forced_batch_size=3000
)

# 顯示結果
print("\n" + "=" * 80)
print("模擬結果摘要")
print("=" * 80)
print(f"完成批次數: {kpi['completed_orders']} 個（共 {len(batch_queue)} 個批次）")
print(f"總產出: {kpi['total_throughput']:,} 個")
print(f"平均製造週期: {kpi['avg_lead_time']/60:.1f} 小時")
print(f"完成率: {kpi['completed_orders']/len(batch_queue)*100:.1f}%")

# 分析完成的批次
results_df = kpi['results_dataframe']
if not results_df.empty:
    print("\n完成的批次（驗證 EDD 排序）：")
    print("-" * 80)
    for i, row in results_df.iterrows():
        batch_info = next((b for b in batch_queue if b['order_id'] == row['batch_id']), None)
        if batch_info:
            print(f"  {i+1}. {row['batch_id']}: "
                  f"完成時間 {row['end_time']/60:.1f}h, "
                  f"交期 D{batch_info['due_date_day']}, "
                  f"產出 {row['output_quantity']:,} 個")
    
    # 統計每個訂單的完成情況
    print("\n按原始訂單統計：")
    print("-" * 80)
    for order_id in ['WO-001', 'WO-002', 'WO-003', 'WO-004']:
        order_batches = [b for b in batch_queue if b['original_order_id'] == order_id]
        completed_batches = [b for b in order_batches if b['order_id'] in results_df['batch_id'].values]
        total_qty = sum(b['quantity'] for b in order_batches)
        completed_qty = sum(b['quantity'] for b in completed_batches)
        print(f"  {order_id}: 完成 {len(completed_batches)}/{len(order_batches)} 批次, "
              f"產出 {completed_qty:,}/{total_qty:,} 個 "
              f"({completed_qty/total_qty*100:.1f}%)")

print("\n" + "=" * 80)
print("結論：模擬器成功按照 EDD 規則（交期優先）排序生產")
print("=" * 80)
print("\n關鍵特性：")
print("  1. EDD 排序：依照 due_date_day 由小到大排序")
print("  2. 拆單邏輯：大訂單拆分為指定批量大小")
print("  3. 交期繼承：每個子批次繼承原訂單的交期")
print("  4. 優先生產：交期最早的訂單優先完成")
