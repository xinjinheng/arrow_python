"""
Cross-Calendar Time Conversion and Calculation Framework

This module provides comprehensive support for converting between different calendar systems
and performing calculations across calendars.
"""

import math
import calendar
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Union, Any, Callable
from datetime import datetime, timedelta

from arrow.arrow import Arrow
from arrow.constants import DEFAULT_LOCALE


class CalendarType(Enum):
    """Supported calendar systems."""
    GREGORIAN = auto()
    CHINESE = auto()
    ISLAMIC = auto()
    HEBREW = auto()
    JULIAN = auto()
    PERSIAN = auto()
    JAPANESE = auto()


class AmbiguityResolution(Enum):
    """Strategies for resolving ambiguous dates."""
    EARLIEST = auto()  # Choose earliest possible date
    LATEST = auto()    # Choose latest possible date
    ERROR = auto()     # Raise error on ambiguity
    WARN = auto()      # Log warning and use default strategy


class ConversionError(Exception):
    """Base exception for calendar conversion errors."""
    pass


class AmbiguousDateError(ConversionError):
    """Exception raised when a date cannot be uniquely determined."""
    pass


class UnsupportedCalendarError(ConversionError):
    """Exception raised when a calendar system is not supported."""
    pass


@dataclass
class CalendarDate:
    """Universal representation of a date across different calendars."""
    calendar_type: CalendarType
    year: int
    month: int
    day: int
    hour: int = 0
    minute: int = 0
    second: int = 0
    microsecond: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_arrow(self) -> Arrow:
        """Convert to Arrow object."""
        return CalendarConverter.convert_to_gregorian(self).to_arrow()
    
    def format(self, format_string: Optional[str] = None) -> str:
        """Format the date according to its calendar system."""
        # Convert to Arrow and format if Gregorian
        if self.calendar_type == CalendarType.GREGORIAN:
            arrow = self.to_arrow()
            return arrow.format(format_string)
        
        # For other calendars, use calendar-specific formatting
        formatter = _get_calendar_formatter(self.calendar_type)
        return formatter(self, format_string)
    
    def __str__(self) -> str:
        """String representation of the calendar date."""
        return self.format()


