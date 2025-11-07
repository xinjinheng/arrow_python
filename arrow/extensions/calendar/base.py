"""Base calendar class for all calendar implementations."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any


class BaseCalendar(ABC):
    """Abstract base class for all calendar implementations.
    
    A calendar system that can convert between its own date representation
    and Gregorian datetime objects.
    """
    
    calendar_type: str
    
    @abstractmethod
    def to_gregorian(self, year: int, month: int, day: int) -> datetime:
        """Convert a calendar date to Gregorian datetime.
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            
        Returns:
            Gregorian datetime object at midnight UTC
        """
        pass
    
    @abstractmethod
    def from_gregorian(self, dt: datetime) -> Tuple[int, int, int]:
        """Convert a Gregorian datetime to calendar date.
        
        Args:
            dt: Gregorian datetime object
            
        Returns:
            Tuple of (year, month, day) in the calendar system
        """
        pass
    
    @abstractmethod
    def get_month_days(self, year: int, month: int) -> int:
        """Get the number of days in a month.
        
        Args:
            year: Calendar year
            month: Calendar month
            
        Returns:
            Number of days in the specified month
        """
        pass
    
    @abstractmethod
    def is_leap_year(self, year: int) -> bool:
        """Check if a year is a leap year.
        
        Args:
            year: Calendar year
            
        Returns:
            True if leap year, False otherwise
        """
        pass
    
    def format_date(self, year: int, month: int, day: int, fmt: str) -> str:
        """Format a calendar date according to the given format string.
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            fmt: Format string
            
        Returns:
            Formatted date string
        """
        # Default implementation, can be overridden by specific calendars
        return f"{year}-{month:02d}-{day:02d}"
    
    def add_days(self, year: int, month: int, day: int, days: int) -> Tuple[int, int, int]:
        """Add days to a calendar date.
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            days: Number of days to add (can be negative)
            
        Returns:
            New date tuple (year, month, day)
        """
        # Convert to Gregorian, add days, convert back
        gregorian_dt = self.to_gregorian(year, month, day)
        new_gregorian_dt = gregorian_dt + timedelta(days=days)
        return self.from_gregorian(new_gregorian_dt)
    
    def add_months(self, year: int, month: int, day: int, months: int) -> Tuple[int, int, int]:
        """Add months to a calendar date.
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            months: Number of months to add (can be negative)
            
        Returns:
            New date tuple (year, month, day)
        """
        # Default implementation using Gregorian as intermediary
        # This may not be accurate for all calendars, should be overridden
        gregorian_dt = self.to_gregorian(year, month, day)
        
        # Calculate new Gregorian date by adding months
        new_year = gregorian_dt.year
        new_month = gregorian_dt.month + months
        
        # Adjust year and month
        while new_month < 1:
            new_month += 12
            new_year -= 1
        while new_month > 12:
            new_month -= 12
            new_year += 1
        
        # Handle day overflow
        days_in_month = calendar.monthrange(new_year, new_month)[1]
        new_day = min(gregorian_dt.day, days_in_month)
        
        new_gregorian_dt = datetime(new_year, new_month, new_day, tzinfo=gregorian_dt.tzinfo)
        return self.from_gregorian(new_gregorian_dt)
    
    def add_years(self, year: int, month: int, day: int, years: int) -> Tuple[int, int, int]:
        """Add years to a calendar date.
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            years: Number of years to add (can be negative)
            
        Returns:
            New date tuple (year, month, day)
        """
        # Default implementation, may need override for calendars with different leap year rules
        new_year = year + years
        
        # Check if day exists in new year/month
        days_in_month = self.get_month_days(new_year, month)
        new_day = min(day, days_in_month)
        
        return (new_year, month, new_day)
    
    def get_year_months(self, year: int) -> int:
        """Get the number of months in a year.
        
        Args:
            year: Calendar year
            
        Returns:
            Number of months in the year
        """
        return 12  # Default to 12 months per year
    
    def get_weekday(self, year: int, month: int, day: int) -> int:
        """Get the weekday of a date (Monday=0 to Sunday=6).
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            
        Returns:
            Weekday as integer (Monday=0 to Sunday=6)
        """
        gregorian_dt = self.to_gregorian(year, month, day)
        return gregorian_dt.weekday()
    
    def get_iso_weekday(self, year: int, month: int, day: int) -> int:
        """Get the ISO weekday of a date (Monday=1 to Sunday=7).
        
        Args:
            year: Calendar year
            month: Calendar month
            day: Calendar day
            
        Returns:
            ISO weekday as integer (Monday=1 to Sunday=7)
        """
        gregorian_dt = self.to_gregorian(year, month, day)
        return gregorian_dt.isoweekday()
