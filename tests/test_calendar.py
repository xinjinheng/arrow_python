"""
Tests for calendar event management and conflict detection functionality.
"""

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo

from datetime import timedelta
import pytest
from arrow import Calendar, Event, ConflictDetector, RepeatRuleFrequency, ConflictLevel, Arrow


class TestEvent:
    def test_event_init(self):
        start = Arrow(2023, 1, 1, 10, 0, 0, tzinfo="Asia/Shanghai")
        end = Arrow(2023, 1, 1, 11, 0, 0, tzinfo="Asia/Shanghai")
        event = Event(title="Test Event", start=start, end=end, description="Test Description", participants=["user1", "user2"])
        
        assert event.title == "Test Event"
        assert event.start == start
        assert event.end == end
        assert event.description == "Test Description"
        assert event.participants == ["user1", "user2"]
        assert event.event_id is not None
    
    def test_event_duration(self):
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(title="Test Event", start=start, end=end)
        
        assert event.duration() == timedelta(hours=1)
    
    def test_event_occurs_at(self):
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(title="Test Event", start=start, end=end)
        
        assert event.occurs_at(start)
        assert event.occurs_at(Arrow(2023, 1, 1, 10, 30, 0))
        assert not event.occurs_at(end)
        assert not event.occurs_at(Arrow(2023, 1, 1, 9, 0, 0))
    
    def test_event_timezone_conversion(self):
        start = Arrow(2023, 1, 1, 10, 0, 0, tzinfo="Asia/Shanghai")
        end = Arrow(2023, 1, 1, 11, 0, 0, tzinfo="Asia/Shanghai")
        event = Event(title="Test Event", start=start, end=end)
        
        # Convert to UTC
        converted_event = event.convert_timezone("UTC")
        assert converted_event.start.hour == 2  # Shanghai is UTC+8 at this time
        assert converted_event.end.hour == 3
        
        # Convert back to Shanghai
        converted_back = converted_event.convert_timezone("Asia/Shanghai")
        assert converted_back.start.hour == 10
        assert converted_back.end.hour == 11
    
    def test_event_ical_conversion(self):
        start = Arrow(2023, 1, 1, 10, 0, 0, tzinfo="Asia/Shanghai")
        end = Arrow(2023, 1, 1, 11, 0, 0, tzinfo="Asia/Shanghai")
        event = Event(title="Test Event", start=start, end=end, description="Test Description")
        
        ical = event.to_ical()
        assert "BEGIN:VEVENT" in ical
        assert f"SUMMARY:{event.title}" in ical
        assert f"DTSTART:{start.format('YYYYMMDDTHHmmssZ')}" in ical
        assert f"DTEND:{end.format('YYYYMMDDTHHmmssZ')}" in ical
        assert f"DESCRIPTION:{event.description}" in ical
        assert "END:VEVENT" in ical
        
        # Test from_ical
        parsed_event = Event.from_ical(ical)
        assert parsed_event.title == event.title
        assert parsed_event.start == event.start
        assert parsed_event.end == event.end
        assert parsed_event.description == event.description


class TestRecurringEvents:
    def test_daily_recurrence(self):
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(
            title="Daily Meeting",
            start=start,
            end=end,
            repeat_rule={"freq": RepeatRuleFrequency.DAILY, "interval": 1}
        )
        
        recurrences = list(event.generate_recurrences(count=3))
        assert len(recurrences) == 3
        assert recurrences[0].start == start
        assert recurrences[1].start == start.shift(days=1)
        assert recurrences[2].start == start.shift(days=2)
    
    def test_weekly_recurrence(self):
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(
            title="Weekly Meeting",
            start=start,
            end=end,
            repeat_rule={"freq": RepeatRuleFrequency.WEEKLY, "interval": 1}
        )
        
        recurrences = list(event.generate_recurrences(count=3))
        assert len(recurrences) == 3
        assert recurrences[0].start == start
        assert recurrences[1].start == start.shift(weeks=1)
        assert recurrences[2].start == start.shift(weeks=2)
    
    def test_monthly_recurrence(self):
        start = Arrow(2023, 1, 5, 10, 0, 0)
        end = Arrow(2023, 1, 5, 11, 0, 0)
        event = Event(
            title="Monthly Meeting",
            start=start,
            end=end,
            repeat_rule={"freq": RepeatRuleFrequency.MONTHLY, "interval": 1}
        )
        
        recurrences = list(event.generate_recurrences(count=3))
        assert len(recurrences) == 3
        assert recurrences[0].start == start
        assert recurrences[1].start == start.shift(months=1)
        assert recurrences[2].start == start.shift(months=2)


