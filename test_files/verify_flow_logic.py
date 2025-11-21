"""
驗證 FLOW 製程邏輯修正
比較修正前後的時間計算差異
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json

# 讀取配置
with open('aps_data.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 取得製程步驟
routes = config['routes'][0]['steps']

print("=" * 80)
print("FLOW 製程邏輯驗證")
print("=" * 80)

# 模擬參數
num_large_boards = 167  # 以 WO-001-1 為例 (2500 個小板 / 15 = 167 張大板)

print(f"\n測試案例: {num_large_boards} 張大板")
print("-" * 80)

for step in routes:
    step_name = step['step_name']
    setup_time = step.get('setup_time_min', 0)
    process_time = step.get('process_time_per_unit_min', 0)
    cycle_time = step.get('cycle_time_per_unit_min', None)
    process_type = step.get('process_type', 'BATCH')
    
    print(f"\n步驟: {step_name}")
    print(f"  製程類型: {process_type}")
    print(f"  換線時間: {setup_time} 分鐘")
    print(f"  單片處理時間: {process_time} 分鐘/張")
    
    # 舊邏輯：批次處理
    old_total = setup_time + (process_time * num_large_boards)
    print(f"\n  【舊邏輯 - 批次處理】")
    print(f"    總時間 = {setup_time} + ({process_time} × {num_large_boards})")
    print(f"    總時間 = {old_total} 分鐘 ({old_total/60:.1f} 小時)")
    
    # 新邏輯：依製程類型計算
    if process_type == 'FLOW':
        if cycle_time:
            print(f"  節拍時間: {cycle_time} 分鐘/張")
        else:
            cycle_time = process_time * 0.2  # 預設為 20%
            print(f"  節拍時間 (預設): {cycle_time} 分鐘/張 (單片時間的 20%)")
        
        new_total = setup_time + process_time + (num_large_boards - 1) * cycle_time
        print(f"\n  【新邏輯 - 連續流水線】")
        print(f"    總時間 = {setup_time} + {process_time} + ({num_large_boards - 1} × {cycle_time})")
        print(f"    總時間 = {new_total:.1f} 分鐘 ({new_total/60:.1f} 小時)")
        
        # 計算改善
        time_saved = old_total - new_total
        improvement = (time_saved / old_total) * 100
        print(f"\n  ⏱️  時間節省: {time_saved:.1f} 分鐘 ({time_saved/60:.1f} 小時)")
        print(f"  📊 改善率: {improvement:.1f}%")
    else:
        new_total = old_total
        print(f"\n  【新邏輯 - 批次處理】")
        print(f"    總時間 = {new_total} 分鐘 ({new_total/60:.1f} 小時)")
        print(f"    (與舊邏輯相同)")

print("\n" + "=" * 80)
print("總結")
print("=" * 80)

# 計算總改善
wave_solder = routes[0]
cooling = routes[1]

old_wave = wave_solder.get('setup_time_min', 0) + wave_solder['process_time_per_unit_min'] * num_large_boards
old_cool = cooling.get('setup_time_min', 0) + cooling['process_time_per_unit_min'] * num_large_boards
old_total = old_wave + old_cool

new_wave = wave_solder.get('setup_time_min', 0) + wave_solder['process_time_per_unit_min'] + \
           (num_large_boards - 1) * wave_solder.get('cycle_time_per_unit_min', wave_solder['process_time_per_unit_min'] * 0.2)
new_cool = cooling.get('setup_time_min', 0) + cooling['process_time_per_unit_min'] + \
           (num_large_boards - 1) * cooling.get('cycle_time_per_unit_min', cooling['process_time_per_unit_min'] * 0.2)
new_total = new_wave + new_cool

print(f"\n舊邏輯總時間: {old_total:.1f} 分鐘 ({old_total/60:.1f} 小時 ≈ {old_total/60/24:.2f} 天)")
print(f"新邏輯總時間: {new_total:.1f} 分鐘 ({new_total/60:.1f} 小時 ≈ {new_total/60/24:.2f} 天)")
print(f"\n總時間節省: {old_total - new_total:.1f} 分鐘 ({(old_total - new_total)/60:.1f} 小時)")
print(f"總改善率: {((old_total - new_total) / old_total * 100):.1f}%")

print("\n✅ FLOW 製程邏輯驗證完成！")
