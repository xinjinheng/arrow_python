"""
Simple test script to verify the calendar module is working correctly.
"""

import sys
from datetime import timedelta
from arrow import Calendar, Event, RepeatRuleFrequency, Arrow


print("Testing Calendar Module...")

# Test 1: Create a simple event
start = Arrow(2023, 1, 1, 10, 0, 0, tzinfo="Asia/Shanghai")
end = Arrow(2023, 1, 1, 11, 0, 0, tzinfo="Asia/Shanghai")
event = Event(title="Team Meeting", start=start, end=end, description="Weekly team meeting", participants=["Alice", "Bob", "Charlie"])
print(f"Test 1 - Created event: {event}")

# Test 2: Create a calendar and add event
calendar = Calendar()
calendar.add_event(event)
print(f"Test 2 - Calendar with {len(calendar.events)} event")

# Test 3: Create a recurring event
recurring_event = Event(
    title="Daily Standup",
    start=Arrow(2023, 1, 1, 9, 0, 0),
    end=Arrow(2023, 1, 1, 9, 15, 0),
    repeat_rule={"freq": RepeatRuleFrequency.DAILY, "interval": 1}
)
calendar.add_event(recurring_event)
print(f"Test 3 - Added recurring event: {recurring_event}")

# Test 4: Query events
results = calendar.query_events(start=Arrow(2023, 1, 1, 0, 0, 0), end=Arrow(2023, 1, 1, 12, 0, 0))
print(f"Test 4 - Found {len(results)} events on 2023-01-01")
for event in results:
    print(f"  - {event}")

# Test 5: Generate recurrences
recurrences = list(recurring_event.generate_recurrences(count=3))
print(f"Test 5 - Generated {len(recurrences)} recurrences for daily standup:")
for i, rec in enumerate(recurrences):
    print(f"  {i+1}. {rec}")

# Test 6: Timezone conversion
converted_event = event.convert_timezone("UTC")
print(f"Test 6 - Original event time: {event.start.format('YYYY-MM-DD HH:mm ZZ')}")
print(f"  Converted to UTC: {converted_event.start.format('YYYY-MM-DD HH:mm ZZ')}")

# Test 7: iCalendar conversion
ical = calendar.to_ical()
print(f"Test 7 - Generated iCalendar with {ical.count('BEGIN:VEVENT')} events")

print("\nAll tests completed successfully!")
