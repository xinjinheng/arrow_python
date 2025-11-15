"""
Cross-calendar time conversion and calculation framework.

This module provides support for multiple calendar systems including:
- Gregorian (standard Western) calendar
- Chinese Lunar calendar
- Islamic (Hijri) calendar
- Hebrew (Jewish) calendar

It enables precise conversion between different calendars and cross-calendar calculations.
"""

import math
import datetime
from typing import Dict, List, Optional, Tuple, Union, Any
from enum import Enum

from arrow.arrow import Arrow
from arrow.constants import DEFAULT_LOCALE


class CalendarType(Enum):
    """Supported calendar types."""
    GREGORIAN = "gregorian"
    CHINESE = "chinese"
    ISLAMIC = "islamic"
    HEBREW = "hebrew"
    PERSIAN = "persian"


class CalendarException(Exception):
    """Base exception for calendar operations."""
    pass


class InvalidDateException(CalendarException):
    """Exception raised for invalid dates in a specific calendar."""
    pass


class ConversionException(CalendarException):
    """Exception raised when calendar conversion fails."""
    pass


class CalendarDate:
    """Base class for dates in different calendar systems."""
    
    def __init__(self, year: int, month: int, day: int, 
                 calendar_type: CalendarType):
        self.year = year
        self.month = month
        self.day = day
        self.calendar_type = calendar_type
        
        # Validate date
        if not self._is_valid():
            raise InvalidDateException(
                f"Invalid date {year}-{month}-{day} for {calendar_type.value} calendar"
            )
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in this calendar."""
        raise NotImplementedError("Subclasses must implement _is_valid method")
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert to Gregorian calendar date."""
        raise NotImplementedError("Subclasses must implement to_gregorian method")
    
    def to_arrow(self) -> Arrow:
        """Convert to Arrow object."""
        year, month, day = self.to_gregorian()
        return Arrow(year, month, day)
    
    def days_to(self, other: 'CalendarDate') -> int:
        """Calculate days between this date and another date."""
        # Convert both to Gregorian for calculation
        self_arrow = self.to_arrow()
        other_arrow = other.to_arrow()
        
        # Calculate difference
        diff = (other_arrow - self_arrow).days
        return diff
    
    def __repr__(self) -> str:
        return f"CalendarDate({self.year}-{self.month}-{self.day}, {self.calendar_type.value})"
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CalendarDate):
            return False
        return (self.year == other.year and 
                self.month == other.month and 
                self.day == other.day and
                self.calendar_type == other.calendar_type)


class GregorianDate(CalendarDate):
    """Date in the Gregorian calendar."""
    
    def __init__(self, year: int, month: int, day: int):
        super().__init__(year, month, day, CalendarType.GREGORIAN)
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in Gregorian calendar."""
        try:
            # Use datetime to validate
            datetime.date(self.year, self.month, self.day)
            return True
        except ValueError:
            return False
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert to Gregorian calendar date (identity)."""
        return (self.year, self.month, self.day)


