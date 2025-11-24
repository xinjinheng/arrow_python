import sys
print(f"Python version: {sys.version}")
print(f"System path: {sys.path}")

try:
    from arrow import Calendar, Event, Arrow
    print("Imported Calendar, Event, and Arrow successfully!")
    
    # Test creating a simple Arrow instance
    now = Arrow.now()
    print(f"Current time: {now}")
    
    print("All imports and tests passed!")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
