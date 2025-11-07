"""Conflict resolution module for time-based rules."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union
from .base import Rule


class ConflictResolver:
    """Base class for conflict resolvers."""
    
    def resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve conflicts between matching rules.
        
        Args:
            rules: List of matching rules
            dt: Datetime of evaluation
            context: Additional context information
            
        Returns:
            Resolved rule or None if no resolution
        """
        if not rules:
            return None
        
        return self._resolve(rules, dt, context)
    
    def _resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Internal resolve method to be implemented by subclasses."""
        pass


class PriorityResolver(ConflictResolver):
    """Resolver that selects the highest priority rule."""
    
    def _resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve by selecting highest priority rule."""
        if not rules:
            return None
        
        # Sort by priority descending and return first
        sorted_rules = sorted(rules, key=lambda r: r.priority, reverse=True)
        return sorted_rules[0]


class EffectiveTimeResolver(ConflictResolver):
    """Resolver that selects the rule with the most recent effective time."""
    
    def _resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve by selecting rule with most recent effective time."""
        if not rules:
            return None
        
        # Filter rules with effective_from set
        effective_rules = [r for r in rules if r.effective_from is not None]
        
        if not effective_rules:
            # Fall back to priority
            return PriorityResolver().resolve(rules, dt, context)
        
        # Sort by effective_from descending and return first
        sorted_rules = sorted(effective_rules, key=lambda r: r.effective_from, reverse=True)
        return sorted_rules[0]


class ContextBasedResolver(ConflictResolver):
    """Resolver that uses context information to resolve conflicts."""
    
    def __init__(self, context_key: str, weight_func: Optional[callable] = None):
        self.context_key = context_key
        self.weight_func = weight_func or (lambda value: value)
    
    def _resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve based on context value."""
        if not rules or not context or self.context_key not in context:
            # Fall back to priority
            return PriorityResolver().resolve(rules, dt, context)
        
        # Calculate weights for each rule based on context
        rule_weights = []
        for rule in rules:
            weight = self.weight_func(context[self.context_key])
            rule_weights.append((weight, rule))
        
        # Sort by weight descending and return first
        sorted_rules = sorted(rule_weights, key=lambda x: x[0], reverse=True)
        return sorted_rules[0][1]


class CompositeResolver(ConflictResolver):
    """Resolver that combines multiple resolvers in order."""
    
    def __init__(self, resolvers: List[ConflictResolver]):
        self.resolvers = resolvers
    
    def _resolve(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve using multiple resolvers in sequence."""
        if not rules:
            return None
        
        for resolver in self.resolvers:
            resolved = resolver.resolve(rules, dt, context)
            if resolved:
                return resolved
        
        return None


class RuleConflictManager:
    """Manager for handling rule conflicts."""
    
    def __init__(self, resolver: Optional[ConflictResolver] = None):
        self.resolver = resolver or PriorityResolver()
    
    def set_resolver(self, resolver: ConflictResolver) -> None:
        """Set the conflict resolver."""
        self.resolver = resolver
    
    def resolve_conflicts(self, rules: List[Rule], dt: datetime, context: Optional[Dict[str, Any]] = None) -> Optional[Rule]:
        """Resolve conflicts using the configured resolver."""
        return self.resolver.resolve(rules, dt, context)
    
    def get_resolver(self) -> ConflictResolver:
        """Get the current resolver."""
        return self.resolver
