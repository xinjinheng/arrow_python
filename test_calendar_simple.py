import sys
sys.path.insert(0, 'arrow')

import arrow
from calendar import Event, Calendar, ConflictDetector, RepeatRuleFrequency, ConflictLevel

# Test basic event creation
print("=== Test 1: Basic Event Creation ===")
start = arrow.now()
end = start.shift(hours=1)
event = Event(
    title="Team Meeting",
    start=start,
    end=end,
    description="Weekly team sync",
    participants=["Alice", "Bob", "Charlie"]
)
print(f"Created event: {event}")
print(f"Natural language: {event.to_natural_language()}")
print(f"Duration: {event.duration()}")
print()

# Test recurring events
print("=== Test 2: Recurring Events ===")
start = arrow.now().replace(hour=10, minute=0)
end = start.shift(hours=1)

# Daily recurrence
daily_event = Event(
    title="Daily Standup",
    start=start,
    end=end,
    repeat_rule={"freq": RepeatRuleFrequency.DAILY, "interval": 1}
)
print("Daily standup recurrences (next 5):")
for i, recurrence in enumerate(daily_event.generate_recurrences(count=5)):
    print(f"  {i+1}. {recurrence}")
print()

# Test timezone conversion
print("=== Test 3: Timezone Conversion ===")
# Create event in UTC
event = Event(
    title="Global Conference",
    start=arrow.utcnow().replace(hour=12, minute=0),
    end=arrow.utcnow().replace(hour=14, minute=0)
)
print(f"Original event (UTC): {event}")

# Convert to different timezones
print(f"In New York: {event.convert_timezone('America/New_York')}")
print(f"In London: {event.convert_timezone('Europe/London')}")
print(f"In Tokyo: {event.convert_timezone('Asia/Tokyo')}")
print()

print("All tests completed!")
