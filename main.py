"""
主控程式：執行製造模擬並計算 KPI
支援全參數掃描優化實驗
"""

import json
import pandas as pd
from simulation_model import ManufacturingSystem
import copy
from math import sqrt
import matplotlib.pyplot as plt
import matplotlib
import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False
def prepare_production_queue(orders, forced_batch_size=None, tail_merge_threshold=0.2):
    """
    實作 EDD (Earliest Due Date) 排序與拆單邏輯（含尾數合併）
    
    功能：
    1. 依照 due_date_day 排序訂單（EDD 規則）
    2. 根據 forced_batch_size 拆分訂單為多個生產批次
    3. 尾數合併：若最後一批數量過小（< 批量 × 閾值），則合併到前一批
    4. 每個批次繼承原訂單的交期和優先級
    
    Args:
        orders: 原始訂單列表
        forced_batch_size: 強制批量大小（若為 None 則不拆單）
        tail_merge_threshold: 尾數合併閾值（預設 0.2，即 20%）
    
    Returns:
        List[Dict]: 排序並拆分後的生產批次佇列
    """
    # Step 1: 依照交期排序 (EDD - Earliest Due Date)
    sorted_orders = sorted(orders, key=lambda x: (x.get('due_date_day', 999), x.get('priority', 5)))
    
    # Step 2: 如果沒有指定批量大小，直接回傳排序後的訂單
    if not forced_batch_size:
        return sorted_orders
    
    # Step 3: 拆單邏輯 (Batching with Tail Merging)
    batch_queue = []
    global_batch_counter = 1
    
    for order in sorted_orders:
        order_id = order['order_id']
        order_quantity = order['quantity']
        
        # 計算完整批次數和餘數
        num_full_batches = order_quantity // forced_batch_size
        remainder = order_quantity % forced_batch_size
        
        # 尾數合併邏輯
        merge_threshold = forced_batch_size * tail_merge_threshold
        
        # 決定最終批次數
        if remainder > 0 and remainder < merge_threshold and num_full_batches > 0:
            # 餘數過小且有完整批次：合併到最後一批
            num_batches = num_full_batches
            last_batch_qty = forced_batch_size + remainder
        elif remainder >= merge_threshold:
            # 餘數夠大：建立獨立批次
            num_batches = num_full_batches + 1
            last_batch_qty = remainder
        elif num_full_batches == 0:
            # 訂單總量小於批量：建立單一批次
            num_batches = 1
            last_batch_qty = order_quantity
        else:
            # 整除情況：最後一批就是完整批量
            num_batches = num_full_batches
            last_batch_qty = forced_batch_size
        
        # 建立批次物件
        for sub_batch_index in range(1, num_batches + 1):
            # 判斷當前批次的數量
            if sub_batch_index < num_batches:
                current_batch_qty = forced_batch_size  # 前面的批次都是完整批量
            else:
                current_batch_qty = last_batch_qty  # 最後一批可能不同
            
            # 建立批次物件（繼承原訂單的交期和屬性）
            batch = {
                'order_id': f"{order_id}_B{sub_batch_index}",  # 批次ID，如 WO-001_B1
                'batch_id': f"{order_id}_B{sub_batch_index}",
                'original_order_id': order_id,  # 原始訂單編號
                'product_id': order['product_id'],
                'quantity': current_batch_qty,
                'due_date_day': order.get('due_date_day', 999),  # 繼承交期
                'priority': order.get('priority', 5),  # 繼承優先級
                'batch_number': global_batch_counter,  # 全域批次編號
                'sub_batch_index': sub_batch_index,  # 子批次序號
                'total_sub_batches': num_batches  # 總拆分批次數
            }
            
            batch_queue.append(batch)
            global_batch_counter += 1
    
    return batch_queue
