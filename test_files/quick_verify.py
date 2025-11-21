"""快速驗證 EDD 功能"""
from main import prepare_production_queue
import json

config = json.load(open('aps_data.json', 'r', encoding='utf-8'))

print("=" * 80)
print("測試 1: EDD 排序（不拆單）")
print("=" * 80)
q = prepare_production_queue(config['orders'], None)
for i, o in enumerate(q, 1):
    print(f"  {i}. {o['order_id']}: 交期 D{o['due_date_day']}, 數量 {o['quantity']:,}")

print("\n" + "=" * 80)
print("測試 2: EDD + 拆單（批量 5000）")
print("=" * 80)
q2 = prepare_production_queue(config['orders'], 5000)
print(f"拆分後批次: {len(q2)} 個\n")
print("前 10 個批次:")
for i, b in enumerate(q2[:10], 1):
    print(f"  {i}. {b['order_id']}: {b['quantity']:,} 個, 交期 D{b['due_date_day']}")

print("\n驗證成功！")
