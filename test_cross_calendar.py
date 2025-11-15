import traceback

print("Attempting to import cross_calendar module...")
try:
    from arrow import cross_calendar
    print("Import successful!")
except Exception as e:
    print(f"Import error occurred: {type(e).__name__}")
    print(f"Error message: {e}")
    print("\nTraceback:")
    traceback.print_exc()
