"""Time-based rule implementations."""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from .base import TimeRule


class FixedTimeRule(TimeRule):
    """Rule that matches a specific fixed time."""
    
    def __init__(self, name: str, fixed_time: datetime, tolerance: Optional[timedelta] = None, priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.fixed_time = fixed_time
        self.tolerance = tolerance or timedelta(0)
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the datetime matches the fixed time within tolerance."""
        if not self.is_effective(dt):
            return False
        
        time_diff = abs(dt - self.fixed_time)
        return time_diff <= self.tolerance


class TimeIntervalRule(TimeRule):
    """Rule that matches a specific time interval."""
    
    def __init__(self, name: str, start_time: datetime, end_time: datetime, priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.start_time = start_time
        self.end_time = end_time
        
        if self.start_time >= self.end_time:
            raise ValueError("Start time must be before end time")
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the datetime is within the interval."""
        if not self.is_effective(dt):
            return False
        
        return self.start_time <= dt <= self.end_time


class RecurringTimeRule(TimeRule):
    """Rule that matches recurring time patterns."""
    
    def __init__(self, name: str, pattern: Dict[str, Any], priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.pattern = pattern
        
        # Validate pattern keys
        valid_keys = ["year", "month", "day", "hour", "minute", "second", "weekday", "isoweekday"]
        for key in self.pattern:
            if key not in valid_keys:
                raise ValueError(f"Invalid pattern key: {key}")
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the datetime matches the recurring pattern."""
        if not self.is_effective(dt):
            return False
        
        for key, value in self.pattern.items():
            dt_value = getattr(dt, key)
            
            if isinstance(value, list):
                if dt_value not in value:
                    return False
            elif isinstance(value, range):
                if dt_value not in value:
                    return False
            else:
                if dt_value != value:
                    return False
        
        return True


class BusinessHoursRule(TimeRule):
    """Rule that matches standard business hours (9 AM to 5 PM, Monday to Friday)."""
    
    def __init__(self, name: str, start_hour: int = 9, end_hour: int = 17, workdays: List[int] = [0, 1, 2, 3, 4], priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.start_hour = start_hour
        self.end_hour = end_hour
        self.workdays = workdays  # Monday=0 to Sunday=6
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the datetime is within business hours."""
        if not self.is_effective(dt):
            return False
        
        # Check weekday
        if dt.weekday() not in self.workdays:
            return False
        
        # Check hour
        return self.start_hour <= dt.hour < self.end_hour


class TimeDeltaRule(TimeRule):
    """Rule that matches relative time differences from a reference time."""
    
    def __init__(self, name: str, reference_time: datetime, delta: timedelta, comparison: str = "<", priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.reference_time = reference_time
        self.delta = delta
        self.comparison = comparison.lower()
        
        valid_comparisons = ["<", "<=", ">", ">=", "==", "!="]
        if self.comparison not in valid_comparisons:
            raise ValueError(f"Invalid comparison operator: {comparison}")
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the time difference matches the comparison."""
        if not self.is_effective(dt):
            return False
        
        time_diff = dt - self.reference_time
        
        if self.comparison == "<":
            return time_diff < self.delta
        elif self.comparison == "<=":
            return time_diff <= self.delta
        elif self.comparison == ">":
            return time_diff > self.delta
        elif self.comparison == ">=":
            return time_diff >= self.delta
        elif self.comparison == "==":
            return time_diff == self.delta
        elif self.comparison == "!=":
            return time_diff != self.delta
        
        return False
