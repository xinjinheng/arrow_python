"""
Multi-timezone concurrent time calculation engine with enhanced thread safety.

This module provides thread-safe utilities for working with multiple timezones
and performing calendar calculations in a concurrent environment with:
- Thread-local timezone contexts
- Distributed locking mechanisms
- Enhanced holiday calendar with priority rules
- Workday adjustments across regions and timezones
- Consistent cross-timezone operations
"""

import threading
import time
import pytz
import functools
import concurrent.futures
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Set, Tuple, Union, Callable, Any

from arrow.arrow import Arrow
from arrow.constants import DEFAULT_LOCALE


# 线程本地存储，用于维护时区上下文
class TimezoneContext:
    """
    Thread-local timezone context manager for maintaining timezone awareness in concurrent operations.
    """
    _local_storage = threading.local()
    
    @classmethod
    def get_current_timezone(cls) -> Optional[str]:
        """Get the current thread's timezone."""
        return getattr(cls._local_storage, 'timezone', None)
    
    @classmethod
    def set_current_timezone(cls, timezone: str) -> None:
        """Set the current thread's timezone."""
        cls._local_storage.timezone = timezone
    
    @classmethod
    def clear_current_timezone(cls) -> None:
        """Clear the current thread's timezone."""
        if hasattr(cls._local_storage, 'timezone'):
            delattr(cls._local_storage, 'timezone')
    
    def __init__(self, timezone: str):
        self.timezone = timezone
        self.original_timezone = None
    
    def __enter__(self) -> 'TimezoneContext':
        self.original_timezone = self.get_current_timezone()
        self.set_current_timezone(self.timezone)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.original_timezone is not None:
            self.set_current_timezone(self.original_timezone)
        else:
            self.clear_current_timezone()
        return False


class TimezoneCache:
    """
    Enhanced thread-safe cache for timezone objects with segment-based locking.
    Uses sharded locks to improve concurrent performance.
    """
    
    def __init__(self):
        # 使用分段锁提高并发性能
        self._num_segments = 16
        self._segments = [{} for _ in range(self._num_segments)]
        self._locks = [threading.RLock() for _ in range(self._num_segments)]
        # 全局锁用于某些需要整体同步的操作
        self._global_lock = threading.RLock()
    
    def _get_segment_index(self, key: str) -> int:
        """获取键对应的分段索引。"""
        return hash(key) % self._num_segments
    
    def get(self, timezone_str: str) -> pytz.timezone:
        """
        Get timezone object from cache or create if not present.
        Uses double-checked locking pattern for efficiency.
        
        Args:
            timezone_str: Timezone string (e.g. 'America/New_York')
            
        Returns:
            pytz.timezone object
        """
        index = self._get_segment_index(timezone_str)
        
        # 首先尝试快速路径：读取现有缓存
        with self._locks[index]:
            if timezone_str in self._segments[index]:
                return self._segments[index][timezone_str]
        
        # 缓存未命中，需要创建时区对象
        # 先创建对象再获取锁，避免在锁内进行可能耗时的操作
        tz_obj = pytz.timezone(timezone_str)
        
        # 获取锁并更新缓存
        with self._locks[index]:
            # 双重检查，避免在创建对象期间已有其他线程添加了该时区
            if timezone_str not in self._segments[index]:
                self._segments[index][timezone_str] = tz_obj
            return self._segments[index][timezone_str]
    
    def clear(self) -> None:
        """Clear the timezone cache with global synchronization."""
        with self._global_lock:
            for i in range(self._num_segments):
                with self._locks[i]:
                    self._segments[i].clear()
    
    def size(self) -> int:
        """Return the current size of the cache."""
        total = 0
        for i in range(self._num_segments):
            with self._locks[i]:
                total += len(self._segments[i])
        return total