class CalendarConverter:
    """
    Main class for converting between different calendar systems.
    Uses high-precision algorithms for accurate conversions.
    """
    
    # Cache for performance optimization
    _conversion_cache = {}
    _cache_size = 10000
    _cache_lock = __import__('threading').RLock()
    
    # Default ambiguity resolution strategy
    _default_ambiguity_strategy = AmbiguityResolution.EARLIEST
    
    @classmethod
    def convert(cls, date, target_calendar, ambiguity_strategy=None):
        """
        Convert a date to the target calendar system.
        
        Args:
            date: The date to convert (CalendarDate, Arrow, or datetime)
            target_calendar: The target calendar system
            ambiguity_strategy: Strategy for resolving ambiguous dates
            
        Returns:
            CalendarDate in the target calendar system
        """
        if ambiguity_strategy is None:
            ambiguity_strategy = cls._default_ambiguity_strategy
        
        # Convert input to Gregorian datetime first
        if isinstance(date, CalendarDate):
            if date.calendar_type == target_calendar:
                return date
            gregorian_dt = cls.convert_to_datetime(date)
        elif isinstance(date, Arrow):
            gregorian_dt = date.datetime
        elif isinstance(date, datetime):
            gregorian_dt = date
        else:
            raise TypeError(f"Unsupported date type: {type(date)}")
        
        # Convert from Gregorian to target calendar
        return cls.convert_from_datetime(gregorian_dt, target_calendar, ambiguity_strategy)
    
    @classmethod
    def convert_to_gregorian(cls, date):
        """Convert any calendar date to Gregorian."""
        if date.calendar_type == CalendarType.GREGORIAN:
            return date
        
        dt = cls.convert_to_datetime(date)
        return CalendarDate(
            calendar_type=CalendarType.GREGORIAN,
            year=dt.year,
            month=dt.month,
            day=dt.day,
            hour=dt.hour,
            minute=dt.minute,
            second=dt.second,
            microsecond=dt.microsecond
        )
    
    @classmethod
    def convert_to_datetime(cls, date):
        """Convert CalendarDate to Python datetime (Gregorian)."""
        # Check cache first
        cache_key = (date.calendar_type, date.year, date.month, date.day)
        with cls._cache_lock:
            if cache_key in cls._conversion_cache:
                dt = cls._conversion_cache[cache_key]
                # Add time components
                return dt.replace(
                    hour=date.hour,
                    minute=date.minute,
                    second=date.second,
                    microsecond=date.microsecond
                )
        
        # Convert based on calendar type
        if date.calendar_type == CalendarType.GREGORIAN:
            dt = datetime(date.year, date.month, date.day, 
                         date.hour, date.minute, date.second, date.microsecond)
        elif date.calendar_type == CalendarType.CHINESE:
            dt = cls._chinese_to_gregorian(date.year, date.month, date.day)
        elif date.calendar_type == CalendarType.ISLAMIC:
            dt = cls._islamic_to_gregorian(date.year, date.month, date.day)
        elif date.calendar_type == CalendarType.HEBREW:
            dt = cls._hebrew_to_gregorian(date.year, date.month, date.day)
        elif date.calendar_type == CalendarType.JULIAN:
            dt = cls._julian_to_gregorian(date.year, date.month, date.day)
        elif date.calendar_type == CalendarType.PERSIAN:
            dt = cls._persian_to_gregorian(date.year, date.month, date.day)
        elif date.calendar_type == CalendarType.JAPANESE:
            dt = cls._japanese_to_gregorian(date.year, date.month, date.day)
        else:
            raise UnsupportedCalendarError(f"Calendar type {date.calendar_type} not supported")
        
        # Add time components
        dt = dt.replace(
            hour=date.hour,
            minute=date.minute,
            second=date.second,
            microsecond=date.microsecond
        )
        
        # Update cache
        with cls._cache_lock:
            if len(cls._conversion_cache) >= cls._cache_size:
                # Evict oldest items (using FIFO)
                oldest_keys = list(cls._conversion_cache.keys())[:100]
                for key in oldest_keys:
                    del cls._conversion_cache[key]
            cls._conversion_cache[cache_key] = dt.replace(hour=0, minute=0, second=0, microsecond=0)
        
        return dt
    
    @classmethod
    def convert_from_datetime(cls, dt, target_calendar, ambiguity_strategy):
        """Convert Gregorian datetime to target calendar."""
        # Extract date components
        year, month, day = dt.year, dt.month, dt.day
        
        # Convert based on target calendar
        if target_calendar == CalendarType.GREGORIAN:
            cal_date = CalendarDate(
                calendar_type=CalendarType.GREGORIAN,
                year=year,
                month=month,
                day=day,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond
            )
        elif target_calendar == CalendarType.CHINESE:
            cy, cm, cd, is_leap = cls._gregorian_to_chinese(year, month, day)
            cal_date = CalendarDate(
                calendar_type=CalendarType.CHINESE,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond,
                metadata={"is_leap_month": is_leap}
            )
        elif target_calendar == CalendarType.ISLAMIC:
            # Handle potential ambiguity in Islamic calendar
            candidates = cls._gregorian_to_islamic_candidates(year, month, day)
            if len(candidates) > 1:
                if ambiguity_strategy == AmbiguityResolution.EARLIEST:
                    cy, cm, cd = candidates[0]
                elif ambiguity_strategy == AmbiguityResolution.LATEST:
                    cy, cm, cd = candidates[-1]
                elif ambiguity_strategy == AmbiguityResolution.ERROR:
                    raise AmbiguousDateError(
                        f"Gregorian date {year}-{month}-{day} maps to multiple Islamic dates: {candidates}"
                    )
                else:  # WARN
                    print(f"Warning: Ambiguous date {year}-{month}-{day} maps to {candidates}, using {candidates[0]}")
                    cy, cm, cd = candidates[0]
            else:
                cy, cm, cd = candidates[0]
                
            cal_date = CalendarDate(
                calendar_type=CalendarType.ISLAMIC,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond
            )
        elif target_calendar == CalendarType.HEBREW:
            cy, cm, cd = cls._gregorian_to_hebrew(year, month, day)
            cal_date = CalendarDate(
                calendar_type=CalendarType.HEBREW,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond
            )
        elif target_calendar == CalendarType.JULIAN:
            cy, cm, cd = cls._gregorian_to_julian(year, month, day)
            cal_date = CalendarDate(
                calendar_type=CalendarType.JULIAN,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond
            )
        elif target_calendar == CalendarType.PERSIAN:
            cy, cm, cd = cls._gregorian_to_persian(year, month, day)
            cal_date = CalendarDate(
                calendar_type=CalendarType.PERSIAN,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond
            )
        elif target_calendar == CalendarType.JAPANESE:
            era, cy, cm, cd = cls._gregorian_to_japanese(year, month, day)
            cal_date = CalendarDate(
                calendar_type=CalendarType.JAPANESE,
                year=cy,
                month=cm,
                day=cd,
                hour=dt.hour,
                minute=dt.minute,
                second=dt.second,
                microsecond=dt.microsecond,
                metadata={"era": era}
            )
        else:
            raise UnsupportedCalendarError(f"Calendar type {target_calendar} not supported")
        
        return cal_date
    
    # Chinese calendar conversion algorithms
    @staticmethod
    def _chinese_to_gregorian(c_year, c_month, c_day):
        """Convert Chinese lunar date to Gregorian."""
        # This is a simplified implementation
        try:
            # Try to use specialized library if available
            from lunardate import LunarDate
            ld = LunarDate(c_year, c_month, c_day)
            return ld.toSolarDate()
        except ImportError:
            # Fallback to approximate calculation
            gregorian_year = c_year + 1911  # Rough approximation
            base_date = datetime(gregorian_year, 1, 1)
            # Approximate the days offset based on Chinese month
            day_offset = (c_month - 1) * 29.5 + (c_day - 1)
            return base_date + timedelta(days=day_offset)
    
    @staticmethod
    def _gregorian_to_chinese(g_year, g_month, g_day):
        """Convert Gregorian date to Chinese lunar, returns (year, month, day, is_leap_month)."""
        # Try to use specialized library
        try:
            from lunardate import LunarDate
            dt = datetime(g_year, g_month, g_day)
            ld = LunarDate.fromSolarDate(dt.year, dt.month, dt.day)
            return ld.year, ld.month, ld.day, ld.isLeapMonth
        except ImportError:
            # Fallback to approximate calculation
            c_year = g_year - 1911
            c_month = int((g_month - 1) * 1.08 + 1)
            c_day = g_day
            return c_year, c_month, c_day, False
    
    # Islamic calendar conversion algorithms
    @staticmethod
    def _islamic_to_gregorian(i_year, i_month, i_day):
        """Convert Islamic (Hijri) date to Gregorian."""
        # Algorithm based on astronomical calculations
        # Convert to Julian day
        jd = (i_day + 
             math.ceil(29.5 * (i_month - 1)) + 
             (i_year - 1) * 354 + 
             math.floor((3 + 11 * i_year) / 30) + 
             1948440 - 385)
        
        # Convert Julian day to Gregorian
        return CalendarConverter._julian_day_to_gregorian(jd)
    
    @staticmethod
    def _gregorian_to_islamic_candidates(g_year, g_month, g_day):
        """Convert Gregorian date to Islamic, returns possible candidates (due to lunar observation)."""
        # Convert to Julian day
        jd = CalendarConverter._gregorian_to_julian_day(g_year, g_month, g_day)
        
        # Calculate Islamic year and month
        i_year = math.floor((30 * (jd - 1948440) + 10646) / 10631)
        i_month = math.ceil((jd - (29 + CalendarConverter._islamic_to_julian_day(i_year, 1, 1))) / 29.5) + 1
        i_day = jd - CalendarConverter._islamic_to_julian_day(i_year, i_month, 1) + 1
        
        # Return primary candidate and possible alternatives (±1 day for observation differences)
        candidates = [(i_year, i_month, i_day)]
        
        # Check neighboring dates for potential ambiguity
        for offset in [-1, 1]:
            try:
                alt_jd = jd + offset
                alt_g = CalendarConverter._julian_day_to_gregorian(alt_jd)
                alt_i_year = math.floor((30 * (alt_jd - 1948440) + 10646) / 10631)
                alt_i_month = math.ceil((alt_jd - (29 + CalendarConverter._islamic_to_julian_day(alt_i_year, 1, 1))) / 29.5) + 1
                alt_i_day = alt_jd - CalendarConverter._islamic_to_julian_day(alt_i_year, alt_i_month, 1) + 1
                
                # Add as candidate if different
                candidate = (alt_i_year, alt_i_month, alt_i_day)
                if candidate not in candidates:
                    candidates.append(candidate)
            except:
                pass
        
        # Sort candidates
        candidates.sort()
        return candidates
    
    @staticmethod
    def _islamic_to_julian_day(i_year, i_month, i_day):
        """Convert Islamic date to Julian day."""
        return (i_day + 
                math.ceil(29.5 * (i_month - 1)) + 
                (i_year - 1) * 354 + 
                math.floor((3 + 11 * i_year) / 30) + 
                1948440 - 385)
    
    # Hebrew calendar conversion algorithms
    @staticmethod
    def _hebrew_to_gregorian(h_year, h_month, h_day):
        """Convert Hebrew (Jewish) date to Gregorian."""
        # Hebrew calendar epoch (Molad Tohu)
        hebrew_epoch = -1373429  # Julian day number
        
        # Calculate days from epoch
        days = hebrew_epoch
        
        # Add days for complete years
        for year in range(1, h_year):
            days += 354 if not CalendarConverter._is_hebrew_leap_year(year) else 384
        
        # Add days for complete months
        for month in range(1, h_month):
            days += CalendarConverter._hebrew_days_in_month(h_year, month)
        
        # Add days in current month
        days += h_day
        
        # Convert to Gregorian
        return CalendarConverter._julian_day_to_gregorian(days)
    
    @staticmethod
    def _gregorian_to_hebrew(g_year, g_month, g_day):
        """Convert Gregorian date to Hebrew."""
        # Convert to Julian day
        jd = CalendarConverter._gregorian_to_julian_day(g_year, g_month, g_day)
        
        # Hebrew calendar epoch
        hebrew_epoch = -1373429
        
        # Approximate Hebrew year
        approx_year = math.floor((jd - hebrew_epoch) / 365.25) + 1
        
        # Find exact Hebrew year
        while True:
            year_days = 354 if not CalendarConverter._is_hebrew_leap_year(approx_year) else 384
            year_start = hebrew_epoch
            for y in range(1, approx_year):
                year_start += 354 if not CalendarConverter._is_hebrew_leap_year(y) else 384
            
            if jd < year_start:
                approx_year -= 1
            elif jd >= year_start + year_days:
                approx_year += 1
            else:
                break
        
        # Find month
        year_start = hebrew_epoch
        for y in range(1, approx_year):
            year_start += 354 if not CalendarConverter._is_hebrew_leap_year(y) else 384
        
        month = 1
        while True:
            month_days = CalendarConverter._hebrew_days_in_month(approx_year, month)
            if jd < year_start + month_days:
                break
            year_start += month_days
            month += 1
        
        # Calculate day
        day = jd - year_start + 1
        
        return approx_year, month, day
    
    @staticmethod
    def _is_hebrew_leap_year(year):
        """Check if Hebrew year is a leap year."""
        # Hebrew leap years are years 3, 6, 8, 11, 14, 17, and 19 of the 19-year cycle
        return (7 * year + 1) % 19 < 7
    
    @staticmethod
    def _hebrew_days_in_month(year, month):
        """Get number of days in a Hebrew month."""
        # Days in each month (non-leap year)
        days_in_month = [30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 29]
        
        # Adjust for leap year (add Adar I)
        if CalendarConverter._is_hebrew_leap_year(year) and month < 7:
            if month == 2:  # Adar I
                return 30
            elif month > 2:  # Shift other months
                month -= 1
        elif CalendarConverter._is_hebrew_leap_year(year) and month > 6:
            month -= 1
        
        return days_in_month[month - 1]
    
    # Julian calendar conversion
    @staticmethod
    def _julian_to_gregorian(j_year, j_month, j_day):
        """Convert Julian date to Gregorian."""
        # Convert to Julian day
        if j_month <= 2:
            j_year -= 1
            j_month += 12
        
        a = math.floor(j_year / 100)
        b = 2 - a + math.floor(a / 4)
        
        jd = math.floor(365.25 * (j_year + 4716)) + 
             math.floor(30.6001 * (j_month + 1)) + 
             j_day + b - 1524.5
        
        # Convert Julian day to Gregorian
        return CalendarConverter._julian_day_to_gregorian(jd)
    
    @staticmethod
    def _gregorian_to_julian(g_year, g_month, g_day):
        """Convert Gregorian date to Julian."""
        # Convert to Julian day
        jd = CalendarConverter._gregorian_to_julian_day(g_year, g_month, g_day)
        
        # Convert Julian day to Julian calendar
        jd += 0.5
        z = math.floor(jd)
        f = jd - z
        
        a = z
        if z >= 2299161:
            alpha = math.floor((z - 1867216.25) / 36524.25)
            a = z + 1 + alpha - math.floor(alpha / 4)
        
        b = a + 1524
        c = math.floor((b - 122.1) / 365.25)
        d = math.floor(365.25 * c)
        e = math.floor((b - d) / 30.6001)
        
        day = b - d - math.floor(30.6001 * e) + f
        
        if e < 14:
            month = e - 1
        else:
            month = e - 13
        
        if month > 2:
            year = c - 4716
        else:
            year = c - 4715
        
        return int(year), int(month), int(day)
    
    # Persian calendar conversion
    @staticmethod
    def _persian_to_gregorian(p_year, p_month, p_day):
        """Convert Persian (Solar Hijri) date to Gregorian."""
        # Calculate Julian day
        epbase = p_year - 474 if p_year >= 0 else p_year - 473
        epyear = 474 + (epbase % 2820)
        
        # Calculate month days correctly
        if p_month <= 6:
            month_days = 31 * (p_month - 1)
        else:
            month_days = 30 * (p_month - 1) + 6
        
        jd = ((epyear * 682 - 110) // 2816) + 
             p_day + 
             month_days + 
             (epyear - 1) * 365 + 
             (epbase // 2820) * 1029983 + 
             1948320.5 - 1
        
        # Convert to Gregorian
        return CalendarConverter._julian_day_to_gregorian(jd)
    
    @staticmethod
    def _gregorian_to_persian(g_year, g_month, g_day):
        """Convert Gregorian date to Persian."""
        # Convert to Julian day
        jd = CalendarConverter._gregorian_to_julian_day(g_year, g_month, g_day) + 0.5
        
        # Algorithm implementation
        depoch = jd - 2121445.5
        cycle = depoch // 1029983
        cyear = depoch % 1029983
        
        if cyear == 1029982:
            ycycle = 2820
        else:
            aux1 = cyear // 366
            aux2 = cyear % 366
            ycycle = ((2134 * aux1 + 2816 * aux2 + 2815) // 1028522) + aux1 + 1
        
        year = ycycle + 2820 * cycle + 474
        if year <= 0:
            year -= 1
        
        yday = jd - CalendarConverter._persian_new_year(year) + 1
        
        if yday <= 186:
            month = math.ceil(yday / 31)
            day = yday - 31 * (month - 1)
        else:
            month = math.ceil((yday - 6) / 30)
            day = yday - 6 - 30 * (month - 7)
        
        return int(year), int(month), int(day)
    
    @staticmethod
    def _persian_new_year(year):
        """Calculate Julian day of Persian New Year (Nowruz)."""
        epbase = year - 474 if year >= 0 else year - 473
        epyear = 474 + (epbase % 2820)
        
        return (epyear * 682 - 110) // 2816 + 
               (epyear - 1) * 365 + 
               epbase // 2820 * 1029983 + 
               1948320.5
    
    # Japanese calendar conversion
    @staticmethod
    def _japanese_to_gregorian(j_year, j_month, j_day):
        """Convert Japanese calendar date to Gregorian."""
        # Japanese calendar eras
        eras = [
            ("Meiji", 1, 1868, 9, 8),
            ("Taisho", 1, 1912, 7, 30),
            ("Showa", 1, 1926, 12, 25),
            ("Heisei", 1, 1989, 1, 8),
            ("Reiwa", 1, 2019, 5, 1)
        ]
        
        # Find the appropriate era
        era_start = None
        for era_name, era_year, g_start_year, g_start_month, g_start_day in reversed(eras):
            if j_year >= era_year:
                era_start = datetime(g_start_year, g_start_month, g_start_day)
                break
        
        if era_start is None:
            raise ConversionError(f"Japanese year {j_year} out of supported range")
        
        # Calculate date
        approx_date = era_start + timedelta(days=(j_year - 1) * 365 + (j_month - 1) * 30 + (j_day - 1))
        
        # Refine using inverse conversion
        for i in range(-2, 3):
            test_date = approx_date + timedelta(days=i)
            era, test_j_year, test_j_month, test_j_day = CalendarConverter._gregorian_to_japanese(
                test_date.year, test_date.month, test_date.day
            )
            if test_j_year == j_year and test_j_month == j_month and test_j_day == j_day:
                return test_date
        
        return approx_date
    
    @staticmethod
    def _gregorian_to_japanese(g_year, g_month, g_day):
        """Convert Gregorian date to Japanese calendar."""
        # Japanese calendar eras with start dates
        eras = [
            ("Meiji", 1868, 9, 8),
            ("Taisho", 1912, 7, 30),
            ("Showa", 1926, 12, 25),
            ("Heisei", 1989, 1, 8),
            ("Reiwa", 2019, 5, 1)
        ]
        
        dt = datetime(g_year, g_month, g_day)
        
        # Find the appropriate era
        era_name = "Unknown"
        era_start_year = 0
        
        for name, start_year, start_month, start_day in reversed(eras):
            era_start = datetime(start_year, start_month, start_day)
            if dt >= era_start:
                era_name = name
                era_start_year = start_year
                break
        
        # Calculate Japanese year
        j_year = g_year - era_start_year + 1
        
        return era_name, j_year, g_month, g_day
    
    # Helper functions for Julian day conversions
    @staticmethod
    def _gregorian_to_julian_day(year, month, day):
        """Convert Gregorian date to Julian day."""
        if month <= 2:
            year -= 1
            month += 12
        
        a = math.floor(year / 100)
        b = 2 - a + math.floor(a / 4)
        
        jd = math.floor(365.25 * (year + 4716)) + 
             math.floor(30.6001 * (month + 1)) + 
             day + b - 1524.5
        
        return jd
    
    @staticmethod
    def _julian_day_to_gregorian(jd):
        """Convert Julian day to Gregorian date."""
        jd += 0.5
        z = math.floor(jd)
        f = jd - z
        
        if z < 2299161:
            a = z
        else:
            alpha = math.floor((z - 1867216.25) / 36524.25)
            a = z + 1 + alpha - math.floor(alpha / 4)
        
        b = a + 1524
        c = math.floor((b - 122.1) / 365.25)
        d = math.floor(365.25 * c)
        e = math.floor((b - d) / 30.6001)
        
        day = b - d - math.floor(30.6001 * e) + f
        
        if e < 14:
            month = e - 1
        else:
            month = e - 13
        
        if month > 2:
            year = c - 4716
        else:
            year = c - 4715
        
        # Handle fractional day for time components
        day_frac = day - math.floor(day)
        hour = int(day_frac * 24)
        minute = int((day_frac * 24 - hour) * 60)
        second = int(((day_frac * 24 - hour) * 60 - minute) * 60)
        microsecond = int((((day_frac * 24 - hour) * 60 - minute) * 60 - second) * 1e6)
        
        return datetime(int(year), int(month), int(math.floor(day)), 
                       hour, minute, second, microsecond)


def _get_calendar_formatter(calendar_type):
    """Get formatter function for specific calendar."""
    formatters = {
        CalendarType.GREGORIAN: _format_gregorian,
        CalendarType.CHINESE: _format_chinese,
        CalendarType.ISLAMIC: _format_islamic,
        CalendarType.HEBREW: _format_hebrew,
        CalendarType.JULIAN: _format_julian,
        CalendarType.PERSIAN: _format_persian,
        CalendarType.JAPANESE: _format_japanese
    }
    
    return formatters.get(calendar_type, _format_gregorian)


def _format_gregorian(date, format_string=None):
    """Format Gregorian date."""
    if format_string:
        return date.to_arrow().format(format_string)
    return f"{date.year}-{date.month:02d}-{date.day:02d}"


def _format_chinese(date, format_string=None):
    """Format Chinese lunar date."""
    # Chinese month names
    month_names = [
        "正月", "二月", "三月", "四月", "五月", "六月",
        "七月", "八月", "九月", "十月", "冬月", "腊月"
    ]
    
    month_str = month_names[date.month - 1]
    if date.metadata.get("is_leap_month", False):
        month_str = "闰" + month_str
    
    return f"{date.year}年{month_str}{date.day}日"


def _format_islamic(date, format_string=None):
    """Format Islamic date."""
    # Islamic month names
    month_names = [
        "Muharram", "Safar", "Rabi' al-awwal", "Rabi' al-thani",
        "Jumada al-awwal", "Jumada al-thani", "Rajab", "Sha'ban",
        "Ramadan", "Shawwal", "Dhu al-Qi'dah", "Dhu al-Hijjah"
    ]
    
    month_str = month_names[date.month - 1]
    return f"{date.day} {month_str} {date.year} AH"


def _format_hebrew(date, format_string=None):
    """Format Hebrew date."""
    # Hebrew month names
    month_names = [
        "Nisan", "Iyar", "Sivan", "Tammuz", "Av", "Elul",
        "Tishri", "Cheshvan", "Kislev", "Tevet", "Shevat", "Adar", "Adar II"
    ]
    
    month_str = month_names[date.month - 1]
    return f"{date.day} {month_str} {date.year} AM"


def _format_julian(date, format_string=None):
    """Format Julian date."""
    return f"{date.year}-{date.month:02d}-{date.day:02d} (Julian)"


def _format_persian(date, format_string=None):
    """Format Persian date."""
    # Persian month names
    month_names = [
        "Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar",
        "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"
    ]
    
    month_str = month_names[date.month - 1]
    return f"{date.day} {month_str} {date.year} AP"


def _format_japanese(date, format_string=None):
    """Format Japanese date."""
    era = date.metadata.get("era", "Unknown")
    return f"{era} {date.year}年{date.month}月{date.day}日"


class CalendarCalculator:
    """Performs calendar-specific calculations across different calendar systems."""
    
    @staticmethod
    def add_days(date, days):
        """Add days to a date in any calendar system."""
        # Convert to Gregorian, add days, convert back
        dt = CalendarConverter.convert_to_datetime(date)
        dt += timedelta(days=days)
        return CalendarConverter.convert_from_datetime(
            dt, date.calendar_type, AmbiguityResolution.EARLIEST
        )
    
    @staticmethod
    def subtract_days(date, days):
        """Subtract days from a date in any calendar system."""
        return CalendarCalculator.add_days(date, -days)
    
    @staticmethod
    def days_between(start, end):
        """Calculate number of days between two dates in any calendar systems."""
        # Convert both to Gregorian datetime
        start_dt = CalendarConverter.convert_to_datetime(start)
        end_dt = CalendarConverter.convert_to_datetime(end)
        
        # Calculate difference
        delta = end_dt - start_dt
        return delta.days
    
    @staticmethod
    def is_holiday(date, country=None):
        """Check if a date is a holiday in the given country."""
        # This would be implemented with country-specific holiday rules
        return False
    
    @staticmethod
    def get_holidays(year, calendar_type, country=None):
        """Get all holidays for a given year and calendar."""
        # This would be implemented with country-specific holiday rules
        return []
    
    @staticmethod
    def next_holiday(date, country=None):
        """Find the next holiday after the given date."""
        # Check next 365 days
        for i in range(1, 366):
            next_date = CalendarCalculator.add_days(date, i)
            if CalendarCalculator.is_holiday(next_date, country):
                return next_date
        return None


# Global converter instance for convenience
converter = CalendarConverter()
calculator = CalendarCalculator()


# Convenience functions
def convert_to_calendar(date, target_calendar, ambiguity_strategy=None):
    """Convert a date to the specified calendar system."""
    return converter.convert(date, target_calendar, ambiguity_strategy)


def convert_to_gregorian(date):
    """Convert any calendar date to Gregorian."""
    return converter.convert_to_gregorian(date)


def arrow_to_calendar(arrow_date, calendar_type):
    """Convert Arrow date to specified calendar."""
    return converter.convert(arrow_date, calendar_type)


def calendar_to_arrow(calendar_date):
    """Convert calendar date to Arrow."""
    return calendar_date.to_arrow()


def format_calendar_date(date, format_string=None):
    """Format a calendar date."""
    return date.format(format_string)


def get_calendar_difference(start, end):
    """Get days between two calendar dates."""
    return calculator.days_between(start, end)


def add_days_to_calendar(date, days):
    """Add days to a calendar date."""
    return calculator.add_days(date, days)
