"""
Provides calendar event management and conflict detection functionality.

Includes Event, Calendar, and ConflictDetector classes with support for:
- Multi-timezone events
- Recurring events with various repeat patterns
- Conflict detection
- iCalendar (RFC 5545) import/export
"""

import re
from typing import List, Optional, Dict, Union, Generator, Any
from datetime import timedelta
from enum import Enum
from arrow import Arrow


class RepeatRuleFrequency(Enum):
    """Enumeration of supported repeat frequencies."""
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    MONTHLY_BY_WEEKDAY = "MONTHLY_BY_WEEKDAY"
    YEARLY = "YEARLY"


class ConflictLevel(Enum):
    """Enumeration of event conflict levels."""
    NONE = 0
    ADJACENT = 1
    PARTIAL = 2
    FULL = 3


class Event:
    """Represents a calendar event with optional recurrence."""
    
    def __init__(
        self,
        title: str,
        start: Arrow,
        end: Arrow,
        description: Optional[str] = None,
        repeat_rule: Optional[Dict[str, Any]] = None,
        participants: Optional[List[str]] = None,
        event_id: Optional[str] = None,
    ):
        self.title = title
        self.start = start
        self.end = end
        self.description = description
        self.repeat_rule = repeat_rule
        self.participants = participants or []
        self.event_id = event_id or self._generate_event_id()
        
        # Validate event
        if self.start >= self.end:
            raise ValueError("End time must be after start time")
        
    def _generate_event_id(self) -> str:
        """Generates a unique event ID."""
        import uuid
        return str(uuid.uuid4())
    
    def duration(self) -> timedelta:
        """Returns the event duration."""
        return self.end - self.start
    
    def occurs_at(self, time: Arrow) -> bool:
        """Checks if the event occurs at the specified time."""
        return self.start <= time < self.end
    
    def generate_recurrences(self, count: int = 10) -> Generator["Event", None, None]:
        """Generates future recurrence instances of the event."""
        if not self.repeat_rule:
            yield self
            return
            
        freq = self.repeat_rule.get("freq")
        interval = self.repeat_rule.get("interval", 1)
        until = self.repeat_rule.get("until")
        
        if not freq:
            yield self
            return
            
        current = self
        yield current
        
        for i in range(1, count):
            if until and current.start >= until:
                break
                
            current = current._get_next_recurrence(freq, interval, i)
            yield current
    
    def _get_next_recurrence(self, freq: RepeatRuleFrequency, interval: int, index: int) -> "Event":
        """Gets the next recurrence of the event based on the frequency."""
        if freq == RepeatRuleFrequency.DAILY:
            new_start = self.start.shift(days=interval)
            new_end = self.end.shift(days=interval)
        elif freq == RepeatRuleFrequency.WEEKLY:
            new_start = self.start.shift(weeks=interval)
            new_end = self.end.shift(weeks=interval)
        elif freq == RepeatRuleFrequency.MONTHLY:
            new_start = self.start.shift(months=interval)
            new_end = self.end.shift(months=interval)
        elif freq == RepeatRuleFrequency.MONTHLY_BY_WEEKDAY:
            # Monthly by weekday (e.g., 2nd Tuesday of every month)
            nth = self.repeat_rule.get("nth")
            weekday = self.repeat_rule.get("weekday")
            
            if nth is not None and weekday is not None:
                # Get the next occurrence of the specified weekday in the next month
                new_start = self.start.shift(months=interval)
                # Calculate how many days to shift to reach the nth occurrence
                current_nth = (new_start.day - 1) // 7 + 1
                days_to_shift = (nth - current_nth) * 7 + (weekday - new_start.weekday())
                # If days_to_shift is negative, shift to the next month
                if days_to_shift < 0:
                    days_to_shift += 31
                new_start = new_start.shift(days=days_to_shift)
                new_end = new_start + self.duration()
            else:
                # Fallback to regular monthly
                new_start = self.start.shift(months=interval)
                new_end = self.end.shift(months=interval)
        elif freq == RepeatRuleFrequency.YEARLY:
            new_start = self.start.shift(years=interval)
            new_end = self.end.shift(years=interval)
        else:
            # Fallback to no shift
            new_start = self.start
            new_end = self.end
        
        return Event(
            title=self.title,
            start=new_start,
            end=new_end,
            description=self.description,
            repeat_rule=self.repeat_rule,
            participants=self.participants,
            event_id=f"{self.event_id}_recurrence_{index+1}"
        )
    
    def convert_timezone(self, tz: str) -> "Event":
        """Converts the event to a different timezone while preserving the actual time."""
        new_start = self.start.to(tz)
        new_end = self.end.to(tz)
        
        return Event(
            title=self.title,
            start=new_start,
            end=new_end,
            description=self.description,
            repeat_rule=self.repeat_rule,
            participants=self.participants,
            event_id=self.event_id
        )
    
    def to_ical(self) -> str:
        """Converts the event to iCalendar format."""
        # This is a simplified implementation
        ical = [
            "BEGIN:VEVENT",
            f"UID:{self.event_id}",
            f"DTSTART:{self.start.format('YYYYMMDDTHHmmssZ')}",
            f"DTEND:{self.end.format('YYYYMMDDTHHmmssZ')}",
            f"SUMMARY:{self.title}"
        ]
        
        if self.description:
            ical.append(f"DESCRIPTION:{self.description}")
        
        if self.repeat_rule:
            freq = self.repeat_rule.get("freq")
            if freq:
                rrule_parts = [f"FREQ={freq.value}"]
                interval = self.repeat_rule.get("interval")
                if interval and interval != 1:
                    rrule_parts.append(f"INTERVAL={interval}")
                nth = self.repeat_rule.get("nth")
                weekday = self.repeat_rule.get("weekday")
                if nth and weekday and freq == RepeatRuleFrequency.MONTHLY_BY_WEEKDAY:
                    # Convert weekday number to iCalendar format (SU=0, MO=1, ..., SA=6)
                    ical_weekday = (weekday + 1) % 7
                    rrule_parts.append(f"BYDAY={nth}{ical_weekday}")
                ical.append(f"RRULE:{';'.join(rrule_parts)}")
        
        ical.append("END:VEVENT")
        return "\r\n".join(ical)
    
    @classmethod
    def from_ical(cls, ical_str: str) -> "Event":
        """Creates an Event from iCalendar format."""
        # This is a simplified implementation
        lines = [line.strip() for line in ical_str.splitlines() if line.strip()]
        
        if not (lines[0] == "BEGIN:VEVENT" and lines[-1] == "END:VEVENT"):
            raise ValueError("Invalid iCalendar event format")
        
        event_data = {}
        repeat_rule = {}
        
        for line in lines[1:-1]:
            if line.startswith("UID:"):
                event_data["event_id"] = line[4:]
            elif line.startswith("DTSTART:"):
                event_data["start"] = Arrow.parse(line[8:])
            elif line.startswith("DTEND:"):
                event_data["end"] = Arrow.parse(line[6:])
            elif line.startswith("SUMMARY:"):
                event_data["title"] = line[8:]
            elif line.startswith("DESCRIPTION:"):
                event_data["description"] = line[12:]
            elif line.startswith("RRULE:"):
                # Parse RRULE
                rrule = line[6:]
                parts = rrule.split(";")
                for part in parts:
                    key, value = part.split("=")
                    if key == "FREQ":
                        repeat_rule["freq"] = RepeatRuleFrequency(value)
                    elif key == "INTERVAL":
                        repeat_rule["interval"] = int(value)
                    elif key == "BYDAY":
                        # Parse BYDAY parameter for monthly_by_weekday
                        # Format: [nth][weekday] (e.g., 2TU for 2nd Tuesday)
                        import re
                        match = re.match(r'([+-]?\d*)(\w{2})', value)
                        if match:
                            nth = int(match.group(1)) if match.group(1) else None
                            weekday_str = match.group(2)
                            # Convert iCalendar weekday to number (SU=0, MO=1, ..., SA=6)
                            weekdays = {"SU": 0, "MO": 1, "TU": 2, "WE": 3, "TH": 4, "FR": 5, "SA": 6}
                            weekday = weekdays.get(weekday_str.upper())
                            if nth and weekday is not None:
                                repeat_rule["nth"] = nth
                                repeat_rule["weekday"] = weekday
        
        if repeat_rule:
            event_data["repeat_rule"] = repeat_rule
        
        return cls(**event_data)
    
    def __str__(self) -> str:
        return f"Event: {self.title} ({self.start.format('YYYY-MM-DD HH:mm ZZ')} to {self.end.format('YYYY-MM-DD HH:mm ZZ')})"
    
    def to_natural_language(self, tz: Optional[str] = None) -> str:
        """Converts the event to a natural language description."""
        start = self.start.to(tz) if tz else self.start
        end = self.end.to(tz) if tz else self.end
        
        # Format the time range
        if start.date() == end.date():
            # Same day
            time_range = f"{start.format('HH:mm')} to {end.format('HH:mm')}"
            day_description = start.humanize(only_distance=True)
        else:
            # Different days
            time_range = f"{start.format('YYYY-MM-DD HH:mm')} to {end.format('YYYY-MM-DD HH:mm')}"
            day_description = f"on {start.format('YYYY-MM-DD')}"
        
        # Add timezone information
        tz_description = f" ({start.tzinfo.name})"
        
        return f"{self.title} {day_description} {time_range}{tz_description}"
    
    def __repr__(self) -> str:
        return self.__str__()