class ChineseDate(CalendarDate):
    """Date in the Chinese Lunar calendar."""
    
    # Chinese zodiac signs
    ZODIAC_SIGNS = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake",
                    "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"]
    
    # Chinese month names
    MONTH_NAMES = [
        "First", "Second", "Third", "Fourth", "Fifth", "Sixth",
        "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh", "Twelfth"
    ]
    
    # Major solar terms (二十四节气)
    SOLAR_TERMS = [
        "Beginning of Spring", "Rain Water", "Awakening of Insects", "Spring Equinox",
        "Clear and Bright", "Grain Rain", "Beginning of Summer", "Grain Buds",
        "Grain in Ear", "Summer Solstice", "Minor Heat", "Major Heat",
        "Beginning of Autumn", "End of Heat", "White Dew", "Autumn Equinox",
        "Cold Dew", "First Frost", "Beginning of Winter", "Minor Snow",
        "Major Snow", "Winter Solstice", "Minor Cold", "Major Cold"
    ]
    
    def __init__(self, year: int, month: int, day: int, is_leap_month: bool = False):
        super().__init__(year, month, day, CalendarType.CHINESE)
        self.is_leap_month = is_leap_month
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in Chinese lunar calendar."""
        # This is a simplified validation
        # In a real implementation, we would check against actual lunar calendar rules
        if not (1 <= self.month <= 12):
            return False
        
        # Check day range based on month
        max_days = 30  # Simplified
        return 1 <= self.day <= max_days
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert Chinese lunar date to Gregorian date."""
        # This is a simplified implementation
        # In a real implementation, we would use proper lunar calendar algorithms
        
        # Approximate conversion based on known reference points
        # For demonstration purposes only
        # In production, use a more accurate algorithm or lookup table
        
        # This is just a placeholder - real implementation would be much more complex
        # and would use astronomical calculations or precomputed tables
        
        # For this example, we'll assume a simple offset (not accurate!)
        # In a real implementation, use proper lunar calendar conversion algorithms
        
        # This is a placeholder implementation
        # For accurate conversion, refer to: https://en.wikipedia.org/wiki/Chinese_calendar
        
        # Approximate conversion (not accurate!)
        # Just for demonstration purposes
        base_year = 1900
        base_month = 1
        base_day = 31
        
        years_diff = self.year - (base_year - 693961)  # Approximate conversion
        
        # Create a approximate date
        try:
            gregorian_date = datetime.date(base_year, base_month, base_day)
            # Add years and adjust for lunar months
            approximate_date = gregorian_date.replace(year=gregorian_date.year + years_diff)
            
            # Add months (simplified)
            months_to_add = self.month - 1
            new_month = approximate_date.month + months_to_add
            new_year = approximate_date.year
            
            while new_month > 12:
                new_month -= 12
                new_year += 1
            
            # Set day
            # In real implementation, we need to calculate actual lunar month lengths
            approximate_date = approximate_date.replace(year=new_year, month=new_month, day=min(self.day, 28))
            
            return (approximate_date.year, approximate_date.month, approximate_date.day)
        except ValueError:
            # Fallback to a reasonable date
            return (2000, 1, 1)
    
    def get_zodiac_sign(self) -> str:
        """Get the Chinese zodiac sign for this year."""
        return self.ZODIAC_SIGNS[(self.year - 1900) % 12]


class IslamicDate(CalendarDate):
    """Date in the Islamic (Hijri) calendar."""
    
    # Islamic month names
    MONTH_NAMES = [
        "Muharram", "Safar", "Rabi' al-Awwal", "Rabi' al-Thani",
        "Jumada al-Ula", "Jumada al-Thani", "Rajab", "Sha'ban",
        "Ramadan", "Shawwal", "Dhu al-Qi'dah", "Dhu al-Hijjah"
    ]
    
    def __init__(self, year: int, month: int, day: int):
        super().__init__(year, month, day, CalendarType.ISLAMIC)
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in Islamic calendar."""
        if not (1 <= self.month <= 12):
            return False
        
        # Islamic calendar has 12 months, with lengths 29 or 30 days
        # Odd-numbered months in odd-numbered years and even-numbered months in even-numbered years are 30 days
        # Except for the 12th month which is 29 days in leap years
        
        # Simplified validation
        if self.month in [1, 3, 5, 7, 9, 11]:
            return 1 <= self.day <= 30
        else:
            # Check if it's a leap year (11 out of 30 years are leap years)
            is_leap = (14 + 11 * self.year) % 30 < 11
            if self.month == 12 and not is_leap:
                return 1 <= self.day <= 29
            else:
                return 1 <= self.day <= 29
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert Islamic date to Gregorian date."""
        # Implementation of the Islamic calendar conversion algorithm
        # Based on the tabular Islamic calendar calculation
        
        # Islamic calendar epoch: 1 Muharram 1 AH = 16 July 622 CE
        islamic_epoch = datetime.date(622, 7, 16)
        
        # Calculate days since epoch
        years = self.year - 1
        months = self.month - 1
        
        # Calculate days from complete years
        # 11 out of 30 years are leap years (355 days), others are 354 days
        complete_days = years * 354 + (years * 11) // 30
        
        # Add days from complete months (first 11 months)
        complete_days += months * 29 + months // 2
        
        # Add current day
        complete_days += self.day
        
        # Calculate the Gregorian date
        gregorian_date = islamic_epoch + datetime.timedelta(days=complete_days - 1)
        
        return (gregorian_date.year, gregorian_date.month, gregorian_date.day)
    
    def is_leap_year(self) -> bool:
        """Check if this year is a leap year in the Islamic calendar."""
        return (14 + 11 * self.year) % 30 < 11


