"""
修正dashboard.py中的titlefont錯誤
"""
import re

# 讀取檔案
with open('dashboard.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 替換 titlefont=dict(size=14) 為正確的語法
# 需要找到 title="xxx", titlefont=dict(...) 的模式，改為 title=dict(text="xxx", font=dict(...))

# 替換模式1: title="批量大小 (Batch Size)", titlefont=dict(size=14),
content = re.sub(
    r'title="批量大小 \(Batch Size\)",\s+titlefont=dict\(size=14\),',
    'title=dict(text="批量大小 (Batch Size)", font=dict(size=14)),',
    content
)

# 替換模式2: title="年度總成本 (Total Cost, NTD)", titlefont=dict(size=14),  
# (yaxis已經是正確格式，不需要替換)

# 替換模式3: title="平均製造週期 (Hours)", titlefont=dict(size=14, color='blue'),
content = re.sub(
    r'title="平均製造週期 \(Hours\)",\s+titlefont=dict\(size=14, color=\'blue\'\),',
    'title=dict(text="平均製造週期 (Hours)", font=dict(size=14, color="blue")),',
    content
)

# 替換模式4: title="年度總成本 (NTD)", titlefont=dict(size=14, color='red'),
content = re.sub(
    r'title="年度總成本 \(NTD\)",\s+titlefont=dict\(size=14, color=\'red\'\),',
    'title=dict(text="年度總成本 (NTD)", font=dict(size=14, color="red")),',
    content
)

# 替換模式5: title="時間軸 (小時)", titlefont=dict(size=14),
content = re.sub(
    r'title="時間軸 \(小時\)",\s+titlefont=dict\(size=14\),',
    'title=dict(text="時間軸 (小時)", font=dict(size=14)),',
    content
)

# 替換模式6: title="工單編號", titlefont=dict(size=14),
content = re.sub(
    r'title="工單編號",\s+titlefont=dict\(size=14\),',
    'title=dict(text="工單編號", font=dict(size=14)),',
    content
)

# 替換模式7: title="等待時間 (小時)", titlefont=dict(size=13),
content = re.sub(
    r'title="等待時間 \(小時\)",\s+titlefont=dict\(size=13\),',
    'title=dict(text="等待時間 (小時)", font=dict(size=13)),',
    content
)

# 替換模式8: title="批次數量", titlefont=dict(size=13),
content = re.sub(
    r'title="批次數量",\s+titlefont=dict\(size=13\),',
    'title=dict(text="批次數量", font=dict(size=13)),',
    content
)

# 替換模式9: title="製造週期 (小時)", titlefont=dict(size=13),
content = re.sub(
    r'title="製造週期 \(小時\)",\s+titlefont=dict\(size=13\),',
    'title=dict(text="製造週期 (小時)", font=dict(size=13)),',
    content
)

# 寫回檔案
with open('dashboard.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ 已修正所有 titlefont 錯誤")
