"""Hijri (Islamic) calendar implementation."""

from datetime import datetime, timezone
from typing import Tuple, Optional
from .base import BaseCalendar


class HijriCalendar(BaseCalendar):
    """Hijri (Islamic) calendar implementation.
    
    Converts between Gregorian and Hijri (Islamic lunar) calendar dates.
    """
    
    calendar_type: str = "hijri"
    
    def __init__(self):
        try:
            from hijri_converter import Hijri, Gregorian
            self._Hijri = Hijri
            self._Gregorian = Gregorian
        except ImportError:
            raise ImportError("hijri calendar support requires hijri-converter library: pip install hijri-converter")
    
    def to_gregorian(self, year: int, month: int, day: int) -> datetime:
        """Convert Hijri date to Gregorian datetime.
        
        Args:
            year: Hijri year
            month: Hijri month (1-12)
            day: Hijri day
            
        Returns:
            Gregorian datetime object at midnight UTC
        """
        hijri_date = self._Hijri(year, month, day)
        gregorian_date = hijri_date.to_gregorian()
        return datetime(gregorian_date.year, gregorian_date.month, gregorian_date.day, tzinfo=timezone.utc)
    
    def from_gregorian(self, dt: datetime) -> Tuple[int, int, int]:
        """Convert Gregorian datetime to Hijri date.
        
        Args:
            dt: Gregorian datetime object
            
        Returns:
            Tuple of (year, month, day) in Hijri calendar
        """
        gregorian_date = self._Gregorian(dt.year, dt.month, dt.day)
        hijri_date = gregorian_date.to_hijri()
        return (hijri_date.year, hijri_date.month, hijri_date.day)
    
    def get_month_days(self, year: int, month: int) -> int:
        """Get the number of days in a Hijri month.
        
        Args:
            year: Hijri year
            month: Hijri month (1-12)
            
        Returns:
            Number of days in the specified month
        """
        # Create a Hijri date and check the number of days in the month
        hijri_date = self._Hijri(year, month, 1)
        return hijri_date.days_in_month
    
    def is_leap_year(self, year: int) -> bool:
        """Check if a Hijri year is a leap year.
        
        Args:
            year: Hijri year
            
        Returns:
            True if leap year, False otherwise
        """
        return self._Hijri(year, 1, 1).is_leap_year
    
    def get_year_months(self, year: int) -> int:
        """Get the number of months in a Hijri year.
        
        Args:
            year: Hijri year
            
        Returns:
            Number of months in the year (always 12)
        """
        return 12  # Hijri calendar always has 12 months