def calculate_epq_cost(demand, production_rate, batch_size, setup_cost, holding_cost):
    """
    計算 EPQ (Economic Production Quantity) 模型的總成本
    
    Args:
        demand: 年需求量
        production_rate: 年最大生產率
        batch_size: 批量大小
        setup_cost: 每次換線成本
        holding_cost: 單位年持有成本
    
    Returns:
        dict: 包含各項成本的字典
    """
    if batch_size == 0:
        return {
            'annual_setup_cost': float('inf'),
            'annual_holding_cost': float('inf'),
            'total_cost': float('inf')
        }
    
    # 年度換線次數 = 年需求 / 批量
    num_setups_per_year = demand / batch_size
    
    # 年度換線成本 = 換線次數 × 單次換線成本
    annual_setup_cost = num_setups_per_year * setup_cost
    
    # 年度持有成本 = (批量 / 2) × (1 - 需求率/生產率) × 單位持有成本
    # 這考慮了生產速度大於需求速度時的庫存累積
    if production_rate > 0:
        annual_holding_cost = (batch_size / 2) * (1 - demand / production_rate) * holding_cost
    else:
        annual_holding_cost = (batch_size / 2) * holding_cost
    
    # 總成本
    total_cost = annual_setup_cost + annual_holding_cost
    
    return {
        'annual_setup_cost': annual_setup_cost,
        'annual_holding_cost': annual_holding_cost,
        'total_cost': total_cost
    }


def calculate_optimal_epq(demand, production_rate, setup_cost, holding_cost):
    """
    計算理論最佳 EPQ 批量
    
    Formula: Q* = sqrt((2 × D × S) / (H × (1 - D/P)))
    
    Args:
        demand: 年需求量 (D)
        production_rate: 年最大生產率 (P)
        setup_cost: 每次換線成本 (S)
        holding_cost: 單位年持有成本 (H)
    
    Returns:
        float: 最佳批量
    """
    if production_rate <= demand:
        # 如果生產率小於等於需求率，無法使用 EPQ，退回 EOQ
        return sqrt((2 * demand * setup_cost) / holding_cost)
    
    optimal_batch_size = sqrt(
        (2 * demand * setup_cost) / 
        (holding_cost * (1 - demand / production_rate))
    )
    
    return optimal_batch_size


