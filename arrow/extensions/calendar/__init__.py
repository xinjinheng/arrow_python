"""Calendar extensions for Arrow."""

from .base import BaseCalendar
from .gregorian import GregorianCalendar
from .manager import CalendarManager, calendar_manager

# Try to import optional calendars
try:
    from .lunar import LunarCalendar
except ImportError:
    LunarCalendar = None

try:
    from .hijri import HijriCalendar
except ImportError:
    HijriCalendar = None


__all__ = [
    "BaseCalendar",
    "GregorianCalendar",
    "CalendarManager",
    "calendar_manager",
]

# Add optional calendars to __all__ if available
if LunarCalendar is not None:
    __all__.append("LunarCalendar")

if HijriCalendar is not None:
    __all__.append("HijriCalendar")
