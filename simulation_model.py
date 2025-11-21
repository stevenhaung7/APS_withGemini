"""
伺服器電源製造模擬器
使用 SimPy 進行離散事件模擬
"""

import simpy
import json
import pandas as pd
from math import ceil
from typing import Dict, List, Any
import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')





class Monitor:
    """監控類別：記錄模擬過程中的所有事件"""
    
    def __init__(self):
        self.records = []
        self.batch_data = {}  # 暫存每個 batch 的資料
    
    def record_batch_start(self, batch_id: str, start_time: float, quantity: int):
        """記錄 Batch 開始時間"""
        self.batch_data[batch_id] = {
            'batch_id': batch_id,
            'start_time': start_time,
            'quantity': quantity,
            'steps': [],
            'carrier_wait_time': 0  # 載具等待時間（分鐘）
        }
    
    def record_batch_step(self, batch_id: str, step_name: str, step_time: float):
        """記錄 Batch 經過的步驟"""
        if batch_id in self.batch_data:
            self.batch_data[batch_id]['steps'].append({
                'step_name': step_name,
                'time': step_time
            })
    
    def record_carrier_wait_time(self, batch_id: str, wait_time: float):
        """記錄載具等待時間（從取得載具到機器開始加工的時間）"""
        if batch_id in self.batch_data:
            # 累加每個步驟的載具等待時間
            self.batch_data[batch_id]['carrier_wait_time'] += wait_time
    
    def record_batch_complete(self, batch_id: str, end_time: float, output_quantity: int):
        """記錄 Batch 完成時間與產出數量"""
        if batch_id in self.batch_data:
            data = self.batch_data[batch_id]
            data['end_time'] = end_time
            data['output_quantity'] = output_quantity
            data['total_time'] = end_time - data['start_time']
            self.records.append(data)
    
    def get_results(self) -> pd.DataFrame:
        """將記錄轉換為 Pandas DataFrame"""
        if not self.records:
            return pd.DataFrame()
        
        # 將 steps 轉換為字串以便於顯示
        formatted_records = []
        for record in self.records:
            formatted_record = {
                'batch_id': record['batch_id'],
                'start_time': record['start_time'],
                'end_time': record['end_time'],
                'total_time': record['total_time'],
                'quantity': record['quantity'],
                'output_quantity': record['output_quantity'],
                'carrier_wait_time_min': record.get('carrier_wait_time', 0),  # 載具等待時間（分鐘）
                'steps_count': len(record['steps']),
                'steps_detail': ' -> '.join([s['step_name'] for s in record['steps']])
            }
            formatted_records.append(formatted_record)
        
        return pd.DataFrame(formatted_records)