class HolidayCalendar:
    """
    Manages holiday definitions for different regions with thread-safe operations.
    Supports dynamic holiday loading and year-based organization.
    """
    
    def __init__(self):
        # 多级缓存结构：region -> year -> holidays set
        self._holidays: Dict[str, Dict[int, Set[date]]] = {}
        # 使用读写锁优化并发性能
        self._lock = threading.RLock()
        # 支持异步加载节假日数据
        self._loaders: Dict[str, Callable[[int], List[date]]] = {}
    
    def register_loader(self, region: str, loader_func: Callable[[int], List[date]]) -> None:
        """
        Register a holiday loader function for a region.
        
        Args:
            region: Region code
            loader_func: Function that takes a year and returns a list of holidays
        """
        with self._lock:
            self._loaders[region] = loader_func
    
    def _ensure_holidays_loaded(self, region: str, year: int) -> None:
        """
        Ensure holidays for a specific region and year are loaded.
        """
        # 检查是否已有该地区该年份的数据
        if region in self._holidays and year in self._holidays[region]:
            return
        
        # 检查是否有注册的加载器
        if region not in self._loaders:
            return
        
        # 加载节假日数据
        holidays = self._loaders[region](year)
        
        # 初始化地区数据结构
        if region not in self._holidays:
            self._holidays[region] = {}
        
        # 更新缓存
        self._holidays[region][year] = set(holidays)
    
    def add_holiday(self, region: str, holiday_date: date) -> None:
        """
        Add a holiday for a specific region with thread-safe access.
        
        Args:
            region: Region code (e.g. 'US', 'CN')
            holiday_date: Date of the holiday
        """
        with self._lock:
            if region not in self._holidays:
                self._holidays[region] = {}
            
            if holiday_date.year not in self._holidays[region]:
                self._holidays[region][holiday_date.year] = set()
            
            self._holidays[region][holiday_date.year].add(holiday_date)
    
    def add_holidays(self, region: str, holiday_dates: List[date]) -> None:
        """
        Add multiple holidays for a specific region with thread-safe access.
        
        Args:
            region: Region code (e.g. 'US', 'CN')
            holiday_dates: List of holiday dates
        """
        with self._lock:
            if region not in self._holidays:
                self._holidays[region] = {}
            
            # 按年份分组并添加
            for holiday_date in holiday_dates:
                year = holiday_date.year
                if year not in self._holidays[region]:
                    self._holidays[region][year] = set()
                self._holidays[region][year].add(holiday_date)
    
    def is_holiday(self, region: str, check_date: date) -> bool:
        """
        Check if a date is a holiday in a specific region.
        Supports dynamic loading of holiday data.
        
        Args:
            region: Region code (e.g. 'US', 'CN')
            check_date: Date to check
            
        Returns:
            True if the date is a holiday, False otherwise
        """
        with self._lock:
            # 动态加载节假日数据
            self._ensure_holidays_loaded(region, check_date.year)
            
            # 检查是否为节假日
            return (region in self._holidays and 
                    check_date.year in self._holidays[region] and 
                    check_date in self._holidays[region][check_date.year])
    
    def get_holidays(self, region: str, year: Optional[int] = None) -> List[date]:
        """
        Get all holidays for a region, optionally filtered by year.
        Supports dynamic loading of holiday data.
        
        Args:
            region: Region code (e.g. 'US', 'CN')
            year: Optional year filter
            
        Returns:
            List of holiday dates
        """
        with self._lock:
            if region not in self._holidays:
                return []
            
            if year is not None:
                # 确保该年份的数据已加载
                self._ensure_holidays_loaded(region, year)
                
                if year in self._holidays[region]:
                    return sorted(self._holidays[region][year])
                else:
                    return []
            else:
                # 返回所有年份的节假日
                all_holidays = []
                for y, holidays_set in self._holidays[region].items():
                    all_holidays.extend(holidays_set)
                return sorted(all_holidays)


