"""
測試 EDD 排序與拆單邏輯
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json
from main import prepare_production_queue

# 讀取配置
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

print("=" * 80)
print("測試 EDD 排序與拆單邏輯")
print("=" * 80)

# 顯示原始訂單
print("\n原始訂單（未排序）：")
for order in config['orders']:
    print(f"  {order['order_id']}: {order['quantity']:,} 個, 交期 D{order['due_date_day']}")

# 測試 1: 不拆單，只排序
print("\n" + "=" * 80)
print("測試 1: EDD 排序（不拆單）")
print("=" * 80)
sorted_orders = prepare_production_queue(config['orders'], forced_batch_size=None)
for i, order in enumerate(sorted_orders, 1):
    print(f"  {i}. {order['order_id']}: {order['quantity']:,} 個, 交期 D{order['due_date_day']}")

# 測試 2: 批量 5000 拆單
print("\n" + "=" * 80)
print("測試 2: EDD 排序 + 批量 5000 拆單")
print("=" * 80)
batch_queue = prepare_production_queue(config['orders'], forced_batch_size=5000)
print(f"拆分後批次總數: {len(batch_queue)} 個\n")

# 顯示前 20 個批次
print("前 20 個批次（依交期優先順序）：")
for i, batch in enumerate(batch_queue[:20], 1):
    print(f"  {i}. {batch['order_id']}: {batch['quantity']:,} 個, "
          f"原訂單 {batch['original_order_id']}, 交期 D{batch['due_date_day']}, "
          f"子批次 {batch['sub_batch_index']}/{batch['total_sub_batches']}")

# 驗證拆單邏輯
print("\n" + "=" * 80)
print("驗證拆單邏輯")
print("=" * 80)

# 計算每個原始訂單的批次數
from collections import Counter
original_order_batches = Counter(batch['original_order_id'] for batch in batch_queue)
for order_id, count in original_order_batches.items():
    original_order = next(o for o in config['orders'] if o['order_id'] == order_id)
    expected_batches = (original_order['quantity'] + 4999) // 5000  # 向上取整
    print(f"  {order_id}: {count} 個批次 (預期 {expected_batches}), "
          f"總數量 {original_order['quantity']:,}")
    assert count == expected_batches, f"批次數不符！"

print("\n✅ 所有測試通過！")