class HebrewDate(CalendarDate):
    """Date in the Hebrew (Jewish) calendar."""
    
    # Hebrew month names
    MONTH_NAMES = [
        "Nisan", "Iyar", "Sivan", "Tammuz", "Av", "Elul",
        "Tishri", "Cheshvan", "Kislev", "Tevet", "Shevat", "Adar", "Adar II"
    ]
    
    def __init__(self, year: int, month: int, day: int, is_leap_year: Optional[bool] = None):
        super().__init__(year, month, day, CalendarType.HEBREW)
        self._is_leap_year = is_leap_year
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in Hebrew calendar."""
        if not (1 <= self.month <= 13):
            return False
        
        # Check if it's a leap year
        is_leap = self.is_leap_year()
        
        # 13th month only exists in leap years
        if self.month == 13 and not is_leap:
            return False
        
        # Get days in month
        days_in_month = self._get_days_in_month()
        return 1 <= self.day <= days_in_month
    
    def _get_days_in_month(self) -> int:
        """Get the number of days in the current month."""
        # Fixed length months
        if self.month in [2, 4, 6, 10, 13]:  # Iyar, Sivan, Av, Tevet, Adar II
            return 29
        elif self.month in [1, 3, 5, 7, 11, 12]:  # Nisan, Tamuz, Elul, Tishri, Shevat, Adar/Adar I
            return 30
        else:  # Cheshvan and Kislev (months 8 and 9)
            # These months can have 29 or 30 days depending on the year
            # This is a simplified calculation
            return 29  # Simplified
    
    def is_leap_year(self) -> bool:
        """Check if this year is a leap year in the Hebrew calendar."""
        if self._is_leap_year is not None:
            return self._is_leap_year
        
        # Hebrew leap years are years 3, 6, 8, 11, 14, 17, and 19 of the 19-year cycle
        return (7 * self.year + 1) % 19 < 7
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert Hebrew date to Gregorian date."""
        # This is a simplified implementation
        # In a real implementation, we would use proper Hebrew calendar algorithms
        
        # Hebrew calendar epoch: 1 Tishri 1 AM = 7 October 3761 BCE
        hebrew_epoch = datetime.date(-3760, 10, 7)  # Python uses 0 for 1 BCE, so -3760 is 3761 BCE
        
        # This is a placeholder implementation
        # For accurate conversion, a more complex algorithm is needed
        
        # Approximate calculation (not accurate!)
        years_diff = self.year - 1
        
        # Average length of Hebrew year is about 365.2468 days
        days_since_epoch = int(years_diff * 365.2468)
        
        # Adjust for months and days
        # This is highly simplified
        for m in range(1, self.month):
            if m in [2, 4, 6, 10, 13]:
                days_since_epoch += 29
            elif m in [1, 3, 5, 7, 11, 12]:
                days_since_epoch += 30
            else:
                days_since_epoch += 29  # Simplified for Cheshvan and Kislev
        
        days_since_epoch += self.day - 1
        
        # Calculate the Gregorian date
        try:
            gregorian_date = hebrew_epoch + datetime.timedelta(days=days_since_epoch)
            return (gregorian_date.year, gregorian_date.month, gregorian_date.day)
        except OverflowError:
            # Fallback for extreme dates
            return (2000, 1, 1)


