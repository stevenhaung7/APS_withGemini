"""
APS 測試資料生成器
依據現行系統架構產生多樣化的工單 JSON 測試資料
================================================================================
產生策略：
1. 訂單數量變化：小批 (5K-10K)、中批 (15K-25K)、大批 (30K-50K)
2. 交期分佈：緊急 (1-3天)、正常 (4-10天)、寬鬆 (11-20天)
3. 產品類型：維持 PROD_SB_MODEL_X 符合現有配置
4. 多種測試情境：交期壓力測試、產能負荷測試、混合訂單測試
================================================================================
"""

import json
import random
from datetime import datetime
from pathlib import Path

def generate_test_orders(scenario_type='mixed'):
    """
    產生測試工單資料
    
    Args:
        scenario_type: 測試情境類型
            - 'mixed': 混合訂單（預設）
            - 'urgent': 全部緊急交期
            - 'large_batch': 大批量測試
            - 'small_batch': 小批量測試
            - 'capacity_stress': 產能壓力測試
    
    Returns:
        list: 工單列表
    """
    orders = []
    
    if scenario_type == 'mixed':
        # 混合訂單：20筆訂單，數量與交期隨機分佈
        order_configs = [
            # (數量範圍, 交期範圍)
            ((5000, 10000), (8, 12)),    # 小批量，寬鬆交期
            ((15000, 20000), (5, 8)),    # 中批量，正常交期
            ((30000, 40000), (10, 15)),  # 大批量，正常交期
            ((8000, 12000), (2, 4)),     # 小批量，緊急交期
            ((25000, 35000), (6, 10)),   # 中大批量，正常交期
        ]
        
        wo_id = 1
        for _ in range(4):  # 重複4次產生20筆
            for qty_range, due_range in order_configs:
                orders.append({
                    'order_id': f'WO-{wo_id:03d}',
                    'product_id': 'PROD_SB_MODEL_X',
                    'quantity': random.randint(*qty_range),
                    'due_date_day': random.randint(*due_range)
                })
                wo_id += 1
    
    elif scenario_type == 'urgent':
        # 緊急交期測試：15筆訂單，全部1-3天交期
        for i in range(1, 16):
            orders.append({
                'order_id': f'WO-{i:03d}',
                'product_id': 'PROD_SB_MODEL_X',
                'quantity': random.randint(10000, 30000),
                'due_date_day': random.randint(1, 3)
            })
    
    elif scenario_type == 'large_batch':
        # 大批量測試：10筆訂單，每筆30K-50K
        for i in range(1, 11):
            orders.append({
                'order_id': f'WO-{i:03d}',
                'product_id': 'PROD_SB_MODEL_X',
                'quantity': random.randint(30000, 50000),
                'due_date_day': random.randint(5, 15)
            })
    
    elif scenario_type == 'small_batch':
        # 小批量測試：25筆訂單，每筆5K-12K
        for i in range(1, 26):
            orders.append({
                'order_id': f'WO-{i:03d}',
                'product_id': 'PROD_SB_MODEL_X',
                'quantity': random.randint(5000, 12000),
                'due_date_day': random.randint(3, 10)
            })
    
    elif scenario_type == 'capacity_stress':
        # 產能壓力測試：30筆訂單，高需求量 + 緊湊交期
        for i in range(1, 31):
            orders.append({
                'order_id': f'WO-{i:03d}',
                'product_id': 'PROD_SB_MODEL_X',
                'quantity': random.randint(20000, 40000),
                'due_date_day': random.randint(2, 8)
            })
    
    return orders