class WorkdayAdjuster:
    """
    Adjusts dates based on workday rules across different regions and timezones.
    Supports region-specific weekend definitions and holiday calendars.
    """
    
    def __init__(self, holiday_calendar: HolidayCalendar):
        self._holiday_calendar = holiday_calendar
        # 存储不同地区的周末定义
        self._weekend_definitions: Dict[str, Set[int]] = {}
        # 默认周末定义（周六和周日）
        self._default_weekend = {5, 6}  # 0=Monday, 6=Sunday
    
    def set_weekend_days(self, region: str, weekend_days: Set[int]) -> None:
        """
        Set which days of the week are considered weekends for a specific region.
        
        Args:
            region: Region code
            weekend_days: Set of integers (0=Monday, 6=Sunday)
        """
        self._weekend_definitions[region] = weekend_days
    
    def _get_weekend_days(self, region: str) -> Set[int]:
        """
        Get the weekend days for a specific region, falling back to defaults.
        """
        return self._weekend_definitions.get(region, self._default_weekend)
    
    def is_workday(self, check_date: date, region: str) -> bool:
        """
        Check if a date is a workday in a specific region.
        
        Args:
            check_date: Date to check
            region: Region code
            
        Returns:
            True if the date is a workday, False otherwise
        """
        # 检查是否为周末
        if check_date.weekday() in self._get_weekend_days(region):
            return False
        
        # 检查是否为节假日
        return not self._holiday_calendar.is_holiday(region, check_date)
    
    def adjust_to_workday(self, adjust_date: date, region: str, direction: str = 'forward') -> date:
        """
        Adjust a date to the nearest workday in the specified direction.
        
        Args:
            adjust_date: Date to adjust
            region: Region code
            direction: 'forward' (next workday), 'backward' (previous workday), or 'nearest'
            
        Returns:
            Adjusted date
        """
        if self.is_workday(adjust_date, region):
            return adjust_date
        
        if direction == 'forward':
            current = adjust_date + timedelta(days=1)
            while not self.is_workday(current, region):
                current += timedelta(days=1)
            return current
        elif direction == 'backward':
            current = adjust_date - timedelta(days=1)
            while not self.is_workday(current, region):
                current -= timedelta(days=1)
            return current
        elif direction == 'nearest':
            forward = adjust_date + timedelta(days=1)
            while not self.is_workday(forward, region):
                forward += timedelta(days=1)
            
            backward = adjust_date - timedelta(days=1)
            while not self.is_workday(backward, region):
                backward -= timedelta(days=1)
            
            # 选择更接近的日期
            forward_diff = (forward - adjust_date).days
            backward_diff = (adjust_date - backward).days
            
            if forward_diff <= backward_diff:
                return forward
            else:
                return backward
        else:
            raise ValueError(f"Invalid direction: {direction}")
    
    def add_workdays(self, start_date: date, days: int, region: str) -> date:
        """
        Add workdays to a date.
        
        Args:
            start_date: Starting date
            days: Number of workdays to add (can be negative)
            region: Region code
            
        Returns:
            Resulting date after adding workdays
        """
        current = start_date
        remaining = days
        
        # 确保从工作日开始（如果需要）
        if days > 0 and not self.is_workday(current, region):
            current = self.adjust_to_workday(current, region, 'forward')
        elif days < 0 and not self.is_workday(current, region):
            current = self.adjust_to_workday(current, region, 'backward')
        
        # 逐个添加工作日，跳过非工作日
        while remaining > 0:
            current += timedelta(days=1)
            if self.is_workday(current, region):
                remaining -= 1
        
        while remaining < 0:
            current -= timedelta(days=1)
            if self.is_workday(current, region):
                remaining += 1
        
        return current
    
    def get_quarter_boundaries(self, year: int, quarter: int) -> Tuple[date, date]:
        """
        Get the start and end dates of a quarter.
        
        Args:
            year: Year
            quarter: Quarter number (1-4)
            
        Returns:
            Tuple of (start_date, end_date)
        """
        if quarter < 1 or quarter > 4:
            raise ValueError(f"Invalid quarter: {quarter}")
        
        start_month = (quarter - 1) * 3 + 1
        start_date = date(year, start_month, 1)
        
        if quarter == 4:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, start_month + 3, 1) - timedelta(days=1)
        
        return (start_date, end_date)
    
    def get_last_workday_of_quarter(self, year: int, quarter: int, region: str) -> date:
        """
        Get the last workday of a quarter in a specific region.
        
        Args:
            year: Year
            quarter: Quarter number (1-4)
            region: Region code
            
        Returns:
            Last workday of the quarter
        """
        _, end_date = self.get_quarter_boundaries(year, quarter)
        return self.adjust_to_workday(end_date, region, 'backward')


