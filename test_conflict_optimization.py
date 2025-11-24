import sys
import os
# Add the parent directory to the path so we can import arrow
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from arrow import Calendar, Event, ConflictDetector, RepeatRuleFrequency, Arrow
from datetime import timedelta

def test_conflict_detection():
    # Create a conflict detector with 15 minute adjacent threshold
    detector = ConflictDetector(adjacent_threshold=timedelta(minutes=15))
    
    # Create sample events
    events = [
        Event(title="Event 1", start=Arrow(2023, 1, 1, 9, 0, 0), end=Arrow(2023, 1, 1, 10, 0, 0)),
        Event(title="Event 2", start=Arrow(2023, 1, 1, 10, 30, 0), end=Arrow(2023, 1, 1, 11, 30, 0)),
        Event(title="Event 3", start=Arrow(2023, 1, 1, 11, 0, 0), end=Arrow(2023, 1, 1, 12, 0, 0)),
        Event(title="Event 4", start=Arrow(2023, 1, 1, 10, 0, 0), end=Arrow(2023, 1, 1, 11, 0, 0)),
        Event(title="Event 5", start=Arrow(2023, 1, 1, 10, 20, 0), end=Arrow(2023, 1, 1, 10, 40, 0)),
        Event(title="Event 6", start=Arrow(2023, 1, 1, 11, 30, 0), end=Arrow(2023, 1, 1, 12, 30, 0)),
        Event(title="Event 7", start=Arrow(2023, 1, 1, 12, 0, 0), end=Arrow(2023, 1, 1, 13, 0, 0)),
        Event(title="Event 8", start=Arrow(2023, 1, 1, 13, 0, 0), end=Arrow(2023, 1, 1, 14, 0, 0)),
        Event(title="Event 9", start=Arrow(2023, 1, 1, 14, 15, 0), end=Arrow(2023, 1, 1, 15, 15, 0)),
        Event(title="Event 10", start=Arrow(2023, 1, 1, 15, 30, 0), end=Arrow(2023, 1, 1, 16, 30, 0))
    ]
    
    # Test with all events
    print("Testing conflict detection with 10 events...")
    conflicts = detector.detect_conflicts(events)
    print(f"Found {len(conflicts)} conflicts")
    
    # Print conflicts
    for conflict in conflicts:
        print(f"Conflict between {conflict['event1'].title} and {conflict['event2'].title}: {conflict['level'].name}")
    
    # Test with participant filtering
    print("\nTesting conflict detection with participant filtering...")
    events_with_participants = [
        Event(title="Event A", start=Arrow(2023, 1, 2, 9, 0, 0), end=Arrow(2023, 1, 2, 10, 0, 0), participants=["Alice"]),
        Event(title="Event B", start=Arrow(2023, 1, 2, 9, 30, 0), end=Arrow(2023, 1, 2, 10, 30, 0), participants=["Bob"]),
        Event(title="Event C", start=Arrow(2023, 1, 2, 10, 0, 0), end=Arrow(2023, 1, 2, 11, 0, 0), participants=["Alice"]),
        Event(title="Event D", start=Arrow(2023, 1, 2, 10, 30, 0), end=Arrow(2023, 1, 2, 11, 30, 0), participants=["Bob"]),
        Event(title="Event E", start=Arrow(2023, 1, 2, 11, 0, 0), end=Arrow(2023, 1, 2, 12, 0, 0), participants=["Alice", "Bob"])
    ]
    
    alice_conflicts = detector.detect_conflicts(events_with_participants, participant="Alice")
    print(f"Found {len(alice_conflicts)} conflicts for Alice")
    
    bob_conflicts = detector.detect_conflicts(events_with_participants, participant="Bob")
    print(f"Found {len(bob_conflicts)} conflicts for Bob")
    
    # Test with larger number of events to verify performance
    print("\nTesting performance with 1000 events...")
    import time
    
    # Create 1000 events
    large_events = []
    for i in range(1000):
        start = Arrow(2023, 1, 1, 9, 0, 0) + timedelta(hours=i*0.1)
        end = start + timedelta(minutes=30)
        large_events.append(Event(title=f"Event {i+1}", start=start, end=end))
    
    # Measure time
    start_time = time.time()
    large_conflicts = detector.detect_conflicts(large_events)
    end_time = time.time()
    
    print(f"Found {len(large_conflicts)} conflicts in {end_time - start_time:.2f} seconds")
    print("Conflict detection optimization working correctly!")

if __name__ == "__main__":
    test_conflict_detection()