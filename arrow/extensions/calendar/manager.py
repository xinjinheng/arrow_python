"""Calendar manager to handle multiple calendar systems."""

from typing import Dict, Type, Optional
from .base import BaseCalendar

# Import calendar implementations
from .gregorian import GregorianCalendar

# Lazy imports for optional calendars
try:
    from .lunar import LunarCalendar
except ImportError:
    LunarCalendar = None

try:
    from .hijri import HijriCalendar
except ImportError:
    HijriCalendar = None


class CalendarManager:
    """Manager for handling multiple calendar systems.
    
    This class provides a unified interface to access different calendar
    implementations and convert between them.
    """
    
    def __init__(self):
        self._calendars: Dict[str, BaseCalendar] = {}
        self._calendar_classes: Dict[str, Type[BaseCalendar]] = {}
        
        # Register built-in calendars
        self.register_calendar(GregorianCalendar)
        
        if LunarCalendar is not None:
            self.register_calendar(LunarCalendar)
        
        if HijriCalendar is not None:
            self.register_calendar(HijriCalendar)
    
    def register_calendar(self, calendar_class: Type[BaseCalendar]) -> None:
        """Register a new calendar implementation.
        
        Args:
            calendar_class: Calendar class to register
        """
        calendar_type = calendar_class.calendar_type
        self._calendar_classes[calendar_type] = calendar_class
        # Create an instance and store it
        self._calendars[calendar_type] = calendar_class()
    
    def get_calendar(self, calendar_type: str) -> BaseCalendar:
        """Get a calendar instance by type.
        
        Args:
            calendar_type: Type of calendar to get
            
        Returns:
            Calendar instance
            
        Raises:
            ValueError: If calendar type is not registered
        """
        if calendar_type not in self._calendars:
            raise ValueError(f"Calendar type '{calendar_type}' not registered")
        return self._calendars[calendar_type]
    
    def list_calendars(self) -> Dict[str, Type[BaseCalendar]]:
        """List all registered calendar types.
        
        Returns:
            Dictionary of calendar type to calendar class
        """
        return self._calendar_classes.copy()
    
    def convert(self, 
                from_calendar: str, 
                to_calendar: str, 
                year: int, 
                month: int, 
                day: int) -> Optional[Dict[str, int]]:
        """Convert a date between two calendar systems.
        
        Args:
            from_calendar: Source calendar type
            to_calendar: Target calendar type
            year: Source year
            month: Source month
            day: Source day
            
        Returns:
            Dictionary with keys 'year', 'month', 'day' in target calendar
        """
        # Get calendar instances
        from_cal = self.get_calendar(from_calendar)
        to_cal = self.get_calendar(to_calendar)
        
        # Convert to Gregorian first (common denominator)
        gregorian_dt = from_cal.to_gregorian(year, month, day)
        
        # Convert from Gregorian to target calendar
        target_year, target_month, target_day = to_cal.from_gregorian(gregorian_dt)
        
        return {
            "year": target_year,
            "month": target_month,
            "day": target_day
        }
    
    def get_calendar_types(self) -> list:
        """Get list of registered calendar types.
        
        Returns:
            List of registered calendar type strings
        """
        return list(self._calendars.keys())


# Create a global instance for easy access
calendar_manager = CalendarManager()
