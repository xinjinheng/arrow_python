"""Base module for time-based rules engine."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union


class Rule(ABC):
    """Abstract base class for all rules."""
    
    def __init__(self, name: str, priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        self.name = name
        self.priority = priority
        self.effective_from = effective_from
        self.effective_to = effective_to
    
    @abstractmethod
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the rule matches the given datetime and context.
        
        Args:
            dt: Datetime to check
            context: Additional context information
            
        Returns:
            True if the rule matches, False otherwise
        """
        pass
    
    def is_effective(self, dt: datetime) -> bool:
        """Check if the rule is effective at the given datetime.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if the rule is effective, False otherwise
        """
        effective = True
        if self.effective_from and dt < self.effective_from:
            effective = False
        if self.effective_to and dt > self.effective_to:
            effective = False
        return effective
    
    def __str__(self) -> str:
        return f"Rule(name={self.name}, priority={self.priority})"
    
    def __repr__(self) -> str:
        return self.__str__()


class TimeRule(Rule):
    """Base class for time-based rules."""
    
    def __init__(self, name: str, priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)


class CompositeRule(Rule):
    """Composite rule that combines multiple rules with logical operators."""
    
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    
    def __init__(self, name: str, operator: str, rules: List[Rule], priority: int = 0, effective_from: Optional[datetime] = None, effective_to: Optional[datetime] = None):
        super().__init__(name, priority, effective_from, effective_to)
        self.operator = operator.upper()
        self.rules = rules
        
        if self.operator not in [self.AND, self.OR, self.NOT]:
            raise ValueError(f"Invalid operator: {operator}")
        
        if self.operator == self.NOT and len(rules) != 1:
            raise ValueError("NOT operator can only have one operand")
    
    def matches(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if the composite rule matches.
        
        Args:
            dt: Datetime to check
            context: Additional context information
            
        Returns:
            True if the composite rule matches, False otherwise
        """
        if not self.is_effective(dt):
            return False
        
        results = [rule.matches(dt, context) for rule in self.rules]
        
        if self.operator == self.AND:
            return all(results)
        elif self.operator == self.OR:
            return any(results)
        elif self.operator == self.NOT:
            return not results[0]
        
        return False


class RuleEngine:
    """Engine to evaluate rules and resolve conflicts."""
    
    def __init__(self):
        self.rules: List[Rule] = []
    
    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the engine.
        
        Args:
            rule: Rule to add
        """
        self.rules.append(rule)
    
    def remove_rule(self, rule_name: str) -> None:
        """Remove a rule from the engine by name.
        
        Args:
            rule_name: Name of rule to remove
        """
        self.rules = [rule for rule in self.rules if rule.name != rule_name]
    
    def evaluate(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> List[Rule]:
        """Evaluate all rules and return matching rules.
        
        Args:
            dt: Datetime to evaluate
            context: Additional context information
            
        Returns:
            List of matching rules, sorted by priority (descending)
        """
        matching_rules = []
        
        for rule in self.rules:
            if rule.is_effective(dt) and rule.matches(dt, context):
                matching_rules.append(rule)
        
        # Sort by priority descending
        matching_rules.sort(key=lambda r: r.priority, reverse=True)
        return matching_rules
    
    def resolve_conflicts(self, dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve conflicts by returning the highest priority matching rule.
        
        Args:
            dt: Datetime to evaluate
            context: Additional context information
            
        Returns:
            Highest priority matching rule, or None if no match
        """
        matching_rules = self.evaluate(dt, context)
        return matching_rules[0] if matching_rules else None
    
    def get_rules(self) -> List[Rule]:
        """Get all rules in the engine.
        
        Returns:
            List of all rules
        """
        return self.rules.copy()
