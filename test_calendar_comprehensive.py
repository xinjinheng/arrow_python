import arrow
from arrow.calendar import Event, Calendar, ConflictDetector, RepeatRuleFrequency, ConflictLevel

# Test 1: Basic event creation
def test_basic_event():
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

# Test 2: Recurring events
def test_recurring_events():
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
    
    # Monthly by weekday recurrence (2nd Tuesday)
    monthly_event = Event(
        title="Monthly Team Lunch",
        start=arrow.now().replace(day=1, hour=12, minute=0),
        end=start.shift(hours=1),
        repeat_rule={"freq": RepeatRuleFrequency.MONTHLY_BY_WEEKDAY, "interval": 1, "nth": 2, "weekday": 2}
    )
    print("\nMonthly team lunch recurrences (next 3):")
    for i, recurrence in enumerate(monthly_event.generate_recurrences(count=3)):
        print(f"  {i+1}. {recurrence}")
    print()

# Test 3: Timezone conversion
def test_timezone_conversion():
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

# Test 4: Calendar management
def test_calendar_management():
    print("=== Test 4: Calendar Management ===")
    calendar = Calendar()
    
    # Add events
    event1 = Event(
        title="Meeting with Alice",
        start=arrow.now().replace(hour=9, minute=0),
        end=arrow.now().replace(hour=10, minute=0),
        participants=["Alice"]
    )
    
    event2 = Event(
        title="Project Deadline",
        start=arrow.now().shift(days=1).replace(hour=17, minute=0),
        end=arrow.now().shift(days=1).replace(hour=18, minute=0),
        participants=["Bob", "Charlie"]
    )
    
    calendar.add_event(event1)
    calendar.add_event(event2)
    print(f"Calendar created with {len(calendar.events)} events")
    
    # Query events
    print("\nEvents involving Bob:")
    for event in calendar.query_events(participants=["Bob"]):
        print(f"  {event}")
    
    # Remove event
    calendar.remove_event(event1.event_id)
    print(f"\nAfter removing event1, calendar has {len(calendar.events)} events")
    print()

# Test 5: Conflict detection
def test_conflict_detection():
    print("=== Test 5: Conflict Detection ===")
    calendar = Calendar()
    detector = ConflictDetector()
    
    # Create conflicting events
    event1 = Event(
        title="Team Meeting",
        start=arrow.now().replace(hour=10, minute=0),
        end=arrow.now().replace(hour=11, minute=0),
        participants=["Alice", "Bob"]
    )
    
    event2 = Event(
        title="Client Call",
        start=arrow.now().replace(hour=10, minute=30),
        end=arrow.now().replace(hour=11, minute=30),
        participants=["Alice", "Charlie"]
    )
    
    event3 = Event(
        title="Coffee Break",
        start=arrow.now().replace(hour=11, minute=0),
        end=arrow.now().replace(hour=11, minute=15),
        participants=["Alice"]
    )
    
    calendar.add_event(event1)
    calendar.add_event(event2)
    calendar.add_event(event3)
    
    # Detect conflicts for Alice
    conflicts = detector.detect_conflicts(calendar.events, participant="Alice")
    print(f"Conflicts for Alice:")
    for conflict in conflicts:
        print(f"  {conflict['event1']} conflicts with {conflict['event2']} (level: {conflict['level'].name})")
    print()

# Test 6: iCalendar import/export
def test_ical_import_export():
    print("=== Test 6: iCalendar Import/Export ===")
    # Create an event
    event = Event(
        title="Birthday Party",
        start=arrow.now().shift(days=7).replace(hour=19, minute=0),
        end=arrow.now().shift(days=7).replace(hour=22, minute=0),
        description="John's birthday party",
        repeat_rule={"freq": RepeatRuleFrequency.YEARLY, "interval": 1}
    )
    
    # Export to iCalendar
    ical_str = event.to_ical()
    print(f"Exported iCalendar:\n{ical_str}\n")
    
    # Import from iCalendar
    imported_event = Event.from_ical(ical_str)
    print(f"Imported event: {imported_event}")
    print(f"Imported repeat rule: {imported_event.repeat_rule}")
    print()

if __name__ == "__main__":
    test_basic_event()
    test_recurring_events()
    test_timezone_conversion()
    test_calendar_management()
    test_conflict_detection()
    test_ical_import_export()
    print("All tests completed!")