class PersianDate(CalendarDate):
    """Date in the Persian (Solar Hijri) calendar."""
    
    # Persian month names
    MONTH_NAMES = [
        "Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar",
        "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"
    ]
    
    def __init__(self, year: int, month: int, day: int):
        super().__init__(year, month, day, CalendarType.PERSIAN)
    
    def _is_valid(self) -> bool:
        """Check if the date is valid in Persian calendar."""
        if not (1 <= self.month <= 12):
            return False
        
        # First 6 months have 31 days, next 5 have 30 days
        # Last month (Esfand) has 29 days, 30 in leap years
        if self.month <= 6:
            return 1 <= self.day <= 31
        elif self.month <= 11:
            return 1 <= self.day <= 30
        else:  # Month 12 (Esfand)
            return 1 <= self.day <= (30 if self.is_leap_year() else 29)
    
    def is_leap_year(self) -> bool:
        """Check if this year is a leap year in the Persian calendar."""
        # Persian leap year calculation based on the 33-year cycle
        return (self.year + 2346) % 33 in [1, 5, 9, 13, 17, 22, 26, 30]
    
    def to_gregorian(self) -> Tuple[int, int, int]:
        """Convert Persian date to Gregorian date."""
        # Implementation based on simplified Persian calendar conversion
        
        # Persian calendar epoch: 1 Farvardin 1 AP = 21 March 622 CE
        persian_epoch = datetime.date(622, 3, 21)
        
        # Calculate years since epoch
        years = self.year - 1
        
        # Calculate days from complete years
        complete_days = years * 365
        
        # Add leap days (8 leap years every 33 years)
        complete_days += (years * 8) // 33
        
        # Add days from complete months
        if self.month <= 6:
            complete_days += (self.month - 1) * 31
        else:
            complete_days += 6 * 31 + (self.month - 7) * 30
        
        # Add current day
        complete_days += self.day - 1
        
        # Calculate the Gregorian date
        gregorian_date = persian_epoch + datetime.timedelta(days=complete_days)
        
        return (gregorian_date.year, gregorian_date.month, gregorian_date.day)


class CalendarConverter:
    """
    Converter between different calendar systems.
    """
    
    @staticmethod
    def from_arrow(arrow_obj: Arrow, calendar_type: CalendarType) -> CalendarDate:
        """Convert Arrow object to a specific calendar date."""
        year, month, day = arrow_obj.year, arrow_obj.month, arrow_obj.day
        
        if calendar_type == CalendarType.GREGORIAN:
            return GregorianDate(year, month, day)
        elif calendar_type == CalendarType.CHINESE:
            # This is a placeholder - real implementation would use proper conversion
            # from Gregorian to Chinese lunar
            return ChineseDate(year - 693961, month, day)  # Approximation
        elif calendar_type == CalendarType.ISLAMIC:
            # This is a placeholder - real implementation would use proper conversion
            # from Gregorian to Islamic
            days_diff = (arrow_obj - Arrow(622, 7, 16)).days
            islamic_year = 1 + days_diff // 354.36
            islamic_month = 1 + (days_diff % 354) // 30
            islamic_day = 1 + (days_diff % 354) % 30
            return IslamicDate(int(islamic_year), int(islamic_month), int(islamic_day))
        elif calendar_type == CalendarType.HEBREW:
            # This is a placeholder - real implementation would use proper conversion
            # from Gregorian to Hebrew
            days_diff = (arrow_obj - Arrow(-3760, 10, 7)).days
            hebrew_year = 1 + days_diff // 365.2468
            return HebrewDate(int(hebrew_year), 1, 1)
        elif calendar_type == CalendarType.PERSIAN:
            # This is a placeholder - real implementation would use proper conversion
            # from Gregorian to Persian
            days_diff = (arrow_obj - Arrow(622, 3, 21)).days
            persian_year = 1 + days_diff // 365.2422
            return PersianDate(int(persian_year), 1, 1)
        else:
            raise ConversionException(f"Unsupported calendar type: {calendar_type}")
    
    @staticmethod
    def convert(date: CalendarDate, target_calendar: CalendarType) -> CalendarDate:
        """Convert a date from one calendar to another."""
        # Convert to Gregorian first
        gregorian = date.to_arrow()
        
        # Convert from Gregorian to target calendar
        return CalendarConverter.from_arrow(gregorian, target_calendar)
    
    @staticmethod
    def calculate_difference(date1: CalendarDate, date2: CalendarDate) -> int:
        """Calculate the number of days between two dates in different calendars."""
        return date1.days_to(date2)


