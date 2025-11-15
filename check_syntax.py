import sys
import os

# 读取文件内容
file_path = 'd:\share\part-time\aicode\arrow_python\arrow\cross_calendar.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.readlines()

# 分段检查
split_size = 100
for i in range(0, len(content), split_size):
    segment = content[i:i+split_size]
    segment_str = ''.join(segment)
    
    print(f"Checking lines {i+1}-{min(i+split_size, len(content))}...")
    try:
        compile(segment_str, '<string>', 'exec')
        print(f"  Lines {i+1}-{min(i+split_size, len(content))}: OK")
    except SyntaxError as e:
        print(f"  SyntaxError in lines {i+1}-{min(i+split_size, len(content))}:")
        print(f"  {e.msg} at line {e.lineno + i}, column {e.offset}")
        print(f"  Problem line: {segment[e.lineno-1].strip()}")
        sys.exit(1)
    except Exception as e:
        print(f"  Error in lines {i+1}-{min(i+split_size, len(content))}: {e}")

print("All segments parsed successfully!")
