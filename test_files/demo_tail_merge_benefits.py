"""
尾數合併效益分析
比較有/無尾數合併的成本差異
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from main import prepare_production_queue, calculate_epq_cost

print("=" * 80)
print("尾數合併效益分析")
print("=" * 80)

# 測試訂單
test_order = {
    'order_id': 'WO-DEMO',
    'product_id': 'PROD_SB_MODEL_X',
    'quantity': 10100,  # 故意設計有小餘數
    'due_date_day': 5
}

batch_size = 2500
setup_cost = 15000  # 每次換線成本 $15,000
holding_cost = 50   # 單位年持有成本 $50
annual_demand = 300000
production_rate = 600000

print(f"\n測試訂單: {test_order['order_id']}")
print(f"訂單數量: {test_order['quantity']:,} 個")
print(f"批量大小: {batch_size:,} 個")
print(f"換線成本: ${setup_cost:,}")
print(f"持有成本: ${holding_cost}/個/年")

# 情況 1: 無尾數合併（強制閾值為 0，所有餘數都獨立）
print(f"\n{'=' * 80}")
print(f"情況 1: 無尾數合併（舊邏輯）")
print(f"{'=' * 80}")

batches_no_merge = prepare_production_queue([test_order], forced_batch_size=batch_size, tail_merge_threshold=0.0)

print(f"批次數: {len(batches_no_merge)} 個")
for batch in batches_no_merge:
    print(f"  {batch['batch_id']}: {batch['quantity']:,} 個")

# 計算最小批次的成本浪費
min_batch_qty = min(b['quantity'] for b in batches_no_merge)
min_batch_cost = calculate_epq_cost(annual_demand, production_rate, min_batch_qty, setup_cost, holding_cost)

print(f"\n最小批次: {min_batch_qty:,} 個")
print(f"  年度換線成本: ${min_batch_cost['annual_setup_cost']:,.0f}")
print(f"  年度持有成本: ${min_batch_cost['annual_holding_cost']:,.0f}")
print(f"  年度總成本: ${min_batch_cost['total_cost']:,.0f}")

# 情況 2: 有尾數合併（預設 20% 閾值）
print(f"\n{'=' * 80}")
print(f"情況 2: 有尾數合併（新邏輯，閾值 20%）")
print(f"{'=' * 80}")

batches_with_merge = prepare_production_queue([test_order], forced_batch_size=batch_size, tail_merge_threshold=0.2)

print(f"批次數: {len(batches_with_merge)} 個")
for batch in batches_with_merge:
    print(f"  {batch['batch_id']}: {batch['quantity']:,} 個")

# 計算最大批次的成本
max_batch_qty = max(b['quantity'] for b in batches_with_merge)
max_batch_cost = calculate_epq_cost(annual_demand, production_rate, max_batch_qty, setup_cost, holding_cost)

print(f"\n最大批次: {max_batch_qty:,} 個")
print(f"  年度換線成本: ${max_batch_cost['annual_setup_cost']:,.0f}")
print(f"  年度持有成本: ${max_batch_cost['annual_holding_cost']:,.0f}")
print(f"  年度總成本: ${max_batch_cost['total_cost']:,.0f}")

# 效益分析
print(f"\n{'=' * 80}")
print(f"效益分析")
print(f"{'=' * 80}")

batch_reduction = len(batches_no_merge) - len(batches_with_merge)
setup_times_saved = batch_reduction  # 每少一批次就少一次換線

total_setup_time_saved = setup_times_saved * 45  # 假設每次換線 45 分鐘
annual_setups_saved = (annual_demand / test_order['quantity']) * batch_reduction
annual_cost_saved = annual_setups_saved * setup_cost

print(f"\n批次數減少: {len(batches_no_merge)} → {len(batches_with_merge)} 批次 (減少 {batch_reduction} 批)")
print(f"每個訂單節省換線次數: {batch_reduction} 次")
print(f"每個訂單節省換線時間: {total_setup_time_saved} 分鐘 ({total_setup_time_saved/60:.1f} 小時)")

print(f"\n年度效益（假設全年持續生產該類訂單）:")
print(f"  年度訂單數: {annual_demand / test_order['quantity']:.1f} 個")
print(f"  年度節省換線次數: {annual_setups_saved:.1f} 次")
print(f"  年度節省換線成本: ${annual_cost_saved:,.0f}")
print(f"  年度節省換線時間: {annual_setups_saved * 45:,.0f} 分鐘 ({annual_setups_saved * 45 / 60:.1f} 小時 ≈ {annual_setups_saved * 45 / 60 / 24:.1f} 天)")

# Setup Cost 浪費對比
print(f"\n{'=' * 80}")
print(f"Setup Cost 浪費對比")
print(f"{'=' * 80}")

print(f"\n舊邏輯（無合併）:")
print(f"  批次 5: 僅 {min_batch_qty} 個，卻需要完整換線成本 ${setup_cost:,}")
print(f"  換線成本占比: ${setup_cost:,} / ({min_batch_qty} × 單價) = 極高浪費")
print(f"  實際問題: 100 個小板還要花 ${setup_cost:,} 換線，不符合現場邏輯")

print(f"\n新邏輯（有合併）:")
print(f"  最大批次: {max_batch_qty:,} 個 (2500 + 100 合併)")
print(f"  換線成本分攤: ${setup_cost:,} / {max_batch_qty} = ${setup_cost/max_batch_qty:.2f}/個")
print(f"  實際效益: 避免為 100 個小板單獨換線")

print(f"\n{'=' * 80}")
print(f"結論")
print(f"{'=' * 80}")
print(f"✅ 尾數合併邏輯能有效避免小批次的 Setup Cost 浪費")
print(f"✅ 每個訂單節省 {batch_reduction} 次換線，節省 {total_setup_time_saved/60:.1f} 小時")
print(f"✅ 年度可節省約 ${annual_cost_saved:,.0f} 的換線成本")
print(f"✅ 更符合實際生產現場的操作邏輯")