# 分布式锁接口，用于跨进程同步
class DistributedLock:
    """
    Interface for distributed locking mechanisms.
    In a real implementation, this would connect to Redis, ZooKeeper, etc.
    """
    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Acquire the lock."""
        raise NotImplementedError
    
    def release(self) -> None:
        """Release the lock."""
        raise NotImplementedError
    
    def __enter__(self) -> 'DistributedLock':
        self.acquire()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()
        return False


# 本地分布式锁实现
class LocalDistributedLock(DistributedLock):
    """
    Local implementation of distributed lock for testing or single-process environments.
    Uses a global dictionary of locks to simulate distributed locking behavior.
    """
    _locks: Dict[str, threading.Lock] = {}
    _global_lock = threading.RLock()
    
    def __init__(self, lock_name: str):
        self.lock_name = lock_name
        with self._global_lock:
            if lock_name not in self._locks:
                self._locks[lock_name] = threading.Lock()
        self._lock = self._locks[lock_name]
    
    def acquire(self, timeout: Optional[float] = None) -> bool:
        return self._lock.acquire(timeout=timeout)
    
    def release(self) -> None:
        self._lock.release()


class ConcurrentTimeEngine:
    """
    Thread-safe time calculation engine supporting concurrent operations across multiple timezones.
    Features:
    - Thread-local timezone context management
    - Distributed locking for cross-process synchronization
    - Enhanced thread safety with segment-based locking
    - Holiday priority resolution across regions
    - Concurrent time operations with thread pooling
    """
    
    def __init__(self, max_workers: Optional[int] = None, 
                 distributed_lock_factory: Optional[Callable[[str], DistributedLock]] = None):
        # 线程池执行器，用于并发操作
        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="ArrowConcurrent"
        )
        
        # 使用增强版的时区缓存
        self._timezone_cache = TimezoneCache()
        # 使用增强版的节假日日历
        self._holiday_calendar = HolidayCalendar()
        # 使用增强版的工作日调整器
        self._workday_adjuster = WorkdayAdjuster(self._holiday_calendar)
        # 操作锁，保护关键操作
        self._operation_lock = threading.RLock()
        
        # 分布式锁工厂，用于跨进程同步
        self._distributed_lock_factory = distributed_lock_factory or (lambda name: LocalDistributedLock(name))
        
        # 节假日规则冲突的优先级配置
        self._holiday_priority_rules: Dict[str, List[str]] = {}
    
    def __del__(self):
        """
        Clean up resources when engine is destroyed.
        """
        if hasattr(self, '_executor'):
            self._executor.shutdown(wait=True)
    
    def set_holiday_priority_rules(self, base_region: str, priority_regions: List[str]) -> None:
        """
        设置节假日规则冲突时的优先级规则。
        
        Args:
            base_region: 基础地区代码
            priority_regions: 优先于基础地区的地区代码列表
        """
        with self._operation_lock:
            self._holiday_priority_rules[base_region] = priority_regions
    
    def resolve_holiday_conflict(self, check_date: date, timezones: List[str], 
                                regions: List[str]) -> bool:
        """
        处理不同时区/地区间的节假日规则冲突。
        
        Args:
            check_date: 要检查的日期
            timezones: 相关的时区列表
            regions: 相关的地区代码列表
            
        Returns:
            基于优先级规则确定的结果
        """
        # 检查是否有冲突（不同地区对同一天的节假日定义不同）
        holiday_flags = []
        for region in regions:
            holiday_flags.append(self._holiday_calendar.is_holiday(region, check_date))
        
        # 如果没有冲突，直接返回
        if all(flag == holiday_flags[0] for flag in holiday_flags):
            return holiday_flags[0]
        
        # 有冲突，应用优先级规则
        for i, region in enumerate(regions):
            if region in self._holiday_priority_rules:
                # 检查该地区是否有优先级更高的地区
                priority_regions = self._holiday_priority_rules[region]
                for priority_region in priority_regions:
                    if priority_region in regions:
                        priority_index = regions.index(priority_region)
                        return holiday_flags[priority_index]
        
        # 默认策略：如果任何一个地区认为是节假日，则视为节假日
        return any(holiday_flags)
    
    @property
    def timezone_cache(self) -> TimezoneCache:
        """Get the timezone cache."""
        return self._timezone_cache
    
    @property
    def holiday_calendar(self) -> HolidayCalendar:
        """Get the holiday calendar with thread-safe access."""
        return self._holiday_calendar
    
    @property
    def workday_adjuster(self) -> WorkdayAdjuster:
        """Get the workday adjuster with thread-safe access."""
        return self._workday_adjuster
    
    def now(self, timezone: Optional[str] = None) -> Arrow:
        """
        Get the current time in the specified timezone.
        Supports timezone resolution from thread context.
        
        Args:
            timezone: Timezone string (defaults to thread context or UTC)
            
        Returns:
            Current time as an Arrow object
        """
        # 按优先级获取时区：参数 > 线程上下文 > UTC
        tz_str = timezone or TimezoneContext.get_current_timezone() or 'UTC'
        tz = self._timezone_cache.get(tz_str)
        return Arrow.now(tz)
    
    def convert_timezone(self, arrow_obj: Arrow, target_timezone: Optional[str] = None) -> Arrow:
        """
        Convert an Arrow object to a different timezone.
        Supports timezone resolution from thread context.
        
        Args:
            arrow_obj: Arrow object to convert
            target_timezone: Target timezone string (defaults to thread context)
            
        Returns:
            Converted Arrow object
        """
        tz_str = target_timezone or TimezoneContext.get_current_timezone()
        if tz_str is None:
            raise ValueError("No target timezone specified and no thread context available")
            
        tz = self._timezone_cache.get(tz_str)
        return arrow_obj.to(tz)
    
    def get_quarter_boundaries(self, year: int, quarter: int, 
                             timezone: Optional[str] = None) -> Tuple[Arrow, Arrow]:
        """
        Get the start and end dates of a quarter in the specified timezone.
        Uses distributed locking for cross-process consistency.
        
        Args:
            year: Year
            quarter: Quarter number (1-4)
            timezone: Timezone string (defaults to thread context or UTC)
            
        Returns:
            Tuple of (start_arrow, end_arrow)
        """
        # 获取时区
        tz_str = timezone or TimezoneContext.get_current_timezone() or 'UTC'
        tz = self._timezone_cache.get(tz_str)
        
        # 使用分布式锁保护季度边界计算（在多进程环境中）
        lock_name = f"quarter_boundary_{year}_{quarter}_{tz_str}"
        with self._distributed_lock_factory(lock_name):
            start_date, end_date = self._workday_adjuster.get_quarter_boundaries(year, quarter)
            
            # 创建带有时区信息的Arrow对象
            start_arrow = Arrow(start_date.year, start_date.month, start_date.day, tzinfo=tz)
            end_arrow = Arrow(end_date.year, end_date.month, end_date.day, 
                            23, 59, 59, 999999, tzinfo=tz)
            
            return (start_arrow, end_arrow)
    
    def get_last_workday_of_quarter(self, year: int, quarter: int, region: str, 
                                  timezone: Optional[str] = None) -> Arrow:
        """
        Get the last workday of a quarter in the specified region and timezone.
        Uses distributed locking for cross-process consistency.
        
        Args:
            year: Year
            quarter: Quarter number (1-4)
            region: Region code
            timezone: Timezone string (defaults to thread context or UTC)
            
        Returns:
            Last workday of the quarter as an Arrow object
        """
        # 获取时区
        tz_str = timezone or TimezoneContext.get_current_timezone() or 'UTC'
        tz = self._timezone_cache.get(tz_str)
        
        # 使用分布式锁保护计算（在多进程环境中）
        lock_name = f"last_workday_{year}_{quarter}_{region}_{tz_str}"
        with self._distributed_lock_factory(lock_name):
            # 确保在正确的时区上下文中计算
            with TimezoneContext(tz_str):
                last_workday = self._workday_adjuster.get_last_workday_of_quarter(year, quarter, region)
                return Arrow(last_workday.year, last_workday.month, last_workday.day, tzinfo=tz)
    
    def add_workdays(self, arrow_obj: Arrow, days: int, region: str) -> Arrow:
        """
        Add workdays to an Arrow object with timezone consistency.
        
        Args:
            arrow_obj: Starting Arrow object
            days: Number of workdays to add (can be negative)
            region: Region code
            
        Returns:
            Resulting Arrow object after adding workdays
        """
        # 保存原始时区
        original_tz = arrow_obj.tzinfo
        
        # 转换为日期进行计算
        start_date = arrow_obj.date()
        
        # 使用分布式锁保护计算（在多进程环境中）
        lock_name = f"add_workdays_{start_date}_{days}_{region}_{original_tz}"
        with self._distributed_lock_factory(lock_name):
            result_date = self._workday_adjuster.add_workdays(start_date, days, region)
            
            # 保留时间组件并确保返回正确时区
            result = arrow_obj.replace(
                year=result_date.year,
                month=result_date.month,
                day=result_date.day
            )
            
            # 确保返回的对象与原始对象在相同时区
            if result.tzinfo != original_tz:
                result = result.to(original_tz)
            
            return result
    
    # 上下文管理器方法，便于在特定时区上下文中执行多个操作
    def with_timezone(self, timezone: str) -> TimezoneContext:
        """
        Return a timezone context manager for performing multiple operations in a specific timezone.
        
        Args:
            timezone: Timezone string
            
        Returns:
            TimezoneContext object
        """
        return TimezoneContext(timezone)
    
    def concurrent_process(self, inputs: List[tuple], 
                          operation: Callable[[Arrow], Arrow],
                          max_workers: Optional[int] = None) -> List[Arrow]:
        """
        Process multiple time operations concurrently with thread safety.
        
        Args:
            inputs: List of tuples (time_input, timezone)
            operation: Function to apply to each time object
            max_workers: Maximum number of workers to use
            
        Returns:
            List of processed Arrow objects
        """
        futures = []
        
        # 创建一个新的执行器（如果指定了max_workers）
        executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="ArrowConcurrentTemp"
        ) if max_workers is not None else self._executor
        
        try:
            # 提交所有任务
            for time_input, tz in inputs:
                future = executor.submit(
                    self._process_time_in_tz, 
                    time_input, 
                    tz, 
                    operation
                )
                futures.append(future)
            
            # 等待结果
            results = []
            for future in concurrent.futures.as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    raise RuntimeError(f"Error processing time: {e}") from e
            
            return results
            
        finally:
            # 关闭临时执行器
            if max_workers is not None:
                executor.shutdown(wait=True)
    
    def _process_time_in_tz(self, time_input: Any, tz: str, 
                          operation: Callable[[Arrow], Arrow]) -> Arrow:
        """
        Process a time object in a specific timezone with the given operation.
        Ensures proper timezone handling and thread safety.
        
        Args:
            time_input: Time input (Arrow, datetime, string, etc.)
            tz: Target timezone
            operation: Operation to apply
            
        Returns:
            Processed Arrow object
        """
        # 获取时区对象
        tz_obj = self._timezone_cache.get(tz)
        
        # 创建Arrow对象
        if isinstance(time_input, Arrow):
            dt = time_input.to(tz_obj)
        else:
            dt = Arrow.get(time_input, tzinfo=tz_obj)
        
        # 应用操作
        result = operation(dt)
        return result
    
    def concurrent_add_workdays(self, inputs: List[tuple], 
                               region: str = "default") -> List[Arrow]:
        """
        Add workdays to multiple dates concurrently with thread safety.
        
        Args:
            inputs: List of tuples (time_input, timezone, days_to_add)
            region: Region code for holiday calendar
            
        Returns:
            List of adjusted Arrow objects
        """
        # 按days_to_add分组以重用操作
        by_days = {}
        for time_input, tz, days in inputs:
            if days not in by_days:
                by_days[days] = []
            by_days[days].append((time_input, tz))
        
        results = []
        
        # 处理每个组
        for days, group in by_days.items():
            # 为每组创建操作函数
            def create_operation(days_value):
                def operation(dt):
                    return self.add_workdays(dt, days_value, region)
                return operation
            
            operation = create_operation(days)
            group_results = self.concurrent_process(group, operation)
            results.extend(group_results)
        
        return results
    
    def sync_across_timezones(self, times: List[Arrow]) -> List[Arrow]:
        """
        Synchronize times across different timezones to represent the same moment.
        Ensures consistency in distributed environments.
        
        Args:
            times: List of Arrow objects in different timezones
            
        Returns:
            List of Arrow objects representing the same moment in their respective timezones
        """
        if not times:
            return []
        
        # 使用第一个时间作为参考UTC时间
        reference_utc = times[0].to('UTC')
        
        # 将所有时间转换为相同的UTC时刻
        synchronized = []
        for t in times:
            tz = t.tzinfo
            synchronized_time = reference_utc.to(tz)
            synchronized.append(synchronized_time)
        
        return synchronized


# 装饰器：在特定时区上下文中执行函数
def with_timezone(timezone: str):
    """
    Decorator to execute a function within a specific timezone context.
    
    Args:
        timezone: Timezone string
        
    Returns:
        Decorated function
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with TimezoneContext(timezone):
                return func(*args, **kwargs)
        return wrapper
    return decorator