class Calendar:
    """Manages a collection of calendar events."""
    
    def __init__(self, events: Optional[List[Event]] = None):
        self.events = events or []
    
    def add_event(self, event: Event) -> None:
        """Adds an event to the calendar."""
        self.events.append(event)
    
    def remove_event(self, event_id: str) -> None:
        """Removes an event from the calendar by ID."""
        self.events = [event for event in self.events if event.event_id != event_id]
    
    def get_event_by_id(self, event_id: str) -> Optional[Event]:
        """Gets an event by ID."""
        for event in self.events:
            if event.event_id == event_id:
                return event
        return None
    
    def query_events(
        self,
        start: Optional[Arrow] = None,
        end: Optional[Arrow] = None,
        participants: Optional[List[str]] = None,
        title: Optional[str] = None,
        tz: Optional[str] = None
    ) -> List[Event]:
        """Queries events based on various criteria."""
        results = []
        
        for event in self.events:
            # Check time range
            if start and event.end <= start:
                continue
            if end and event.start >= end:
                continue
                
            # Check participants
            if participants and not any(p in event.participants for p in participants):
                continue
                
            # Check title (case-insensitive)
            if title and title.lower() not in event.title.lower():
                continue
                
            # Convert timezone if specified
            if tz:
                event = event.convert_timezone(tz)
                
            results.append(event)
        
        return sorted(results, key=lambda e: e.start)
    
    def to_ical(self) -> str:
        """Converts the calendar to iCalendar format."""
        ical = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Arrow//EN"
        ]
        
        for event in self.events:
            ical.append(event.to_ical())
        
        ical.append("END:VCALENDAR")
        return "\r\n".join(ical)
    
    @classmethod
    def from_ical(cls, ical_str: str) -> "Calendar":
        """Creates a Calendar from iCalendar format."""
        # This is a simplified implementation
        events = []
        
        # Split into individual events
        event_blocks = re.findall(r"BEGIN:VEVENT.*?END:VEVENT", ical_str, re.DOTALL)
        
        for block in event_blocks:
            events.append(Event.from_ical(block))
        
        return cls(events)
    
    def __str__(self) -> str:
        return f"Calendar with {len(self.events)} events"
    
    def __repr__(self) -> str:
        return self.__str__()