def run_single_simulation(config_file='aps_data.json', carrier_count=None, jig_count=None, simulation_days=None, forced_batch_size=None, tail_merge_threshold=0.2):
    """
    執行單次模擬
    
    Args:
        config_file: JSON 配置檔案路徑
        carrier_count: 載具數量（若指定則覆蓋配置檔案）
        jig_count: 治具數量（若指定則覆蓋配置檔案）
        simulation_days: 模擬天數（若指定則覆蓋配置檔案）
        forced_batch_size: 強制批量大小（用於拆單實驗）
        tail_merge_threshold: 尾數合併閾值（預設 0.2，即 20%）
    
    Returns:
        dict: 包含總產出、平均製造週期等 KPI 的字典
    """
    # 讀取配置並修改參數
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 使用 EDD 規則準備生產佇列（含尾數合併）
    batch_queue = prepare_production_queue(config['orders'], forced_batch_size, tail_merge_threshold)
    
    # 如果指定了參數，則覆蓋配置
    if carrier_count is not None:
        for res in config['resources']:
            if res['id'] == 'RES_CARRIER_POOL':
                res['capacity'] = carrier_count
    
    if jig_count is not None:
        for res in config['resources']:
            if res['id'] == 'RES_JIG_POOL_A':
                res['capacity'] = jig_count
    
    if simulation_days is not None:
        config['scenario_info']['simulation_days'] = simulation_days
    
    # 將修改後的配置寫入臨時檔案
    temp_config_file = 'temp_config.json'
    with open(temp_config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    # 建立模擬系統
    system = ManufacturingSystem(temp_config_file, forced_batch_size=forced_batch_size)
    
    # 執行模擬（傳入 EDD 排序的批次佇列）
    results_df = system.run_simulation(batch_queue=batch_queue)
    
    # 計算 KPI
    if results_df.empty:
        return {
            'total_throughput': 0,
            'avg_lead_time': 0,
            'completed_orders': 0,
            'max_lead_time': 0,
            'min_lead_time': 0,
            'simulation_time': 0,
            'results_dataframe': results_df
        }
    
    # 總產出 (Throughput): 所有完成訂單的總產量
    total_throughput = results_df['output_quantity'].sum()
    
    # 平均製造週期 (Lead Time): 所有訂單的平均總耗時
    avg_lead_time = results_df['total_time'].mean()
    
    # 完成訂單數
    completed_orders = len(results_df)
    
    # 最大製造週期
    max_lead_time = results_df['total_time'].max()
    
    # 最小製造週期
    min_lead_time = results_df['total_time'].min()
    
    # 計算模擬時間範圍
    simulation_start = results_df['start_time'].min()
    simulation_end = results_df['end_time'].max()
    total_simulation_time = simulation_end - simulation_start
    
    kpi = {
        'total_throughput': int(total_throughput),
        'avg_lead_time': float(avg_lead_time),
        'max_lead_time': float(max_lead_time),
        'min_lead_time': float(min_lead_time),
        'completed_orders': int(completed_orders),
        'simulation_time': float(total_simulation_time),
        'results_dataframe': results_df
    }
    
    return kpi


def print_kpi_summary(kpi):
    """
    印出 KPI 摘要報表
    
    Args:
        kpi: KPI 字典
    """
    print("\n" + "=" * 80)
    print("模擬 KPI 摘要報表")
    print("=" * 80)
    print(f"完成訂單數量: {kpi['completed_orders']} 筆")
    print(f"總產出 (Throughput): {kpi['total_throughput']:,} 個小板")
    print(f"平均製造週期 (Avg Lead Time): {kpi['avg_lead_time']:.1f} 分鐘 ({kpi['avg_lead_time']/60:.1f} 小時)")
    print(f"最大製造週期 (Max Lead Time): {kpi['max_lead_time']:.1f} 分鐘 ({kpi['max_lead_time']/60:.1f} 小時)")
    print(f"最小製造週期 (Min Lead Time): {kpi['min_lead_time']:.1f} 分鐘 ({kpi['min_lead_time']/60:.1f} 小時)")
    print(f"實際使用模擬時間: {kpi['simulation_time']:.1f} 分鐘 ({kpi['simulation_time']/60/24:.1f} 天)")
    print("=" * 80)


def analyze_results(kpi):
    """
    進階分析結果
    
    Args:
        kpi: KPI 字典
    """
    results_df = kpi['results_dataframe']
    
    print("\n" + "=" * 80)
    print("詳細訂單分析")
    print("=" * 80)
    
    # 顯示每個訂單的詳細資訊
    for idx, row in results_df.iterrows():
        print(f"\n訂單: {row['batch_id']}")
        print(f"  需求數量: {row['quantity']:,} 個")
        print(f"  實際產出: {row['output_quantity']:,} 個")
        print(f"  開始時間: {row['start_time']:.1f} 分鐘 (第 {row['start_time']/60/24:.1f} 天)")
        print(f"  完成時間: {row['end_time']:.1f} 分鐘 (第 {row['end_time']/60/24:.1f} 天)")
        print(f"  製造週期: {row['total_time']:.1f} 分鐘 ({row['total_time']/60:.1f} 小時)")
        print(f"  經過步驟: {row['steps_count']} 個")
        print(f"  步驟明細: {row['steps_detail']}")
    
    print("\n" + "=" * 80)


def run_optimization_experiments(config_file='aps_data.json'):
    """
    執行全參數掃描優化實驗（含批量大小）
    
    Args:
        config_file: JSON 配置檔案路徑
    
    Returns:
        pd.DataFrame: 包含所有實驗結果的 DataFrame
    """
    # 讀取配置檔案
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 取得優化選項
    opt_options = config.get('optimization_experiments', {})
    carrier_counts = opt_options.get('carrier_counts', [20])
    jig_counts = opt_options.get('jig_counts', [15])
    forced_batch_sizes = opt_options.get('forced_batch_sizes', [5000, 10000])
    simulation_days = config['scenario_info'].get('simulation_days', 30)
    
    # 取得成本參數
    cost_params = config['cost_parameters']
    demand = cost_params['annual_demand_forecast']
    production_rate = cost_params['max_production_rate_annual']
    setup_cost = cost_params['setup_cost_s']
    holding_cost = cost_params['holding_cost_h_per_unit_year']
    
    # 計算理論最佳 EPQ
    optimal_epq = calculate_optimal_epq(demand, production_rate, setup_cost, holding_cost)
    
    print("\n" + "=" * 80)
    print("EPQ 理論分析")
    print("=" * 80)
    print(f"年需求量 (D): {demand:,} 個/年")
    print(f"年最大生產率 (P): {production_rate:,} 個/年")
    print(f"換線成本 (S): ${setup_cost:,}")
    print(f"單位持有成本 (H): ${holding_cost}/個/年")
    print(f"理論最佳批量 (Q*): {optimal_epq:,.0f} 個")
    print("=" * 80)
    
    # 計算總實驗數（加入批量大小這一層）
    total_experiments = len(carrier_counts) * len(jig_counts) * len(forced_batch_sizes)
    
    print(f"\n開始執行優化實驗...")
    print(f"載具選項: {carrier_counts}")
    print(f"治具選項: {jig_counts}")
    print(f"批量選項: {forced_batch_sizes}")
    print(f"模擬天數: {simulation_days}")
    print(f"總實驗數: {total_experiments}")
    print("=" * 80)
    
    # 儲存所有實驗結果
    experiment_results = []
    experiment_id = 0
    
    # 四層迴圈：批量 × 載具 × 治具
    for batch_size in forced_batch_sizes:
        for carrier_count in carrier_counts:
            for jig_count in jig_counts:
                experiment_id += 1
                
                print(f"\n實驗 {experiment_id}/{total_experiments}")
                print(f"參數: 批量={batch_size}, 載具={carrier_count}, 治具={jig_count}")
                print("-" * 80)
                
                try:
                    # 執行模擬（傳入強制批量大小）
                    kpi = run_single_simulation(
                        config_file=config_file,
                        carrier_count=carrier_count,
                        jig_count=jig_count,
                        simulation_days=simulation_days,
                        forced_batch_size=batch_size
                    )
                    
                    # 使用強制批量大小計算 EPQ 成本（這是理論成本）
                    epq_costs = calculate_epq_cost(
                        demand=demand,
                        production_rate=production_rate,
                        batch_size=batch_size,
                        setup_cost=setup_cost,
                        holding_cost=holding_cost
                    )
                    
                    # 儲存結果
                    result = {
                        'experiment_id': experiment_id,
                        'forced_batch_size': batch_size,
                        'carrier_count': carrier_count,
                        'jig_count': jig_count,
                        'simulation_days': simulation_days,
                        'completed_orders': kpi['completed_orders'],
                        'total_throughput': kpi['total_throughput'],
                        'avg_lead_time_min': kpi['avg_lead_time'],
                        'avg_lead_time_hours': kpi['avg_lead_time'] / 60,
                        'max_lead_time_min': kpi['max_lead_time'],
                        'min_lead_time_min': kpi['min_lead_time'],
                        'simulation_time_min': kpi['simulation_time'],
                        'simulation_time_days': kpi['simulation_time'] / 60 / 24,
                        'annual_setup_cost': epq_costs['annual_setup_cost'],
                        'annual_holding_cost': epq_costs['annual_holding_cost'],
                        'total_cost': epq_costs['total_cost']
                    }
                    
                    experiment_results.append(result)
                    
                    print(f"完成批次: {kpi['completed_orders']} 個")
                    print(f"總產出: {kpi['total_throughput']:,} 個")
                    print(f"平均週期: {kpi['avg_lead_time']/60:.1f} 小時")
                    print(f"理論年度成本: ${epq_costs['total_cost']:,.2f}")
                    
                except Exception as e:
                    print(f"實驗失敗: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    # 記錄失敗的實驗
                    result = {
                        'experiment_id': experiment_id,
                        'forced_batch_size': batch_size,
                        'carrier_count': carrier_count,
                        'jig_count': jig_count,
                        'simulation_days': simulation_days,
                        'completed_orders': 0,
                        'total_throughput': 0,
                        'avg_lead_time_min': 0,
                        'avg_lead_time_hours': 0,
                        'max_lead_time_min': 0,
                        'min_lead_time_min': 0,
                        'simulation_time_min': 0,
                        'simulation_time_days': 0,
                        'annual_setup_cost': float('inf'),
                        'annual_holding_cost': float('inf'),
                        'total_cost': float('inf')
                    }
                    experiment_results.append(result)
    
    # 轉換為 DataFrame
    results_df = pd.DataFrame(experiment_results)
    
    return results_df, optimal_epq


def plot_optimization_results(results_df, optimal_epq):
    """
    繪製優化結果圖表（雙圖表：成本 + 週期時間）
    
    Args:
        results_df: 實驗結果 DataFrame
        optimal_epq: 理論最佳 EPQ 批量
    """
    print("\n" + "=" * 80)
    print("繪製優化結果圖表")
    print("=" * 80)
    
    # 定義載具成本（CAPEX）
    CARRIER_COST = 5000  # 每個載具成本 5,000 元
    
    # 計算真實總成本（EPQ 成本 + 載具資本支出）
    results_df['real_total_cost'] = results_df['total_cost'] + (results_df['carrier_count'] * CARRIER_COST)
    
    # 建立雙圖表
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 7))
    
    # 取得不同的載具數量
    carrier_counts = sorted(results_df['carrier_count'].unique())
    
    # 定義顏色
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
    
    # ========== 圖表 1: 經濟與物理視角 (Real Total Cost vs Batch Size) ==========
    for idx, carrier_count in enumerate(carrier_counts):
        # 篩選該載具數量的資料
        subset = results_df[results_df['carrier_count'] == carrier_count].copy()
        
        # 按批量大小排序
        subset = subset.sort_values('forced_batch_size')
        
        # 繪製線條（使用 real_total_cost）
        ax1.plot(
            subset['forced_batch_size'], 
            subset['real_total_cost'],
            marker='o',
            linewidth=2.5,
            markersize=9,
            color=colors[idx % len(colors)],
            label=f'載具數量 = {int(carrier_count)} (成本 + ${CARRIER_COST * int(carrier_count):,})',
            alpha=0.8
        )
    
    # 繪製理論最佳批量的垂直線
    ax1.axvline(x=optimal_epq, color='red', linestyle='--', linewidth=2.5, 
                label=f'理論最佳批量 = {optimal_epq:,.0f}', alpha=0.7)
    
    # 設定圖表 1 的標題和標籤
    ax1.set_xlabel('批量大小 (Batch Size)', fontsize=13, fontweight='bold')
    ax1.set_ylabel('年度總成本 (Real Total Cost, NTD)', fontsize=13, fontweight='bold')
    ax1.set_title('經濟與物理視角\n批量大小 vs 年度總成本 (含載具 CAPEX)', fontsize=15, fontweight='bold', pad=15)
    
    # 設定圖例
    ax1.legend(loc='best', fontsize=10, framealpha=0.9)
    
    # 設定網格
    ax1.grid(True, alpha=0.3, linestyle='--', linewidth=0.8)
    
    # 格式化 Y 軸為千位分隔符
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    ax1.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:,.0f}'))
    
    # 設定刻度大小
    ax1.tick_params(axis='both', labelsize=10)
    
    # ========== 圖表 2: 時間效率視角 (Lead Time vs Batch Size) ==========
    for idx, carrier_count in enumerate(carrier_counts):
        # 篩選該載具數量的資料
        subset = results_df[results_df['carrier_count'] == carrier_count].copy()
        
        # 按批量大小排序
        subset = subset.sort_values('forced_batch_size')
        
        # 繪製線條（使用平均週期時間）
        ax2.plot(
            subset['forced_batch_size'], 
            subset['avg_lead_time_hours'],
            marker='s',
            linewidth=2.5,
            markersize=9,
            color=colors[idx % len(colors)],
            label=f'載具數量 = {int(carrier_count)}',
            alpha=0.8
        )
    
    # 繪製理論最佳批量的垂直線
    ax2.axvline(x=optimal_epq, color='red', linestyle='--', linewidth=2.5, 
                label=f'理論最佳批量 = {optimal_epq:,.0f}', alpha=0.7)
    
    # 設定圖表 2 的標題和標籤
    ax2.set_xlabel('批量大小 (Batch Size)', fontsize=13, fontweight='bold')
    ax2.set_ylabel('平均製造週期 (Average Lead Time, Hours)', fontsize=13, fontweight='bold')
    ax2.set_title('時間效率視角\n批量大小 vs 平均製造週期', fontsize=15, fontweight='bold', pad=15)
    
    # 設定圖例
    ax2.legend(loc='best', fontsize=10, framealpha=0.9)
    
    # 設定網格
    ax2.grid(True, alpha=0.3, linestyle='--', linewidth=0.8)
    
    # 格式化 X 軸為千位分隔符
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:,.0f}'))
    
    # 設定刻度大小
    ax2.tick_params(axis='both', labelsize=10)
    
    # 調整整體布局
    plt.tight_layout()
    
    # 儲存圖表
    output_file = 'result_chart.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"圖表已儲存至: {output_file}")
    print(f"  - 圖表 1: 經濟與物理視角 (成本含載具 CAPEX: ${CARRIER_COST:,}/個)")
    print(f"  - 圖表 2: 時間效率視角 (平均製造週期)")
    
    # 顯示圖表（如果在互動環境中）
    # plt.show()
    
    plt.close()