class TestCalendar:
    def test_calendar_init(self):
        calendar = Calendar()
        assert calendar.events == []
        
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(title="Test Event", start=start, end=end)
        calendar = Calendar(events=[event])
        assert len(calendar.events) == 1
        assert calendar.events[0] == event
    
    def test_add_remove_event(self):
        calendar = Calendar()
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(title="Test Event", start=start, end=end)
        
        calendar.add_event(event)
        assert len(calendar.events) == 1
        
        calendar.remove_event(event.event_id)
        assert len(calendar.events) == 0
    
    def test_query_events_by_time_range(self):
        calendar = Calendar()
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1)
        
        start2 = Arrow(2023, 1, 2, 10, 0, 0)
        end2 = Arrow(2023, 1, 2, 11, 0, 0)
        event2 = Event(title="Event 2", start=start2, end=end2)
        
        calendar.add_event(event1)
        calendar.add_event(event2)
        
        # Query events between Jan 1 and Jan 2
        results = calendar.query_events(
            start=Arrow(2023, 1, 1, 0, 0, 0),
            end=Arrow(2023, 1, 2, 0, 0, 0)
        )
        assert len(results) == 1
        assert results[0].title == "Event 1"
    
    def test_query_events_by_participant(self):
        calendar = Calendar()
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1, participants=["user1", "user2"])
        
        start2 = Arrow(2023, 1, 2, 10, 0, 0)
        end2 = Arrow(2023, 1, 2, 11, 0, 0)
        event2 = Event(title="Event 2", start=start2, end=end2, participants=["user2", "user3"])
        
        calendar.add_event(event1)
        calendar.add_event(event2)
        
        # Query events with user1
        results = calendar.query_events(participants=["user1"])
        assert len(results) == 1
        assert results[0].title == "Event 1"
        
        # Query events with user2
        results = calendar.query_events(participants=["user2"])
        assert len(results) == 2
    
    def test_calendar_ical_conversion(self):
        calendar = Calendar()
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event = Event(title="Test Event", start=start, end=end)
        calendar.add_event(event)
        
        ical = calendar.to_ical()
        assert "BEGIN:VCALENDAR" in ical
        assert "VERSION:2.0" in ical
        assert "PRODID:-//Arrow//EN" in ical
        assert "BEGIN:VEVENT" in ical
        assert "END:VEVENT" in ical
        assert "END:VCALENDAR" in ical
        
        # Test from_ical
        parsed_calendar = Calendar.from_ical(ical)
        assert len(parsed_calendar.events) == 1
        assert parsed_calendar.events[0].title == event.title


class TestConflictDetector:
    def test_full_conflict(self):
        detector = ConflictDetector()
        
        start = Arrow(2023, 1, 1, 10, 0, 0)
        end = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start, end=end, participants=["user1"])
        event2 = Event(title="Event 2", start=start, end=end, participants=["user1"])
        
        conflicts = detector.detect_conflicts([event1, event2])
        assert len(conflicts) == 1
        assert conflicts[0]["level"] == ConflictLevel.FULL
    
    def test_partial_conflict(self):
        detector = ConflictDetector()
        
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1, participants=["user1"])
        
        start2 = Arrow(2023, 1, 1, 10, 30, 0)
        end2 = Arrow(2023, 1, 1, 11, 30, 0)
        event2 = Event(title="Event 2", start=start2, end=end2, participants=["user1"])
        
        conflicts = detector.detect_conflicts([event1, event2])
        assert len(conflicts) == 1
        assert conflicts[0]["level"] == ConflictLevel.PARTIAL
    
    def test_adjacent_conflict(self):
        detector = ConflictDetector(adjacent_threshold=timedelta(minutes=15))
        
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1, participants=["user1"])
        
        start2 = Arrow(2023, 1, 1, 11, 10, 0)
        end2 = Arrow(2023, 1, 1, 12, 0, 0)
        event2 = Event(title="Event 2", start=start2, end=end2, participants=["user1"])
        
        conflicts = detector.detect_conflicts([event1, event2])
        assert len(conflicts) == 1
        assert conflicts[0]["level"] == ConflictLevel.ADJACENT
    
    def test_no_conflict(self):
        detector = ConflictDetector()
        
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1, participants=["user1"])
        
        start2 = Arrow(2023, 1, 1, 12, 0, 0)
        end2 = Arrow(2023, 1, 1, 13, 0, 0)
        event2 = Event(title="Event 2", start=start2, end=end2, participants=["user1"])
        
        conflicts = detector.detect_conflicts([event1, event2])
        assert len(conflicts) == 0
    
    def test_conflict_detection_by_participant(self):
        detector = ConflictDetector()
        
        start1 = Arrow(2023, 1, 1, 10, 0, 0)
        end1 = Arrow(2023, 1, 1, 11, 0, 0)
        event1 = Event(title="Event 1", start=start1, end=end1, participants=["user1"])
        
        start2 = Arrow(2023, 1, 1, 10, 0, 0)
        end2 = Arrow(2023, 1, 1, 11, 0, 0)
        event2 = Event(title="Event 2", start=start2, end=end2, participants=["user2"])
        
        # No conflict for user1
        conflicts = detector.detect_conflicts([event1, event2], participant="user1")
        assert len(conflicts) == 0
        
        # No conflict for user2
        conflicts = detector.detect_conflicts([event1, event2], participant="user2")
        assert len(conflicts) == 0


if __name__ == "__main__":
    pytest.main([__file__])