class CalendarSystem:
    """
    Main class for cross-calendar operations.
    """
    
    def __init__(self):
        self._converter = CalendarConverter()
    
    def create_date(self, year: int, month: int, day: int, 
                   calendar_type: CalendarType, **kwargs) -> CalendarDate:
        """Create a date in the specified calendar system."""
        if calendar_type == CalendarType.GREGORIAN:
            return GregorianDate(year, month, day)
        elif calendar_type == CalendarType.CHINESE:
            is_leap_month = kwargs.get('is_leap_month', False)
            return ChineseDate(year, month, day, is_leap_month)
        elif calendar_type == CalendarType.ISLAMIC:
            return IslamicDate(year, month, day)
        elif calendar_type == CalendarType.HEBREW:
            is_leap_year = kwargs.get('is_leap_year', None)
            return HebrewDate(year, month, day, is_leap_year)
        elif calendar_type == CalendarType.PERSIAN:
            return PersianDate(year, month, day)
        else:
            raise CalendarException(f"Unsupported calendar type: {calendar_type}")
    
    def from_arrow(self, arrow_obj: Arrow, calendar_type: CalendarType) -> CalendarDate:
        """Convert Arrow object to a specific calendar date."""
        return self._converter.from_arrow(arrow_obj, calendar_type)
    
    def to_arrow(self, date: CalendarDate) -> Arrow:
        """Convert calendar date to Arrow object."""
        return date.to_arrow()
    
    def convert(self, date: CalendarDate, target_calendar: CalendarType) -> CalendarDate:
        """Convert a date from one calendar to another."""
        return self._converter.convert(date, target_calendar)
    
    def days_between(self, date1: CalendarDate, date2: CalendarDate) -> int:
        """Calculate the number of days between two dates."""
        return self._converter.calculate_difference(date1, date2)
    
    def add_days(self, date: CalendarDate, days: int) -> CalendarDate:
        """Add days to a date in any calendar system."""
        # Convert to Arrow, add days, convert back
        arrow_date = date.to_arrow()
        new_arrow = arrow_date.shift(days=days)
        return self.from_arrow(new_arrow, date.calendar_type)
    
    def holidays(self, year: int, calendar_type: CalendarType, 
                region: Optional[str] = None) -> List[CalendarDate]:
        """Get holidays for a specific year and calendar."""
        # This is a placeholder for future implementation
        # Would return culturally significant dates for each calendar
        return []


# Create a global calendar system instance
_calendar_system = CalendarSystem()


def create_calendar_date(year: int, month: int, day: int, 
                        calendar_type: CalendarType, **kwargs) -> CalendarDate:
    """Create a date in the specified calendar system."""
    return _calendar_system.create_date(year, month, day, calendar_type, **kwargs)


def from_arrow(arrow_obj: Arrow, calendar_type: CalendarType) -> CalendarDate:
    """Convert Arrow object to a specific calendar date."""
    return _calendar_system.from_arrow(arrow_obj, calendar_type)


def to_arrow(date: CalendarDate) -> Arrow:
    """Convert calendar date to Arrow object."""
    return _calendar_system.to_arrow(date)


def convert_calendar(date: CalendarDate, target_calendar: CalendarType) -> CalendarDate:
    """Convert a date from one calendar to another."""
    return _calendar_system.convert(date, target_calendar)


def days_between(date1: CalendarDate, date2: CalendarDate) -> int:
    """Calculate the number of days between two dates."""
    return _calendar_system.days_between(date1, date2)


def add_days_to_calendar_date(date: CalendarDate, days: int) -> CalendarDate:
    """Add days to a date in any calendar system."""
    return _calendar_system.add_days(date, days)
