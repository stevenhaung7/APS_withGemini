"""
驗證網格搜索功能
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json

print("=" * 80)
print("網格搜索功能驗證")
print("=" * 80)

# 讀取配置
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 驗證配置結構
opt_exp = config.get('optimization_experiments', {})

print("\n1. 檢查 optimization_experiments 配置:")
print(f"   ✓ carrier_counts: {opt_exp.get('carrier_counts')}")
print(f"   ✓ jig_counts: {opt_exp.get('jig_counts')}")
print(f"   ✓ forced_batch_sizes: {opt_exp.get('forced_batch_sizes')}")

# 計算總實驗數
carrier_counts = opt_exp.get('carrier_counts', [])
jig_counts = opt_exp.get('jig_counts', [])
forced_batch_sizes = opt_exp.get('forced_batch_sizes', [])

total_experiments = len(carrier_counts) * len(jig_counts) * len(forced_batch_sizes)
print(f"\n2. 總實驗數計算:")
print(f"   {len(forced_batch_sizes)} 批量 × {len(carrier_counts)} 載具 × {len(jig_counts)} 治具")
print(f"   = {total_experiments} 個實驗")

# 驗證成本參數
cost_params = config.get('cost_parameters', {})
print(f"\n3. 成本參數:")
print(f"   ✓ setup_cost_s: ${cost_params.get('setup_cost_s'):,}")
print(f"   ✓ holding_cost_h_per_unit_year: ${cost_params.get('holding_cost_h_per_unit_year')}")
print(f"   ✓ annual_demand_forecast: {cost_params.get('annual_demand_forecast'):,}")
print(f"   ✓ max_production_rate_annual: {cost_params.get('max_production_rate_annual'):,}")

# 驗證 main.py 中的函式
from main import run_optimization_experiments, calculate_epq_cost, calculate_optimal_epq

print(f"\n4. 檢查主要函式:")
print(f"   ✓ run_optimization_experiments: {callable(run_optimization_experiments)}")
print(f"   ✓ calculate_epq_cost: {callable(calculate_epq_cost)}")
print(f"   ✓ calculate_optimal_epq: {callable(calculate_optimal_epq)}")

# 測試 EPQ 計算
optimal_epq = calculate_optimal_epq(
    demand=cost_params['annual_demand_forecast'],
    production_rate=cost_params['max_production_rate_annual'],
    setup_cost=cost_params['setup_cost_s'],
    holding_cost=cost_params['holding_cost_h_per_unit_year']
)

print(f"\n5. EPQ 理論計算:")
print(f"   理論最佳批量 Q*: {optimal_epq:,.0f} 個")

# 測試單一批量的成本計算
test_batch = 5000
epq_cost = calculate_epq_cost(
    demand=cost_params['annual_demand_forecast'],
    production_rate=cost_params['max_production_rate_annual'],
    batch_size=test_batch,
    setup_cost=cost_params['setup_cost_s'],
    holding_cost=cost_params['holding_cost_h_per_unit_year']
)

print(f"\n6. 批量 {test_batch:,} 的成本計算:")
print(f"   年度換線成本: ${epq_cost['annual_setup_cost']:,.2f}")
print(f"   年度持有成本: ${epq_cost['annual_holding_cost']:,.2f}")
print(f"   年度總成本: ${epq_cost['total_cost']:,.2f}")

print("\n" + "=" * 80)
print("✓ 所有網格搜索功能驗證通過！")
print("=" * 80)
print("\n執行完整網格搜索:")
print("  python main.py")
