"""Test time-based rules engine."""

from datetime import datetime, timedelta
from arrow.extensions.rules import (
    RuleEngine, FixedTimeRule, TimeIntervalRule, RecurringTimeRule,
    BusinessHoursRule, TimeDeltaRule, CompositeRule, PriorityResolver,
    RuleConflictManager
)


def test_basic_rules():
    """Test basic rule functionality."""
    print("Testing basic rules...")
    
    # Create rules engine
    engine = RuleEngine()
    
    # Test FixedTimeRule
    fixed_time = datetime(2023, 1, 1, 12, 0, 0)
    fixed_rule = FixedTimeRule("NewYear", fixed_time, tolerance=timedelta(minutes=30))
    engine.add_rule(fixed_rule)
    
    # Test TimeIntervalRule
    start_time = datetime(2023, 1, 1, 0, 0, 0)
    end_time = datetime(2023, 1, 1, 23, 59, 59)
    interval_rule = TimeIntervalRule("NewYearDay", start_time, end_time)
    engine.add_rule(interval_rule)
    
    # Test RecurringTimeRule
    recurring_rule = RecurringTimeRule("Weekend", {"weekday": [5, 6]})  # Saturday and Sunday
    engine.add_rule(recurring_rule)
    
    # Test BusinessHoursRule
    business_rule = BusinessHoursRule("WorkHours")
    engine.add_rule(business_rule)
    
    # Test evaluation
    test_time = datetime(2023, 1, 1, 12, 15, 0)
    matching_rules = engine.evaluate(test_time)
    print(f"Matching rules for {test_time}: {[rule.name for rule in matching_rules]}")
    
    test_time = datetime(2023, 1, 1, 18, 0, 0)
    matching_rules = engine.evaluate(test_time)
    print(f"Matching rules for {test_time}: {[rule.name for rule in matching_rules]}")
    
    print()


def test_composite_rules():
    """Test composite rules."""
    print("Testing composite rules...")
    
    # Create rules
    holiday_rule = TimeIntervalRule(
        "Holiday",
        datetime(2023, 12, 25, 0, 0, 0),
        datetime(2023, 12, 25, 23, 59, 59)
    )
    
    business_rule = BusinessHoursRule("BusinessHours")
    
    # Create composite rule: NOT (Holiday AND BusinessHours)
    composite_rule = CompositeRule(
        "NotHolidayBusiness",
        "NOT",
        [CompositeRule("HolidayAndBusiness", "AND", [holiday_rule, business_rule])]
    )
    
    engine = RuleEngine()
    engine.add_rule(composite_rule)
    
    # Test on holiday during business hours
    test_time = datetime(2023, 12, 25, 10, 0, 0)
    matching_rules = engine.evaluate(test_time)
    print(f"Matching rules for holiday business hours: {[rule.name for rule in matching_rules]}")
    
    # Test on regular day during business hours
    test_time = datetime(2023, 12, 26, 10, 0, 0)
    matching_rules = engine.evaluate(test_time)
    print(f"Matching rules for regular business hours: {[rule.name for rule in matching_rules]}")
    
    print()


def test_conflict_resolution():
    """Test conflict resolution."""
    print("Testing conflict resolution...")
    
    # Create conflicting rules with different priorities
    rule1 = FixedTimeRule("LowPriority", datetime(2023, 1, 1, 12, 0, 0), priority=1)
    rule2 = FixedTimeRule("HighPriority", datetime(2023, 1, 1, 12, 0, 0), priority=10)
    
    engine = RuleEngine()
    engine.add_rule(rule1)
    engine.add_rule(rule2)
    
    # Resolve conflicts
    test_time = datetime(2023, 1, 1, 12, 0, 0)
    resolved_rule = engine.resolve_conflicts(test_time)
    print(f"Resolved rule: {resolved_rule}")
    
    # Use custom resolver
    resolver = PriorityResolver()
    conflict_manager = RuleConflictManager(resolver)
    resolved_rule2 = conflict_manager.resolve_conflicts(engine.evaluate(test_time), test_time)
    print(f"Resolved with custom resolver: {resolved_rule2}")
    
    print()


if __name__ == "__main__":
    test_basic_rules()
    test_composite_rules()
    test_conflict_resolution()
    print("All tests completed!")
