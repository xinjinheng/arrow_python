# 简化的测试脚本，逐步导入cross_calendar模块的部分

print("开始测试cross_calendar模块")

try:
    # 尝试导入基本组件
    from arrow.cross_calendar import CalendarType
    print("成功导入CalendarType")
    
    # 尝试导入更多组件
    from arrow.cross_calendar import CalendarDate
    print("成功导入CalendarDate")
    
    # 尝试创建一个简单的CalendarDate对象
    date = CalendarDate(CalendarType.GREGORIAN, 2023, 1, 1)
    print(f"成功创建CalendarDate: {date}")
    
    print("所有测试通过!")
except Exception as e:
    print(f"错误: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