def main():
    """主程式入口"""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "伺服器電源製造模擬系統" + " " * 20 + "║")
    print("║" + " " * 20 + "全參數掃描優化實驗" + " " * 22 + "║")
    print("╚" + "═" * 78 + "╝")
    
    config_file = 'aps_data.json'
    
    # 執行優化實驗
    results_df, optimal_epq = run_optimization_experiments(config_file)
    
    # 顯示所有實驗結果
    print("\n" + "=" * 80)
    print("所有實驗結果")
    print("=" * 80)
    print(results_df.to_string(index=False))
    
    # 找出總成本最低的方案
    if not results_df.empty and results_df['total_cost'].min() < float('inf'):
        best_result = results_df.loc[results_df['total_cost'].idxmin()]
        
        print("\n" + "=" * 80)
        print("最佳方案 (最低總成本)")
        print("=" * 80)
        print(f"實驗編號: {best_result['experiment_id']}")
        print(f"強制批量: {best_result['forced_batch_size']:,.0f} 個 (理論最佳: {optimal_epq:,.0f} 個)")
        print(f"載具數量: {best_result['carrier_count']} 個")
        print(f"治具數量: {best_result['jig_count']} 個")
        print(f"模擬天數: {best_result['simulation_days']} 天")
        print(f"完成訂單: {best_result['completed_orders']} 筆")
        print(f"總產出: {best_result['total_throughput']:,.0f} 個")
        print(f"平均製造週期: {best_result['avg_lead_time_hours']:.1f} 小時")
        print(f"年度換線成本: ${best_result['annual_setup_cost']:,.2f}")
        print(f"年度持有成本: ${best_result['annual_holding_cost']:,.2f}")
        print(f"年度總成本: ${best_result['total_cost']:,.2f}")
        print("=" * 80)
        
        # 找出產出最高的方案
        best_throughput = results_df.loc[results_df['total_throughput'].idxmax()]
        
        print("\n" + "=" * 80)
        print("最高產出方案")
        print("=" * 80)
        print(f"實驗編號: {best_throughput['experiment_id']}")
        print(f"載具數量: {best_throughput['carrier_count']} 個")
        print(f"治具數量: {best_throughput['jig_count']} 個")
        print(f"總產出: {best_throughput['total_throughput']:,.0f} 個")
        print(f"年度總成本: ${best_throughput['total_cost']:,.2f}")
        print("=" * 80)
        
        # 找出週期時間最短的方案
        valid_results = results_df[results_df['avg_lead_time_min'] > 0]
        if not valid_results.empty:
            best_leadtime = valid_results.loc[valid_results['avg_lead_time_min'].idxmin()]
            
            print("\n" + "=" * 80)
            print("最短週期時間方案")
            print("=" * 80)
            print(f"實驗編號: {best_leadtime['experiment_id']}")
            print(f"載具數量: {best_leadtime['carrier_count']} 個")
            print(f"治具數量: {best_leadtime['jig_count']} 個")
            print(f"平均製造週期: {best_leadtime['avg_lead_time_hours']:.1f} 小時")
            print(f"年度總成本: ${best_leadtime['total_cost']:,.2f}")
            print("=" * 80)
    
    # 儲存結果
    output_file = 'optimization_results.csv'
    results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n所有實驗結果已儲存至: {output_file}")
    
    # 繪製圖表
    plot_optimization_results(results_df, optimal_epq)
    
    print("\n" + "=" * 80)
    print("優化實驗完成")
    print("=" * 80 + "\n")


if __name__ == '__main__':
    main()