def create_test_config(scenario_type='mixed', output_filename=None):
    """
    產生完整的測試配置檔案（基於 aps_data.json 架構）
    
    Args:
        scenario_type: 測試情境類型
        output_filename: 輸出檔名（若為 None 則自動命名）
    
    Returns:
        str: 輸出檔案路徑
    """
    # 讀取原始配置作為模板
    base_config_path = Path('aps_data.json')
    if not base_config_path.exists():
        raise FileNotFoundError("找不到 aps_data.json 原始配置檔案")
    
    with open(base_config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 替換工單資料
    config['orders'] = generate_test_orders(scenario_type)
    
    # 更新情境資訊
    scenario_names = {
        'mixed': '混合訂單測試',
        'urgent': '緊急交期壓力測試',
        'large_batch': '大批量訂單測試',
        'small_batch': '小批量訂單測試',
        'capacity_stress': '產能壓力測試'
    }
    
    config['scenario_info']['name'] = f"Test_{scenario_type}"
    config['scenario_info']['description'] = (
        f"{scenario_names.get(scenario_type, '測試情境')} - "
        f"共 {len(config['orders'])} 筆工單"
    )
    
    # 自動產生檔名
    if output_filename is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_filename = f'test_data_{scenario_type}_{timestamp}.json'
    
    # 儲存檔案
    output_path = Path(output_filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    return str(output_path)


def generate_all_scenarios():
    """產生所有情境的測試資料"""
    scenarios = ['mixed', 'urgent', 'large_batch', 'small_batch', 'capacity_stress']
    
    print("=" * 80)
    print("APS 測試資料生成器")
    print("=" * 80)
    
    generated_files = []
    
    for scenario in scenarios:
        try:
            filepath = create_test_config(scenario)
            
            # 讀取產生的資料以顯示統計
            with open(filepath, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            orders = config['orders']
            total_quantity = sum(order['quantity'] for order in orders)
            avg_quantity = total_quantity / len(orders)
            min_due = min(order['due_date_day'] for order in orders)
            max_due = max(order['due_date_day'] for order in orders)
            
            print(f"\n✅ 已產生：{filepath}")
            print(f"   情境類型：{config['scenario_info']['description']}")
            print(f"   工單數量：{len(orders)} 筆")
            print(f"   總需求量：{total_quantity:,} 個")
            print(f"   平均訂單：{avg_quantity:,.0f} 個")
            print(f"   交期範圍：D{min_due} ~ D{max_due}")
            
            # 顯示前3筆工單
            print(f"   範例工單：")
            for i, order in enumerate(orders[:3], 1):
                print(f"      {i}. {order['order_id']}: {order['quantity']:,} 個, 交期 D{order['due_date_day']}")
            
            generated_files.append(filepath)
            
        except Exception as e:
            print(f"\n❌ 產生 {scenario} 失敗: {str(e)}")
    
    print("\n" + "=" * 80)
    print(f"總計產生 {len(generated_files)} 個測試資料檔案")
    print("=" * 80)
    
    return generated_files


def create_custom_orders(order_specs):
    """
    產生自訂工單（給進階使用者）
    
    Args:
        order_specs: 工單規格列表，格式：
            [
                {'id': 'WO-001', 'quantity': 20000, 'due_day': 5},
                {'id': 'WO-002', 'quantity': 15000, 'due_day': 3},
                ...
            ]
    
    Returns:
        str: 輸出檔案路徑
    """
    # 讀取原始配置
    with open('aps_data.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 轉換為標準格式
    orders = []
    for spec in order_specs:
        orders.append({
            'order_id': spec['id'],
            'product_id': 'PROD_SB_MODEL_X',
            'quantity': spec['quantity'],
            'due_date_day': spec['due_day']
        })
    
    config['orders'] = orders
    config['scenario_info']['name'] = "Custom_Test"
    config['scenario_info']['description'] = f"自訂測試情境 - 共 {len(orders)} 筆工單"
    
    # 儲存
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_path = f'test_data_custom_{timestamp}.json'
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已產生自訂測試資料：{output_path}")
    return output_path


if __name__ == '__main__':
    # 產生所有預設情境
    print("\n正在產生所有測試情境...\n")
    files = generate_all_scenarios()
    
    print("\n" + "=" * 80)
    print("使用說明")
    print("=" * 80)
    print("1. 直接使用產生的檔案執行模擬：")
    print("   python main.py  # 需先修改 config_file 參數")
    print("")
    print("2. 在 Python 腳本中使用：")
    print("   from main import run_single_simulation")
    print("   kpi = run_single_simulation(config_file='test_data_mixed_XXXXXX.json')")
    print("")
    print("3. 產生自訂工單：")
    print("   from generate_test_data import create_custom_orders")
    print("   specs = [")
    print("       {'id': 'WO-001', 'quantity': 25000, 'due_day': 7},")
    print("       {'id': 'WO-002', 'quantity': 18000, 'due_day': 4}")
    print("   ]")
    print("   create_custom_orders(specs)")
    print("=" * 80)
