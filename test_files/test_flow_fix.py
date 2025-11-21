"""
快速測試修正後的 FLOW 製程邏輯
執行單一批次的模擬
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from simulation_model import ManufacturingSystem

print("=" * 80)
print("測試 FLOW 製程邏輯修正")
print("=" * 80)

# 建立系統
system = ManufacturingSystem('aps_data.json')

# 創建一個測試訂單 (2500 個小板 = 167 張大板)
test_order = {
    'order_id': 'TEST-FLOW-001',
    'product_id': 'PROD_SB_MODEL_X',
    'quantity': 2500,
    'due_date_day': 5
}

print("\n測試訂單:")
print(f"  訂單編號: {test_order['order_id']}")
print(f"  數量: {test_order['quantity']} 個小板")
print(f"  預期大板數: 167 張 (2500 / 15)")

# 執行單一批次處理
system.env.process(system.process_batch(test_order))

# 執行模擬 (設定足夠長的時間)
system.env.run(until=10000)  # 10000 分鐘 = 約 7 天

# 顯示結果
results = system.monitor.get_results()

print("\n" + "=" * 80)
print("模擬結果")
print("=" * 80)
print(results.to_string(index=False))

if len(results) > 0:
    total_time = results.iloc[0]['total_time']
    print(f"\n📊 總製造時間: {total_time:.1f} 分鐘 ({total_time/60:.1f} 小時)")
    print(f"   (預期: 約 659 分鐘 ≈ 11 小時)")
    
    if abs(total_time - 659) < 100:
        print("\n✅ 時間計算正確！FLOW 製程邏輯修正成功！")
    else:
        print(f"\n⚠️  時間差異較大，請檢查計算邏輯")
