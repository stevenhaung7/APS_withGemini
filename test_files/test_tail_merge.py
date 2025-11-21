"""
測試尾數合併 (Tail Batching) 邏輯
驗證不同情況下的拆單結果
"""

import sys
import io

# 強制設定 stdout 為 UTF-8 編碼（解決 Windows cp950 編碼問題）
if hasattr(sys.stdout, 'buffer') and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from main import prepare_production_queue

print("=" * 80)
print("尾數合併 (Tail Batching) 邏輯測試")
print("=" * 80)

# 測試案例
test_cases = [
    {
        'name': '案例 1: 餘數過小，應合併',
        'order': {'order_id': 'WO-TEST-01', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 2510, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 1,
        'expected_last_qty': 2510,
        'reason': '餘數 10 < 2500×0.2(500)，應合併到前一批'
    },
    {
        'name': '案例 2: 餘數剛好達到閾值，應獨立',
        'order': {'order_id': 'WO-TEST-02', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 3000, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 2,
        'expected_last_qty': 500,
        'reason': '餘數 500 = 2500×0.2(500)，達到閾值，應建立獨立批次'
    },
    {
        'name': '案例 3: 餘數大於閾值，應獨立',
        'order': {'order_id': 'WO-TEST-03', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 5800, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 3,
        'expected_last_qty': 800,
        'reason': '餘數 800 > 2500×0.2(500)，應建立獨立批次'
    },
    {
        'name': '案例 4: 整除情況，無餘數',
        'order': {'order_id': 'WO-TEST-04', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 5000, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 2,
        'expected_last_qty': 2500,
        'reason': '整除，最後一批就是完整批量'
    },
    {
        'name': '案例 5: 訂單小於批量',
        'order': {'order_id': 'WO-TEST-05', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 1000, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 1,
        'expected_last_qty': 1000,
        'reason': '訂單總量 < 批量，應建立單一批次'
    },
    {
        'name': '案例 6: 實際案例 - 20000 訂單',
        'order': {'order_id': 'WO-001', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 20000, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 8,
        'expected_last_qty': 2500,
        'reason': '20000 整除 2500，應有 8 個完整批次'
    },
    {
        'name': '案例 7: 實際案例 - 15000 訂單',
        'order': {'order_id': 'WO-002', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 15000, 'due_date_day': 6},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 6,
        'expected_last_qty': 2500,
        'reason': '15000 整除 2500，應有 6 個完整批次'
    },
    {
        'name': '案例 8: 邊界測試 - 餘數略小於閾值',
        'order': {'order_id': 'WO-TEST-08', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 2499, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 1,
        'expected_last_qty': 2499,
        'reason': '餘數 -1 < 500，應合併（但只有一批，無需合併）'
    },
    {
        'name': '案例 9: 大訂單小餘數',
        'order': {'order_id': 'WO-TEST-09', 'product_id': 'PROD_SB_MODEL_X', 'quantity': 10100, 'due_date_day': 5},
        'batch_size': 2500,
        'threshold': 0.2,
        'expected_batches': 4,
        'expected_last_qty': 2600,
        'reason': '餘數 100 < 500，應合併到第 4 批 → 2500+100=2600'
    }
]

# 執行測試
passed = 0
failed = 0

for i, test in enumerate(test_cases, 1):
    print(f"\n{'=' * 80}")
    print(f"{test['name']}")
    print(f"{'=' * 80}")
    
    order = test['order']
    batch_size = test['batch_size']
    threshold = test['threshold']
    
    print(f"訂單: {order['order_id']}, 數量: {order['quantity']:,} 個")
    print(f"批量: {batch_size:,} 個")
    print(f"閾值: {threshold * 100:.0f}% ({int(batch_size * threshold):,} 個)")
    print(f"預期: {test['reason']}")
    
    # 執行拆單
    batches = prepare_production_queue([order], forced_batch_size=batch_size, tail_merge_threshold=threshold)
    
    # 驗證結果
    actual_batches = len(batches)
    actual_last_qty = batches[-1]['quantity'] if batches else 0
    actual_total_qty = sum(b['quantity'] for b in batches)
    
    print(f"\n實際結果:")
    print(f"  批次數: {actual_batches} 個")
    print(f"  最後一批數量: {actual_last_qty:,} 個")
    print(f"  總數量: {actual_total_qty:,} 個")
    
    # 顯示所有批次
    print(f"\n  批次明細:")
    for batch in batches:
        print(f"    {batch['batch_id']}: {batch['quantity']:,} 個")
    
    # 驗證
    is_correct = (
        actual_batches == test['expected_batches'] and
        actual_last_qty == test['expected_last_qty'] and
        actual_total_qty == order['quantity']
    )
    
    if is_correct:
        print(f"\n✅ 測試通過")
        passed += 1
    else:
        print(f"\n❌ 測試失敗")
        print(f"  預期批次數: {test['expected_batches']}, 實際: {actual_batches}")
        print(f"  預期最後一批: {test['expected_last_qty']:,}, 實際: {actual_last_qty:,}")
        failed += 1

# 總結
print(f"\n{'=' * 80}")
print(f"測試總結")
print(f"{'=' * 80}")
print(f"總測試案例: {len(test_cases)} 個")
print(f"✅ 通過: {passed} 個")
print(f"❌ 失敗: {failed} 個")

if failed == 0:
    print(f"\n🎉 所有測試通過！尾數合併邏輯正確！")
else:
    print(f"\n⚠️  有 {failed} 個測試失敗，請檢查邏輯")