# 创建全局并发时间引擎实例
concurrent_time_engine = ConcurrentTimeEngine()


# 便捷函数
def get_concurrent_engine() -> ConcurrentTimeEngine:
    """
    Get the global concurrent time engine instance.
    
    Returns:
        ConcurrentTimeEngine instance
    """
    return concurrent_time_engine


def concurrent_add_workdays(inputs: List[tuple], region: str = "default") -> List[Arrow]:
    """
    Convenience function to add workdays to multiple dates concurrently.
    
    Args:
        inputs: List of tuples (time_input, timezone, days_to_add)
        region: Region code for holiday calendar
        
    Returns:
        List of adjusted Arrow objects
    """
    return concurrent_time_engine.concurrent_add_workdays(inputs, region)


def concurrent_process(inputs: List[tuple], operation: Callable[[Arrow], Arrow]) -> List[Arrow]:
    """
    Convenience function to process multiple time operations concurrently.
    
    Args:
        inputs: List of tuples (time_input, timezone)
        operation: Function to apply to each time object
        
    Returns:
        List of processed Arrow objects
    """
    return concurrent_time_engine.concurrent_process(inputs, operation)


def sync_across_timezones(times: List[Arrow]) -> List[Arrow]:
    """
    Convenience function to synchronize times across different timezones.
    
    Args:
        times: List of Arrow objects in different timezones
        
    Returns:
        List of Arrow objects representing the same moment
    """
    return concurrent_time_engine.sync_across_timezones(times)