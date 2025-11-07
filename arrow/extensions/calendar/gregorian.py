"""Gregorian calendar implementation."""

import calendar
from datetime import datetime, timezone
from typing import Tuple, Optional
from .base import BaseCalendar


class GregorianCalendar(BaseCalendar):
    """Gregorian calendar implementation.
    
    This is the standard calendar used in most of the world today.
    """
    
    calendar_type: str = "gregorian"
    
    def to_gregorian(self, year: int, month: int, day: int) -> datetime:
        """Convert Gregorian date to Gregorian datetime (identity operation).
        
        Args:
            year: Gregorian year
            month: Gregorian month
            day: Gregorian day
            
        Returns:
            Gregorian datetime object at midnight UTC
        """
        return datetime(year, month, day, tzinfo=timezone.utc)
    
    def from_gregorian(self, dt: datetime) -> Tuple[int, int, int]:
        """Convert Gregorian datetime to Gregorian date (identity operation).
        
        Args:
            dt: Gregorian datetime object
            
        Returns:
            Tuple of (year, month, day) in Gregorian calendar
        """
        return (dt.year, dt.month, dt.day)
    
    def get_month_days(self, year: int, month: int) -> int:
        """Get the number of days in a Gregorian month.
        
        Args:
            year: Gregorian year
            month: Gregorian month
            
        Returns:
            Number of days in the specified month
        """
        return calendar.monthrange(year, month)[1]
    
    def is_leap_year(self, year: int) -> bool:
        """Check if a Gregorian year is a leap year.
        
        Args:
            year: Gregorian year
            
        Returns:
            True if leap year, False otherwise
        """
        return calendar.isleap(year)
    
    def format_date(self, year: int, month: int, day: int, fmt: str) -> str:
        """Format a Gregorian date according to the given format string.
        
        Args:
            year: Gregorian year
            month: Gregorian month
            day: Gregorian day
            fmt: Format string (same as datetime.strftime)
            
        Returns:
            Formatted date string
        """
        dt = self.to_gregorian(year, month, day)
        return dt.strftime(fmt)
