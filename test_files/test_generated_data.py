"""
測試產生的測試資料檔案
驗證資料格式是否正確並可正常執行模擬
"""

from main import run_single_simulation
import json

print("=" * 80)
print("測試產生的測試資料檔案")
print("=" * 80)

# 測試混合訂單情境
test_file = 'test_data_mixed_20251122_012115.json'

print(f"\n正在測試：{test_file}")
print("-" * 80)

# 讀取並顯示基本資訊
with open(test_file, 'r', encoding='utf-8') as f:
    config = json.load(f)

print(f"情境名稱：{config['scenario_info']['name']}")
print(f"情境說明：{config['scenario_info']['description']}")
print(f"工單數量：{len(config['orders'])} 筆")
print(f"\n前 5 筆工單：")
for i, order in enumerate(config['orders'][:5], 1):
    print(f"  {i}. {order['order_id']}: {order['quantity']:,} 個, 交期 D{order['due_date_day']}")

# 執行快速模擬
print("\n開始執行模擬...")
print("-" * 80)

try:
    kpi = run_single_simulation(
        config_file=test_file,
        carrier_count=15,
        jig_count=15,
        simulation_days=10,
        forced_batch_size=5000
    )
    
    print("\n✅ 模擬執行成功！")
    print("=" * 80)
    print("模擬結果摘要")
    print("=" * 80)
    print(f"完成訂單數：{kpi['completed_orders']} 筆")
    print(f"總產出量：{kpi['total_throughput']:,} 個")
    print(f"平均製造週期：{kpi['avg_lead_time']/60:.1f} 小時")
    print(f"最長週期：{kpi['max_lead_time']/60:.1f} 小時")
    print(f"最短週期：{kpi['min_lead_time']/60:.1f} 小時")
    print(f"模擬時間：{kpi['simulation_time']/60/24:.1f} 天")
    
    print("\n✅ 測試資料格式正確，可正常使用！")
    
except Exception as e:
    print(f"\n❌ 測試失敗：{str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
