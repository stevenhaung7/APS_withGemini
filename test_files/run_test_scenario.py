"""
快速執行測試情境並產生可視化結果
"""

from main import run_optimization_experiments
import sys

# 選擇要測試的情境
test_files = {
    '1': 'test_data_mixed_20251122_012115.json',
    '2': 'test_data_urgent_20251122_012115.json',
    '3': 'test_data_large_batch_20251122_012115.json',
    '4': 'test_data_small_batch_20251122_012115.json',
    '5': 'test_data_capacity_stress_20251122_012115.json'
}

print("=" * 80)
print("選擇測試情境")
print("=" * 80)
print("1. 混合訂單測試 (20 筆工單)")
print("2. 緊急交期壓力測試 (15 筆工單)")
print("3. 大批量訂單測試 (10 筆工單)")
print("4. 小批量訂單測試 (25 筆工單)")
print("5. 產能壓力測試 (30 筆工單)")
print("=" * 80)

choice = input("\n請選擇情境編號 (1-5) [預設 1]: ").strip() or '1'

if choice not in test_files:
    print("無效選擇，使用預設情境 1")
    choice = '1'

config_file = test_files[choice]

print(f"\n✅ 使用測試資料：{config_file}")
print("⏳ 開始執行優化實驗（這可能需要幾分鐘）...\n")

# 執行優化實驗
results_df, optimal_epq = run_optimization_experiments(config_file)

print("\n" + "=" * 80)
print("✅ 實驗完成！")
print("=" * 80)
print(f"\n📊 已產生以下檔案：")
print("   - optimization_results.csv (優化實驗結果)")
print("   - result_chart.png (視覺化圖表)")
print("\n💡 接下來您可以：")
print("   1. 在儀表板中查看結果（http://localhost:8502）")
print("   2. 儀表板會自動讀取 optimization_results.csv")
print("=" * 80)