class ManufacturingSystem:
    """製造系統模擬器"""
    
    def __init__(self, config_file: str, forced_batch_size: int = None):
        """
        初始化製造系統
        
        Args:
            config_file: JSON 配置檔案路徑
            forced_batch_size: 強制批量大小（用於拆單）
        """
        # 讀取 JSON 配置
        with open(config_file, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        # 建立 SimPy 環境
        self.env = simpy.Environment()
        
        # 建立監控器
        self.monitor = Monitor()
        
        # 儲存強制批量大小
        self.forced_batch_size = forced_batch_size
        
        # 建立資源池
        self.resources = {}
        self._create_resources()
        
        # 解析產品資訊
        self.products = {p['id']: p for p in self.config['products']}
        
        # 解析製程路徑
        self.routes = {r['product_id']: r['steps'] for r in self.config['routes']}
    
    def _create_resources(self):
        """根據 JSON 配置建立所有資源"""
        for res in self.config['resources']:
            res_id = res['id']
            capacity = res['capacity']
            self.resources[res_id] = simpy.Resource(self.env, capacity=capacity)
            print(f"建立資源: {res['name']} (ID: {res_id}, 容量: {capacity})")
    
    def process_batch(self, order: Dict[str, Any]):
        """
        模擬一個 Batch 的完整製程流程
        
        Args:
            order: 訂單資訊
        """
        batch_id = order['order_id']
        product_id = order['product_id']
        order_quantity = order['quantity']
        
        # 記錄開始時間
        start_time = self.env.now
        self.monitor.record_batch_start(batch_id, start_time, order_quantity)
        
        # 找到對應的產品和製程路徑
        # 需要先找到生產的半成品（大板）
        large_board_id = None
        for pid, product in self.products.items():
            if product.get('type') == 'WIP':
                large_board_id = pid
                break
        
        if not large_board_id:
            print(f"錯誤: 找不到半成品定義")
            return
        
        # 計算需要多少張大板
        N = self.products[large_board_id].get('batch_conversion_ratio', 1)
        num_large_boards = ceil(order_quantity / N)
        
        print(f"\n[{self.env.now:.1f}] 開始處理訂單 {batch_id}")
        print(f"  需求數量: {order_quantity} 個小板")
        print(f"  需要大板: {num_large_boards} 張 (每張大板可產出 {N} 個小板)")
        
        # 取得製程步驟
        if large_board_id not in self.routes:
            print(f"錯誤: 找不到產品 {large_board_id} 的製程路徑")
            return
        
        steps = self.routes[large_board_id]
        
        # 用於追蹤佔用的資源
        held_resources = {}
        
        # 依序執行每個步驟
        for step in steps:
            step_seq = step['step_seq']
            step_name = step['step_name']
            resource_id = step.get('resource_id')
            setup_time = step.get('setup_time_min', 0)
            process_time_per_unit = step.get('process_time_per_unit_min', 0)
            required_auxiliary = step.get('required_auxiliary')
            
            print(f"[{self.env.now:.1f}] Step {step_seq}: {step_name}")
            
            # 用於記錄時間點
            time_carrier_acquired = None
            time_machine_start = None
            
            # 請求輔助資源（如載具、治具）
            if required_auxiliary and required_auxiliary in self.resources:
                if required_auxiliary not in held_resources:
                    print(f"  等待輔助資源: {required_auxiliary}")
                    aux_request = self.resources[required_auxiliary].request()
                    yield aux_request
                    time_carrier_acquired = self.env.now  # 記錄取得載具的時間
                    held_resources[required_auxiliary] = aux_request
                    print(f"  取得輔助資源: {required_auxiliary}")
            
            # 請求主資源（如機台）
            main_request = None
            if resource_id and resource_id in self.resources:
                print(f"  等待主資源: {resource_id}")
                main_request = self.resources[resource_id].request()
                yield main_request
                print(f"  取得主資源: {resource_id}")
            
            # 執行換線時間
            if setup_time > 0:
                print(f"  執行換線: {setup_time} 分鐘")
                yield self.env.timeout(setup_time)
            
            # 記錄機器開始加工的時間（換線完成後）
            time_machine_start = self.env.now
            
            # 計算並記錄載具等待時間
            if time_carrier_acquired is not None and time_machine_start is not None:
                carrier_wait_time = time_machine_start - time_carrier_acquired
                self.monitor.record_carrier_wait_time(batch_id, carrier_wait_time)
                if carrier_wait_time > 0:
                    print(f"  [等待] 載具等待時間: {carrier_wait_time:.1f} 分鐘")
            
            # 執行加工時間（依據製程類型計算）
            process_type = step.get('process_type', 'BATCH')  # 預設為 BATCH
            
            if process_type == 'FLOW':
                # 連續流水線：第一片需要完整時間，後續片僅需節拍時間
                # 總時間 = 第一片完整時間 + (數量-1) × 節拍時間
                cycle_time = step.get('cycle_time_per_unit_min', process_time_per_unit * 0.2)
                if num_large_boards > 0:
                    # 第一片進入到最後一片離開的時間
                    total_process_time = process_time_per_unit + (num_large_boards - 1) * cycle_time
                    print(f"  執行加工 (連續流): 第一片 {process_time_per_unit} 分 + {num_large_boards-1} 片 × {cycle_time} 分/片 = {total_process_time:.1f} 分鐘")
                else:
                    total_process_time = 0
            else:
                # 批次製程：每片都需要完整時間
                total_process_time = process_time_per_unit * num_large_boards
                print(f"  執行加工 (批次): {process_time_per_unit} 分鐘/張 × {num_large_boards} 張 = {total_process_time} 分鐘")
            
            if total_process_time > 0:
                yield self.env.timeout(total_process_time)
            
            # 記錄步驟完成
            self.monitor.record_batch_step(batch_id, step_name, self.env.now)
            
            # 釋放主資源
            if main_request:
                self.resources[resource_id].release(main_request)
                print(f"  釋放主資源: {resource_id}")
            
            # 檢查是否要在此步驟釋放輔助資源
            # 根據 JSON 的邏輯，載具在冷卻步驟之後才釋放
            # 如果下一個步驟不需要此輔助資源，則釋放
            next_step_needs_aux = False
            current_step_index = steps.index(step)
            if current_step_index < len(steps) - 1:
                next_step = steps[current_step_index + 1]
                if next_step.get('required_auxiliary') == required_auxiliary:
                    next_step_needs_aux = True
            
            # 如果這是最後一個需要此輔助資源的步驟，釋放它
            if required_auxiliary and required_auxiliary in held_resources and not next_step_needs_aux:
                self.resources[required_auxiliary].release(held_resources[required_auxiliary])
                print(f"  釋放輔助資源: {required_auxiliary}")
                del held_resources[required_auxiliary]
        
        # 釋放所有剩餘的資源
        for aux_id, aux_req in held_resources.items():
            self.resources[aux_id].release(aux_req)
            print(f"  釋放剩餘輔助資源: {aux_id}")
        
        # 計算最終產出數量
        output_quantity = num_large_boards * N
        
        # 記錄完成
        end_time = self.env.now
        self.monitor.record_batch_complete(batch_id, end_time, output_quantity)
        
        print(f"[{self.env.now:.1f}] 完成訂單 {batch_id}")
        print(f"  產出數量: {output_quantity} 個小板 (訂單需求: {order_quantity})")
        print(f"  總耗時: {end_time - start_time:.1f} 分鐘\n")
    
    def run_simulation(self, batch_queue=None):
        """
        執行完整模擬
        
        Args:
            batch_queue: 預先排序好的生產批次佇列（由 prepare_production_queue 產生）
                        若為 None，則使用原始訂單順序
        """
        print("=" * 80)
        print("開始模擬")
        print("=" * 80)
        
        # 如果有傳入批次佇列，使用該佇列；否則使用原始訂單
        if batch_queue is not None:
            orders = batch_queue
            print(f"\n使用 EDD 排序批次佇列")
            print(f"批次總數: {len(orders)} 個")
            
            # 顯示前幾個批次的交期資訊
            if len(orders) > 0:
                print(f"\n前 5 個批次（依交期排序）：")
                for i, batch in enumerate(orders[:5]):
                    print(f"  {i+1}. {batch['order_id']}: {batch['quantity']} 個, 交期 D{batch['due_date_day']}")
        else:
            orders = self.config['orders']
            print(f"\n訂單數量: {len(orders)} 筆（原始順序）")
        
        # 為每個批次建立製程（SimPy 會按照建立順序處理）
        for order in orders:
            self.env.process(self.process_batch(order))
        
        # 執行模擬
        simulation_days = self.config['scenario_info'].get('simulation_days', 7)
        simulation_minutes = simulation_days * 24 * 60
        
        print(f"模擬時長: {simulation_days} 天 ({simulation_minutes} 分鐘)\n")
        self.env.run(until=simulation_minutes)
        
        print("=" * 80)
        print("模擬完成")
        print("=" * 80)
        
        # 回傳結果
        return self.monitor.get_results()


def main():
    """主程式入口"""
    # 建立模擬系統
    system = ManufacturingSystem('aps_data.json')
    
    # 執行模擬
    results = system.run_simulation()
    
    # 顯示結果
    print("\n" + "=" * 80)
    print("模擬結果摘要")
    print("=" * 80)
    print(results.to_string(index=False))
    
    # 儲存結果到 CSV
    results.to_csv('simulation_results.csv', index=False, encoding='utf-8-sig')
    print("\n結果已儲存至 simulation_results.csv")


if __name__ == '__main__':
    main()