class ConflictDetector:
    """Detects conflicts between events."""
    
    def __init__(self, adjacent_threshold: timedelta = timedelta(minutes=15)):
        self.adjacent_threshold = adjacent_threshold
    
    def detect_conflicts(
        self,
        events: List[Event],
        participant: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Detects conflicts between events, optionally filtered by participant."""
        conflicts = []
        
        # Filter events by participant if specified
        if participant:
            events = [event for event in events if participant in event.participants]
        
        # Sort events by start time
        sorted_events = sorted(events, key=lambda e: e.start)
        
        # Check for conflicts - optimized to only check subsequent events that could potentially conflict
        for i in range(len(sorted_events)):
            event1 = sorted_events[i]
            # Check events after event1
            for j in range(i + 1, len(sorted_events)):
                event2 = sorted_events[j]
                
                # If event2 starts after event1 ends plus adjacent threshold, no need to check further
                if event2.start > event1.end + self.adjacent_threshold:
                    break
                
                conflict_level = self._get_conflict_level(event1, event2)
                if conflict_level != ConflictLevel.NONE:
                    conflicts.append({
                        "event1": event1,
                        "event2": event2,
                        "level": conflict_level
                    })
        
        return conflicts
    
    def _get_conflict_level(self, event1: Event, event2: Event) -> ConflictLevel:
        """Determines the conflict level between two events."""
        # Check if events are the same (skip)
        if event1.event_id == event2.event_id:
            return ConflictLevel.NONE
            
        # Check for full conflict
        if event1.start == event2.start and event1.end == event2.end:
            return ConflictLevel.FULL
        
        # Check for partial conflict (overlap)
        if (event1.start < event2.end and event1.end > event2.start):
            return ConflictLevel.PARTIAL
        
        # Check for adjacent events
        if abs(event1.end - event2.start) <= self.adjacent_threshold:
            return ConflictLevel.ADJACENT
        
        return ConflictLevel.NONE
