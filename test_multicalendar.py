"""Test multi-calendar functionality."""

import arrow
from arrow.extensions.calendar import calendar_manager, GregorianCalendar, LunarCalendar, HijriCalendar


def test_calendar_conversion():
    """Test calendar conversion functionality."""
    print("Testing calendar conversion...")
    
    # Test Gregorian to Lunar
    try:
        gregorian_date = arrow.get("2023-01-22")
        lunar_date = gregorian_date.to_calendar("lunar")
        print(f"Gregorian 2023-01-22 to Lunar: {lunar_date}")
    except Exception as e:
        print(f"Lunar conversion error: {e}")
    
    # Test Gregorian to Hijri
    try:
        gregorian_date = arrow.get("2023-01-01")
        hijri_date = gregorian_date.to_calendar("hijri")
        print(f"Gregorian 2023-01-01 to Hijri: {hijri_date}")
    except Exception as e:
        print(f"Hijri conversion error: {e}")
    
    # Test from Lunar
    try:
        lunar_date = arrow.Arrow.from_calendar("lunar", year=2023, month=1, day=1)
        print(f"Lunar 2023-01-01 to Gregorian: {lunar_date}")
    except Exception as e:
        print(f"From lunar error: {e}")
    
    print()


def test_factory_calendar():
    """Test factory with calendar parameter."""
    print("Testing factory calendar parameter...")
    
    try:
        # Test with lunar calendar
        lunar_date = arrow.get(2023, 1, 1, calendar="lunar")
        print(f"Factory lunar 2023-01-01: {lunar_date}")
    except Exception as e:
        print(f"Factory lunar error: {e}")
    
    print()


def test_calendar_manager():
    """Test calendar manager."""
    print("Testing calendar manager...")
    
    # List available calendars
    calendars = calendar_manager.list_calendars()
    print(f"Available calendars: {calendars}")
    
    # Get Gregorian calendar
    gregorian_cal = calendar_manager.get_calendar("gregorian")
    print(f"Got calendar: {gregorian_cal}")
    
    print()


if __name__ == "__main__":
    test_calendar_conversion()
    test_factory_calendar()
    test_calendar_manager()
    print("All tests completed!")
