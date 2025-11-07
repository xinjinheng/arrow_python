"""Lunar (Chinese) calendar implementation."""

from datetime import datetime, timezone
from typing import Tuple, Optional
from .base import BaseCalendar


class LunarCalendar(BaseCalendar):
    """Lunar (Chinese) calendar implementation.
    
    Converts between Gregorian and Chinese Lunar calendar dates.
    """
    
    calendar_type: str = "lunar"
    
    def __init__(self):
        try:
            from zhdate import ZhDate
            self._zhdate = ZhDate
        except ImportError:
            raise ImportError("lunar calendar support requires zhdate library: pip install zhdate")
    
    def to_gregorian(self, year: int, month: int, day: int) -> datetime:
        """Convert Lunar date to Gregorian datetime.
        
        Args:
            year: Lunar year
            month: Lunar month (1-12, 13 for leap month)
            day: Lunar day
            
        Returns:
            Gregorian datetime object at midnight UTC
        """
        # Check if it's a leap month
        is_leap = month > 12
        lunar_month = month - 12 if is_leap else month
        
        lunar_date = self._zhdate(year, lunar_month, day, leap=is_leap)
        gregorian_date = lunar_date.to_datetime()
        return gregorian_date.replace(tzinfo=timezone.utc)
    
    def from_gregorian(self, dt: datetime) -> Tuple[int, int, int]:
        """Convert Gregorian datetime to Lunar date.
        
        Args:
            dt: Gregorian datetime object
            
        Returns:
            Tuple of (year, month, day) in Lunar calendar
            (month is 13 if it's a leap month)
        """
        lunar_date = self._zhdate.from_datetime(dt)
        month = lunar_date.lunar_month + 12 if lunar_date.is_leap else lunar_date.lunar_month
        return (lunar_date.lunar_year, month, lunar_date.lunar_day)
    
    def get_month_days(self, year: int, month: int) -> int:
        """Get the number of days in a Lunar month.
        
        Args:
            year: Lunar year
            month: Lunar month (1-12, 13 for leap month)
            
        Returns:
            Number of days in the specified month
        """
        # Check if it's a leap month
        is_leap = month > 12
        lunar_month = month - 12 if is_leap else month
        
        # Create a date in the middle of the month and check the last day
        # This is a workaround since zhdate doesn't provide direct method
        lunar_date = self._zhdate(year, lunar_month, 1, leap=is_leap)
        next_month_date = lunar_date.next_month
        days = (next_month_date.to_datetime() - lunar_date.to_datetime()).days
        return days
    
    def is_leap_year(self, year: int) -> bool:
        """Check if a Lunar year has a leap month.
        
        Args:
            year: Lunar year
            
        Returns:
            True if leap year (has leap month), False otherwise
        """
        # Check if there's a leap month in the year
        for month in range(1, 13):
            try:
                # Try to create a leap month date
                lunar_date = self._zhdate(year, month, 1, leap=True)
                return True
            except ValueError:
                continue
        return False
    
    def get_year_months(self, year: int) -> int:
        """Get the number of months in a Lunar year.
        
        Args:
            year: Lunar year
            
        Returns:
            Number of months in the year (12 or 13)
        """
        return 13 if self.is_leap_year(year) else 12
