"""
Machine Learning-based Time String Intelligent Parser.

This module provides an advanced parser for natural language time expressions with:
- Multi-language support (English, Chinese, Japanese, etc.)
- Context-aware parsing with relative time understanding
- Pattern recognition for non-standard formats
- Disambiguation of ambiguous time expressions
- Confidence scoring for parsing results
- Learning from user corrections
"""

import re
import json
import datetime
import pytz
from typing import Dict, List, Optional, Tuple, Union, Any, Set
from datetime import datetime, date, timedelta
from collections import defaultdict, Counter
from enum import Enum
import arrow
from arrow.arrow import Arrow
from arrow.factory import ArrowFactory
from arrow.constants import DEFAULT_LOCALE


class Language(Enum):
    """Enumeration of supported languages."""
    ENGLISH = "en"
    CHINESE = "zh"
    JAPANESE = "ja"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "de"


class ConfidenceLevel(Enum):
    """Enumeration of confidence levels for parsing results."""
    VERY_HIGH = 0.9
    HIGH = 0.75
    MEDIUM = 0.5
    LOW = 0.25
    VERY_LOW = 0.1
    UNCERTAIN = 0.0


class MLParser:
    """
    Machine Learning-based time string parser with multi-language support and context awareness.
    Uses pattern matching, context analysis, and statistical methods to parse time expressions.
    """
    
    def __init__(self, locale: Optional[str] = None):
        self.locale = locale or DEFAULT_LOCALE
        self.default_language = self._detect_language_from_locale()
        
        # 初始化语言特定的模式和规则
        self._init_language_patterns()
        
        # 初始化上下文管理器
        self._context = {
            'reference_date': datetime.now().date(),
            'reference_time': datetime.now().time(),
            'default_timezone': None,
            'ambiguity_resolution_preference': 'future'
        }
        
        # 初始化学习数据
        self._correction_history = defaultdict(list)
        self._confidence_weights = defaultdict(float)
        
        # 初始化缓存
        self._pattern_cache = {}
    
    def _detect_language_from_locale(self) -> Language:
        """Detect language from locale string."""
        locale_parts = self.locale.split('_')
        language_code = locale_parts[0].lower()
        
        try:
            return Language(language_code)
        except ValueError:
            return Language.ENGLISH  # Default to English
    
    def _init_language_patterns(self):
        """Initialize language-specific patterns and rules."""
        # 通用正则表达式模式
        self.common_patterns = {
            'iso_date': re.compile(r'\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b'),
            'iso_time': re.compile(r'\b(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\s*(am|pm))?\b', re.IGNORECASE),
            'month_day': re.compile(r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?\b', re.IGNORECASE),
            'day_month': re.compile(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b', re.IGNORECASE),
            'year_month': re.compile(r'\b(\d{4})[-/]\s*(january|february|march|april|may|june|july|august|september|october|november|december)\b', re.IGNORECASE),
            'weekday': re.compile(r'\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b', re.IGNORECASE),
            'quarter': re.compile(r'\b(Q1|Q2|Q3|Q4|first quarter|second quarter|third quarter|fourth quarter)\b', re.IGNORECASE),
            'relative_day': re.compile(r'\b(today|tomorrow|yesterday)\b', re.IGNORECASE),
            'relative_week': re.compile(r'\b(next|last|previous|this)\s+(week|month|year|quarter)\b', re.IGNORECASE),
            'hours_minutes': re.compile(r'\b(\d+)\s*(hours?|hrs?|h)\s*(\d+)?\s*(minutes?|mins?|m)?\b', re.IGNORECASE),
            'days_weeks': re.compile(r'\b(\d+)\s*(days?|d)\s*(\d+)?\s*(weeks?|w)?\b', re.IGNORECASE),
            'months_years': re.compile(r'\b(\d+)\s*(months?|mo)\s*(\d+)?\s*(years?|y)\b', re.IGNORECASE),
            'time_ago': re.compile(r'\b(\d+|a|an)\s+(minute|hour|day|week|month|year)s?\s+ago\b', re.IGNORECASE),
            'from_now': re.compile(r'\b(\d+|a|an)\s+(minute|hour|day|week|month|year)s?\s+from\s+now\b', re.IGNORECASE),
        }
        
        # 语言特定的模式和关键词
        self.language_specific = {
            Language.ENGLISH: {
                'months': ['january', 'february', 'march', 'april', 'may', 'june', 
                           'july', 'august', 'september', 'october', 'november', 'december'],
                'month_abbrs': ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                               'jul', 'aug', 'sep', 'oct', 'nov', 'dec'],
                'weekdays': ['monday', 'tuesday', 'wednesday', 'thursday', 
                             'friday', 'saturday', 'sunday'],
                'weekday_abbrs': ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'],
                'keywords': {
                    'today': ['today', 'now', 'current'],
                    'tomorrow': ['tomorrow', 'next day'],
                    'yesterday': ['yesterday', 'last day'],
                    'before': ['before', 'prior to', 'earlier than'],
                    'after': ['after', 'later than', 'following'],
                    'at': ['at', 'on', 'by'],
                    'in': ['in', 'within'],
                    'during': ['during', 'for', 'over']
                }
            },
            Language.CHINESE: {
                'months': ['一月', '二月', '三月', '四月', '五月', '六月', 
                           '七月', '八月', '九月', '十月', '十一月', '十二月'],
                'month_abbrs': ['1月', '2月', '3月', '4月', '5月', '6月', 
                               '7月', '8月', '9月', '10月', '11月', '12月'],
                'weekdays': ['星期一', '星期二', '星期三', '星期四', 
                             '星期五', '星期六', '星期日'],
                'weekday_abbrs': ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
                'keywords': {
                    'today': ['今天', '现在', '当前'],
                    'tomorrow': ['明天', '次日', '明日'],
                    'yesterday': ['昨天', '昨日'],
                    'before': ['之前', '以前', '之前的'],
                    'after': ['之后', '以后', '之后的'],
                    'at': ['在', '于', '到'],
                    'in': ['在', '于', '内', '里面'],
                    'during': ['期间', '过程中', '在...期间']
                }
            },
            Language.JAPANESE: {
                'months': ['一月', '二月', '三月', '四月', '五月', '六月', 
                           '七月', '八月', '九月', '十月', '十一月', '十二月'],
                'month_abbrs': ['1月', '2月', '3月', '4月', '5月', '6月', 
                               '7月', '8月', '9月', '10月', '11月', '12月'],
                'weekdays': ['月曜日', '火曜日', '水曜日', '木曜日', 
                             '金曜日', '土曜日', '日曜日'],
                'weekday_abbrs': ['月', '火', '水', '木', '金', '土', '日'],
                'keywords': {
                    'today': ['今日', '現在', '現在の'],
                    'tomorrow': ['明日', '翌日'],
                    'yesterday': ['昨日'],
                    'before': ['前', '以前', '前の'],
                    'after': ['後', '以後', '後の'],
                    'at': ['で', 'に', 'まで'],
                    'in': ['で', 'に', '内', '中'],
                    'during': ['間', '中', '期間中']
                }
            }
        }
        
        # 添加语言特定的正则表达式
        self.language_patterns = {
            Language.ENGLISH: {
                'date_format1': re.compile(r'\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b'),
                'date_format2': re.compile(r'\b(\d{2,4})-(\d{1,2})-(\d{1,2})\b'),
                'time_format1': re.compile(r'\b(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)\b'),
                'time_format2': re.compile(r'\b(\d{1,2}):(\d{2})\b'),
            },
            Language.CHINESE: {
                'date_format1': re.compile(r'\b(\d{4})年(\d{1,2})月(\d{1,2})日\b'),
                'date_format2': re.compile(r'\b(\d{2,4})/(\d{1,2})/(\d{1,2})\b'),
                'time_format1': re.compile(r'\b(\d{1,2})时(\d{1,2})分(?:(\d{1,2})秒)?\b'),
                'time_format2': re.compile(r'\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b'),
            },
            Language.JAPANESE: {
                'date_format1': re.compile(r'\b(\d{4})年(\d{1,2})月(\d{1,2})日\b'),
                'date_format2': re.compile(r'\b(\d{2,4})/(\d{1,2})/(\d{1,2})\b'),
                'time_format1': re.compile(r'\b(\d{1,2})時(\d{1,2})分(?:(\d{1,2})秒)?\b'),
                'time_format2': re.compile(r'\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b'),
            }
        }
    
    def set_context(self, reference_date: Optional[date] = None,
                    reference_time: Optional[time] = None,
                    default_timezone: Optional[str] = None,
                    ambiguity_resolution_preference: str = 'future') -> 'MLParser':
        """
        Set parsing context to improve accuracy.
        
        Args:
            reference_date: Date to use as reference for relative expressions
            reference_time: Time to use as reference for relative expressions
            default_timezone: Default timezone for parsed times
            ambiguity_resolution_preference: 'future' or 'past' for ambiguous dates
            
        Returns:
            Self for method chaining
        """
        if reference_date:
            self._context['reference_date'] = reference_date
        if reference_time:
            self._context['reference_time'] = reference_time
        if default_timezone:
            self._context['default_timezone'] = default_timezone
        
        if ambiguity_resolution_preference in ['future', 'past']:
            self._context['ambiguity_resolution_preference'] = ambiguity_resolution_preference
        
        return self
    
    def reset_context(self) -> 'MLParser':
        """
        Reset parsing context to defaults.
        
        Returns:
            Self for method chaining
        """
        self._context = {
            'reference_date': datetime.now().date(),
            'reference_time': datetime.now().time(),
            'default_timezone': None,
            'ambiguity_resolution_preference': 'future'
        }
        return self
    
    def detect_language(self, text: str) -> Language:
        """
        Detect the language of the input text based on patterns.
        
        Args:
            text: Text to detect language from
            
        Returns:
            Detected language
        """
        # 计算每种语言的匹配分数
        scores = {lang: 0 for lang in Language}
        
        # 检查语言特定的模式
        for lang in Language:
            if lang not in self.language_patterns:
                continue
            
            for pattern_name, pattern in self.language_patterns[lang].items():
                if pattern.search(text):
                    scores[lang] += 1
            
            # 检查关键词
            for keyword_list in self.language_specific[lang]['keywords'].values():
                for keyword in keyword_list:
                    if keyword in text:
                        scores[lang] += 0.5
            
            # 检查月份和星期
            for month in self.language_specific[lang]['months'] + self.language_specific[lang]['month_abbrs']:
                if month.lower() in text.lower():
                    scores[lang] += 0.75
            
            for weekday in self.language_specific[lang]['weekdays'] + self.language_specific[lang]['weekday_abbrs']:
                if weekday.lower() in text.lower():
                    scores[lang] += 0.75
        
        # 返回得分最高的语言
        return max(scores.items(), key=lambda x: x[1])[0]
    
    def parse(self, text: str, language: Optional[Language] = None, 
              timezone: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse a time expression string with ML-based pattern matching and context analysis.
        
        Args:
            text: Time expression string to parse
            language: Optional language specification
            timezone: Optional timezone specification
            
        Returns:
            Dict with parsed datetime, confidence, and metadata
        """
        # 检测语言（如果未提供）
        lang = language or self.detect_language(text) or self.default_language
        
        # 初始化结果
        result = {
            'text': text,
            'parsed': None,
            'confidence': ConfidenceLevel.UNCERTAIN.value,
            'language': lang.value,
            'matched_patterns': [],
            'ambiguous': False,
            'metadata': {}
        }
        
        # 首先尝试直接解析（ISO格式等）
        try:
            # 尝试使用arrow的默认解析
            parsed = ArrowFactory().get(text, tzinfo=timezone or self._context['default_timezone'])
            result['parsed'] = parsed
            result['confidence'] = ConfidenceLevel.VERY_HIGH.value
            result['matched_patterns'].append('direct_parse')
            return result
        except:
            pass  # 继续尝试其他解析方法
        
        # 使用模式匹配进行解析
        patterns_to_try = self._get_patterns_for_language(lang)
        
        possible_matches = []
        
        for pattern_name, pattern in patterns_to_try.items():
            matches = pattern.finditer(text)
            for match in matches:
                # 尝试解析匹配结果
                try:
                    parsed_date, confidence = self._parse_match(pattern_name, match, lang)
                    if parsed_date:
                        possible_matches.append({
                            'date': parsed_date,
                            'confidence': confidence,
                            'pattern': pattern_name,
                            'match_text': match.group(0)
                        })
                except Exception as e:
                    # 记录错误但继续处理
                    result['metadata'].setdefault('parse_errors', []).append(str(e))
        
        # 如果有多个匹配，选择最佳结果
        if possible_matches:
            # 按置信度排序
            possible_matches.sort(key=lambda x: x['confidence'], reverse=True)
            
            # 选择最佳匹配
            best_match = possible_matches[0]
            result['parsed'] = best_match['date']
            result['confidence'] = best_match['confidence']
            result['matched_patterns'].append(best_match['pattern'])
            
            # 检查是否有高置信度的竞争匹配（表示可能存在歧义）
            if len(possible_matches) > 1 and possible_matches[1]['confidence'] > ConfidenceLevel.MEDIUM.value:
                result['ambiguous'] = True
                result['metadata']['alternative_matches'] = possible_matches[1:]
            
            # 应用上下文信息和时区
            result = self._apply_context_and_timezone(result, timezone)
            
            # 应用从用户校正中学到的规则
            result = self._apply_learned_rules(result)
            
        return result
    
    def _get_patterns_for_language(self, language: Language) -> Dict[str, re.Pattern]:
        """
        Get all patterns for a specific language.
        
        Args:
            language: Language to get patterns for
            
        Returns:
            Dictionary of pattern names to regex patterns
        """
        patterns = {}
        
        # 添加通用模式
        patterns.update(self.common_patterns)
        
        # 添加语言特定模式
        if language in self.language_patterns:
            patterns.update(self.language_patterns[language])
        
        return patterns
    
    def _parse_match(self, pattern_name: str, match: re.Match, 
                    language: Language) -> Tuple[Optional[Arrow], float]:
        """
        Parse a regex match based on pattern name.
        
        Args:
            pattern_name: Name of the matched pattern
            match: Regex match object
            language: Language context
            
        Returns:
            Tuple of (parsed date or None, confidence)
        """
        # 获取参考日期和时间
        ref_date = self._context['reference_date']
        ref_time = self._context['reference_time']
        
        # 根据模式类型解析
        if pattern_name == 'iso_date':
            # YYYY-MM-DD or YYYY/MM/DD
            year, month, day = map(int, match.groups())
            return Arrow(year, month, day), ConfidenceLevel.VERY_HIGH.value
        
        elif pattern_name == 'iso_time':
            # HH:MM:SS or HH:MM
            groups = match.groups()
            hour, minute = map(int, groups[:2])
            second = int(groups[2]) if groups[2] else 0
            ampm = groups[3]
            
            # 处理AM/PM
            if ampm:
                if ampm.lower() == 'pm' and hour < 12:
                    hour += 12
                elif ampm.lower() == 'am' and hour == 12:
                    hour = 0
            
            # 组合日期和时间
            return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                        hour, minute, second), ConfidenceLevel.HIGH.value
        
        elif pattern_name == 'month_day':
            # January 1 or January 1st
            month_str, day = match.groups()
            month = self._get_month_number(month_str.lower(), language)
            day = int(day)
            
            # 确定年份（处理歧义）
            year = self._resolve_ambiguous_year(month, day)
            
            return Arrow(year, month, day), ConfidenceLevel.HIGH.value
        
        elif pattern_name == 'day_month':
            # 1 January or 1st January
            day, month_str = match.groups()
            month = self._get_month_number(month_str.lower(), language)
            day = int(day)
            
            # 确定年份（处理歧义）
            year = self._resolve_ambiguous_year(month, day)
            
            return Arrow(year, month, day), ConfidenceLevel.HIGH.value
        
        elif pattern_name == 'weekday':
            # Monday, Tuesday, etc.
            weekday_str = match.group(1).lower()
            weekday = self._get_weekday_number(weekday_str, language)
            
            # 找到最近的对应星期几
            days_ahead = weekday - ref_date.weekday()
            if days_ahead <= 0:
                if self._context['ambiguity_resolution_preference'] == 'future':
                    days_ahead += 7
            else:
                if self._context['ambiguity_resolution_preference'] == 'past':
                    days_ahead -= 7
            
            target_date = ref_date + timedelta(days=days_ahead)
            
            return Arrow(target_date.year, target_date.month, target_date.day, 
                        ref_time.hour, ref_time.minute, ref_time.second), 
                   ConfidenceLevel.MEDIUM.value
        
        elif pattern_name == 'relative_day':
            # today, tomorrow, yesterday
            day_str = match.group(1).lower()
            
            if day_str == 'today':
                return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                            ref_time.hour, ref_time.minute, ref_time.second), 
                       ConfidenceLevel.VERY_HIGH.value
            elif day_str == 'tomorrow':
                tomorrow = ref_date + timedelta(days=1)
                return Arrow(tomorrow.year, tomorrow.month, tomorrow.day), 
                       ConfidenceLevel.VERY_HIGH.value
            elif day_str == 'yesterday':
                yesterday = ref_date - timedelta(days=1)
                return Arrow(yesterday.year, yesterday.month, yesterday.day), 
                       ConfidenceLevel.VERY_HIGH.value
        
        elif pattern_name == 'relative_week':
            # next week, last month, this year, etc.
            groups = match.groups()
            if len(groups) != 2:
                return None, 0.0
                
            direction, period = groups
            direction = direction.lower()
            period = period.lower()
            
            if direction == 'this':
                delta = 0
            elif direction == 'next':
                delta = 1
            elif direction in ['last', 'previous']:
                delta = -1
            else:
                return None, 0.0
            
            if period == 'week':
                # 当前周的第一天（周一）
                days_since_monday = ref_date.weekday()
                week_start = ref_date - timedelta(days=days_since_monday)
                target_date = week_start + timedelta(weeks=delta)
            elif period == 'month':
                # 处理月份边界情况
                year = ref_date.year
                month = ref_date.month + delta
                
                while month > 12:
                    month -= 12
                    year += 1
                while month < 1:
                    month += 12
                    year -= 1
                
                target_date = date(year, month, ref_date.day)
                # 处理月末情况（如2023-03-31 + 1个月 = 2023-04-30）
                try:
                    target_date = target_date.replace(month=month)
                except ValueError:
                    # 找下个月的最后一天
                    if month == 12:
                        target_date = date(year + 1, 1, 1) - timedelta(days=1)
                    else:
                        target_date = date(year, month + 1, 1) - timedelta(days=1)
            elif period == 'year':
                target_date = date(ref_date.year + delta, ref_date.month, ref_date.day)
                # 处理2月29日的特殊情况
                try:
                    target_date = target_date.replace(year=ref_date.year + delta)
                except ValueError:
                    # 非闰年的2月29日转换为3月1日
                    target_date = date(ref_date.year + delta, 3, 1)
            else:
                return None, 0.0
            
            return Arrow(target_date.year, target_date.month, target_date.day), 
                   ConfidenceLevel.HIGH.value
        
        elif pattern_name == 'time_ago':
            # 5 minutes ago, a day ago, etc.
            groups = match.groups()
            if len(groups) != 2:
                return None, 0.0
                
            amount, unit = groups
            
            # 处理'a'或'an'
            if amount in ['a', 'an']:
                amount = 1
            else:
                amount = int(amount)
            
            unit = unit.lower()
            
            # 创建时间增量
            if unit == 'minute':
                delta = timedelta(minutes=amount)
            elif unit == 'hour':
                delta = timedelta(hours=amount)
            elif unit == 'day':
                delta = timedelta(days=amount)
            elif unit == 'week':
                delta = timedelta(weeks=amount)
            elif unit == 'month':
                # 近似处理月份
                delta = timedelta(days=amount * 30)
            elif unit == 'year':
                # 近似处理年份
                delta = timedelta(days=amount * 365)
            else:
                return None, 0.0
            
            # 计算目标时间
            ref_datetime = datetime.combine(ref_date, ref_time)
            target_datetime = ref_datetime - delta
            
            return Arrow(target_datetime.year, target_datetime.month, target_datetime.day,
                        target_datetime.hour, target_datetime.minute, target_datetime.second), 
                   ConfidenceLevel.HIGH.value
        
        elif pattern_name == 'from_now':
            # 5 minutes from now, a day from now, etc.
            groups = match.groups()
            if len(groups) != 2:
                return None, 0.0
                
            amount, unit = groups
            
            # 处理'a'或'an'
            if amount in ['a', 'an']:
                amount = 1
            else:
                amount = int(amount)
            
            unit = unit.lower()
            
            # 创建时间增量
            if unit == 'minute':
                delta = timedelta(minutes=amount)
            elif unit == 'hour':
                delta = timedelta(hours=amount)
            elif unit == 'day':
                delta = timedelta(days=amount)
            elif unit == 'week':
                delta = timedelta(weeks=amount)
            elif unit == 'month':
                # 近似处理月份
                delta = timedelta(days=amount * 30)
            elif unit == 'year':
                # 近似处理年份
                delta = timedelta(days=amount * 365)
            else:
                return None, 0.0
            
            # 计算目标时间
            ref_datetime = datetime.combine(ref_date, ref_time)
            target_datetime = ref_datetime + delta
            
            return Arrow(target_datetime.year, target_datetime.month, target_datetime.day,
                        target_datetime.hour, target_datetime.minute, target_datetime.second), 
                   ConfidenceLevel.HIGH.value
        
        # 语言特定格式处理
        if pattern_name in self.language_patterns.get(language, {}):
            return self._parse_language_specific_pattern(pattern_name, match, language)
        
        return None, 0.0
    
    def _parse_language_specific_pattern(self, pattern_name: str, match: re.Match, 
                                       language: Language) -> Tuple[Optional[Arrow], float]:
        """
        Parse language-specific patterns.
        
        Args:
            pattern_name: Name of the pattern
            match: Regex match object
            language: Language context
            
        Returns:
            Tuple of (parsed date or None, confidence)
        """
        # 获取参考日期
        ref_date = self._context['reference_date']
        
        if language == Language.CHINESE:
            if pattern_name == 'date_format1':
                # YYYY年MM月DD日
                year, month, day = map(int, match.groups())
                return Arrow(year, month, day), ConfidenceLevel.VERY_HIGH.value
            elif pattern_name == 'date_format2':
                # YYYY/MM/DD or MM/DD/YYYY
                groups = match.groups()
                if len(groups) != 3:
                    return None, 0.0
                    
                y, m, d = map(int, groups)
                
                # 根据数字范围判断格式
                if y > 1000:  # YYYY/MM/DD
                    return Arrow(y, m, d), ConfidenceLevel.HIGH.value
                else:  # MM/DD/YYYY or DD/MM/YYYY
                    # 尝试解析为MM/DD/YYYY，否则为DD/MM/YYYY
                    try:
                        if m > 12:
                            return Arrow(d + 2000 if d < 100 else d, m, y), ConfidenceLevel.MEDIUM.value
                        else:
                            return Arrow(d + 2000 if d < 100 else d, m, y), ConfidenceLevel.MEDIUM.value
                    except ValueError:
                        return None, 0.0
            elif pattern_name == 'time_format1':
                # HH时MM分(SS秒)
                groups = match.groups()
                hour = int(groups[0])
                minute = int(groups[1])
                second = int(groups[2]) if groups[2] else 0
                
                return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                            hour, minute, second), ConfidenceLevel.HIGH.value
        
        elif language == Language.JAPANESE:
            if pattern_name == 'date_format1':
                # YYYY年MM月DD日
                year, month, day = map(int, match.groups())
                return Arrow(year, month, day), ConfidenceLevel.VERY_HIGH.value
            elif pattern_name == 'time_format1':
                # HH時MM分(SS秒)
                groups = match.groups()
                hour = int(groups[0])
                minute = int(groups[1])
                second = int(groups[2]) if groups[2] else 0
                
                return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                            hour, minute, second), ConfidenceLevel.HIGH.value
        
        elif language == Language.ENGLISH:
            if pattern_name == 'date_format1':
                # MM/DD/YYYY or MM/DD/YY
                groups = match.groups()
                if len(groups) != 3:
                    return None, 0.0
                    
                m, d, y = map(int, groups)
                
                # 处理年份
                if y < 100:
                    # 假设当前世纪
                    current_century = ref_date.year // 100 * 100
                    y = current_century + y
                    
                    # 如果年份超过当前年份+10，则认为是上一个世纪
                    if y > ref_date.year + 10:
                        y -= 100
                
                return Arrow(y, m, d), ConfidenceLevel.HIGH.value
            elif pattern_name == 'date_format2':
                # YYYY-MM-DD
                year, month, day = map(int, match.groups())
                return Arrow(year, month, day), ConfidenceLevel.VERY_HIGH.value
            elif pattern_name == 'time_format1':
                # HH:MM AM/PM
                groups = match.groups()
                if len(groups) != 3:
                    return None, 0.0
                    
                hour, minute, ampm = groups
                hour = int(hour)
                minute = int(minute)
                
                # 处理AM/PM
                if ampm.lower() == 'pm' and hour < 12:
                    hour += 12
                elif ampm.lower() == 'am' and hour == 12:
                    hour = 0
                
                return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                            hour, minute, 0), ConfidenceLevel.HIGH.value
            elif pattern_name == 'time_format2':
                # HH:MM (24小时制)
                hour, minute = map(int, match.groups())
                return Arrow(ref_date.year, ref_date.month, ref_date.day, 
                            hour, minute, 0), ConfidenceLevel.HIGH.value
        
        return None, 0.0
    
    def _get_month_number(self, month_str: str, language: Language) -> int:
        """
        Convert month name or abbreviation to number.
        
        Args:
            month_str: Month name or abbreviation
            language: Language context
            
        Returns:
            Month number (1-12)
        """
        # 检查完整名称
        for i, month in enumerate(self.language_specific[language]['months']):
            if month_str.lower() == month.lower():
                return i + 1
        
        # 检查缩写
        for i, month_abbr in enumerate(self.language_specific[language]['month_abbrs']):
            if month_str.lower() == month_abbr.lower():
                return i + 1
        
        # 检查英文缩写（作为后备）
        if language != Language.ENGLISH:
            for i, month_abbr in enumerate(self.language_specific[Language.ENGLISH]['month_abbrs']):
                if month_str.lower() == month_abbr.lower():
                    return i + 1
        
        raise ValueError(f"Cannot convert '{month_str}' to month number in {language.value}")
    
    def _get_weekday_number(self, weekday_str: str, language: Language) -> int:
        """
        Convert weekday name or abbreviation to number.
        
        Args:
            weekday_str: Weekday name or abbreviation
            language: Language context
            
        Returns:
            Weekday number (0=Monday, 6=Sunday)
        """
        # 检查完整名称
        for i, weekday in enumerate(self.language_specific[language]['weekdays']):
            if weekday_str.lower() == weekday.lower():
                return i
        
        # 检查缩写
        for i, weekday_abbr in enumerate(self.language_specific[language]['weekday_abbrs']):
            if weekday_str.lower() == weekday_abbr.lower():
                return i
        
        # 检查英文缩写（作为后备）
        if language != Language.ENGLISH:
            for i, weekday_abbr in enumerate(self.language_specific[Language.ENGLISH]['weekday_abbrs']):
                if weekday_str.lower() == weekday_abbr.lower():
                    return i
        
        raise ValueError(f"Cannot convert '{weekday_str}' to weekday number in {language.value}")
    
    def _resolve_ambiguous_year(self, month: int, day: int) -> int:
        """
        Resolve ambiguous year in dates without explicit year.
        
        Args:
            month: Month number
            day: Day number
            
        Returns:
            Resolved year
        """
        ref_date = self._context['reference_date']
        ref_month = ref_date.month
        ref_day = ref_date.day
        
        # 构建当前日期的年、月、日
        target_date_candidate = date(ref_date.year, month, day)
        
        # 根据歧义解析偏好和日期先后关系确定年份
        if self._context['ambiguity_resolution_preference'] == 'future':
            # 如果日期已过，返回下一年
            if (month < ref_month) or (month == ref_month and day < ref_day):
                return ref_date.year + 1
            else:
                return ref_date.year
        else:  # past preference
            # 如果日期未来，返回上一年
            if (month > ref_month) or (month == ref_month and day > ref_day):
                return ref_date.year - 1
            else:
                return ref_date.year
    
    def _apply_context_and_timezone(self, result: Dict[str, Any], 
                                  timezone: Optional[str] = None) -> Dict[str, Any]:
        """
        Apply context information and timezone to the parsed result.
        
        Args:
            result: Parsed result dictionary
            timezone: Optional timezone specification
            
        Returns:
            Updated result dictionary
        """
        if not result['parsed']:
            return result
        
        # 获取要应用的时区
        tz_to_apply = timezone or self._context['default_timezone']
        
        # 应用时区
        if tz_to_apply:
            try:
                result['parsed'] = result['parsed'].to(tz_to_apply)
                result['metadata']['applied_timezone'] = tz_to_apply
            except Exception as e:
                result['metadata'].setdefault('timezone_errors', []).append(str(e))
        
        return result
    
    def _apply_learned_rules(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply rules learned from user corrections.
        
        Args:
            result: Parsed result dictionary
            
        Returns:
            Updated result dictionary
        """
        # 如果没有足够的信息，直接返回
        if not result['parsed'] or 'matched_patterns' not in result:
            return result
        
        # 提取模式和文本信息
        text = result['text']
        patterns = result['matched_patterns']
        
        # 检查是否有适用的学习规则
        for pattern in patterns:
            # 检查该模式在相似文本中是否有常见校正
            for correction_key in self._correction_history:
                if correction_key in text:
                    corrections = self._correction_history[correction_key]
                    if corrections:
                        # 获取最常见的校正
                        most_common = Counter(corrections).most_common(1)[0][0]
                        
                        # 应用校正（这里简单演示，实际实现需要更复杂的规则）
                        # 例如，调整日期或时间组件
                        result['metadata']['applied_correction'] = most_common
                        result['confidence'] = min(result['confidence'] * 1.1, ConfidenceLevel.VERY_HIGH.value)
        
        return result
    
    def learn_from_correction(self, original_text: str, parsed_result: Arrow, 
                            corrected_result: Arrow) -> 'MLParser':
        """
        Learn from a user correction to improve future parsing.
        
        Args:
            original_text: Original time expression text
            parsed_result: The parser's original interpretation
            corrected_result: The user's corrected interpretation
            
        Returns:
            Self for method chaining
        """
        # 计算差异
        difference = {
            'years': corrected_result.year - parsed_result.year,
            'months': corrected_result.month - parsed_result.month,
            'days': corrected_result.day - parsed_result.day,
            'hours': corrected_result.hour - parsed_result.hour,
            'minutes': corrected_result.minute - parsed_result.minute,
            'seconds': corrected_result.second - parsed_result.second
        }
        
        # 过滤掉零差异
        non_zero_diffs = {k: v for k, v in difference.items() if v != 0}
        
        # 如果有差异，记录校正
        if non_zero_diffs:
            # 为不同的文本片段添加校正
            # 这里使用简化的策略，实际实现可能更复杂
            words = original_text.split()
            for i in range(min(3, len(words))):  # 取前3个词作为键
                key = ' '.join(words[:i+1])
                self._correction_history[key].append(json.dumps(non_zero_diffs))
        
        return self
    
    def parse_range(self, text: str, language: Optional[Language] = None,
                   timezone: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse a time range expression.
        
        Args:
            text: Time range expression (e.g., "from 1pm to 3pm")
            language: Optional language specification
            timezone: Optional timezone specification
            
        Returns:
            Dict with start and end times, confidence, and metadata
        """
        # 初始化结果
        result = {
            'text': text,
            'start': None,
            'end': None,
            'confidence': ConfidenceLevel.UNCERTAIN.value,
            'language': (language or self.detect_language(text) or self.default_language).value,
            'matched_patterns': [],
            'metadata': {}
        }
        
        # 检查是否包含范围分隔符
        range_separators = [' to ', ' - ', ' until ', ' from ', ' until ', '→', '至', '到']
        separator_found = None
        
        for separator in range_separators:
            if separator in text:
                separator_found = separator
                break
        
        if not separator_found:
            # 尝试使用正则表达式检测范围格式
            range_patterns = [
                r'\b(\d{1,2}:\d{2})\s*[-–]\s*(\d{1,2}:\d{2})\s*(AM|PM|am|pm)?\b',
                r'\b(\d{1,2})\s*[-–]\s*(\d{1,2})\s*(AM|PM|am|pm)\b',
                r'\b(\d{1,2}:\d{2}\s*[AP]M)\s*to\s*(\d{1,2}:\d{2}\s*[AP]M)\b'
            ]
            
            for pattern in range_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    # 提取时间范围
                    # 这里简化处理，实际实现需要更复杂的逻辑
                    result['matched_patterns'].append('regex_range')
                    
                    # 尝试解析第一个时间部分
                    start_parse = self.parse(match.group(1), language, timezone)
                    if start_parse['parsed']:
                        result['start'] = start_parse['parsed']
                        result['metadata']['start_matches'] = start_parse['matched_patterns']
                    
                    # 尝试解析第二个时间部分
                    end_parse = self.parse(match.group(2), language, timezone)
                    if end_parse['parsed']:
                        result['end'] = end_parse['parsed']
                        result['metadata']['end_matches'] = end_parse['matched_patterns']
                    
                    # 设置置信度
                    if result['start'] and result['end']:
                        result['confidence'] = min(start_parse['confidence'], end_parse['confidence'])
                    
                    return result
        else:
            # 按分隔符拆分并解析
            parts = text.split(separator_found)
            
            if len(parts) == 2:
                # 清理前后空格
                part1 = parts[0].strip()
                part2 = parts[1].strip()
                
                # 移除常见前缀
                for prefix in ['from', 'between', '从', '在']:
                    if part1.lower().startswith(prefix):
                        part1 = part1[len(prefix):].strip()
                        break
                
                # 移除常见后缀
                for suffix in ['to', 'until', 'till', 'by', '到', '至']:
                    if part2.lower().startswith(suffix):
                        part2 = part2[len(suffix):].strip()
                        break
                
                # 解析开始和结束时间
                start_parse = self.parse(part1, language, timezone)
                end_parse = self.parse(part2, language, timezone)
                
                if start_parse['parsed']:
                    result['start'] = start_parse['parsed']
                    result['metadata']['start_matches'] = start_parse['matched_patterns']
                
                if end_parse['parsed']:
                    result['end'] = end_parse['parsed']
                    result['metadata']['end_matches'] = end_parse['matched_patterns']
                
                # 设置置信度
                if result['start'] and result['end']:
                    result['confidence'] = min(start_parse['confidence'], end_parse['confidence'])
                    result['matched_patterns'].append('split_range')
        
        # 尝试处理隐含范围（例如"next week"可能表示整个星期）
        if not result['start'] and not result['end']:
            # 检查是否是时间段而非具体范围
            duration_patterns = [
                r'\bfor\s+(\d+)\s*(days?|weeks?|months?|years?)\b',
                r'\b(\d+)\s*(days?|weeks?|months?|years?)\b'
            ]
            
            for pattern in duration_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    # 解析开始时间为当前上下文
                    start_date = self._context['reference_date']
                    start_time = self._context['reference_time']
                    result['start'] = Arrow(start_date.year, start_date.month, start_date.day,
                                          start_time.hour, start_time.minute, start_time.second)
                    
                    # 解析持续时间
                    amount = int(match.group(1))
                    unit = match.group(2).lower()
                    
                    # 计算结束时间
                    if 'day' in unit:
                        delta = timedelta(days=amount)
                    elif 'week' in unit:
                        delta = timedelta(weeks=amount)
                    elif 'month' in unit:
                        # 近似处理月份
                        delta = timedelta(days=amount * 30)
                    elif 'year' in unit:
                        # 近似处理年份
                        delta = timedelta(days=amount * 365)
                    else:
                        delta = timedelta()
                    
                    result['end'] = result['start'].shift(seconds=delta.total_seconds())
                    result['confidence'] = ConfidenceLevel.MEDIUM.value
                    result['matched_patterns'].append('duration_range')
                    break
        
        return result
    
    def export_learning_data(self) -> Dict[str, Any]:
        """
        Export learning data for persistence or sharing.
        
        Returns:
            Dictionary containing learning data
        """
        return {
            'correction_history': dict(self._correction_history),
            'confidence_weights': dict(self._confidence_weights)
        }
    
    def import_learning_data(self, data: Dict[str, Any]) -> 'MLParser':
        """
        Import previously exported learning data.
        
        Args:
            data: Dictionary containing learning data
            
        Returns:
            Self for method chaining
        """
        if 'correction_history' in data:
            self._correction_history = defaultdict(list, data['correction_history'])
        
        if 'confidence_weights' in data:
            self._confidence_weights = defaultdict(float, data['confidence_weights'])
        
        return self


# 创建全局MLParser实例
_ml_parser = MLParser()


# 便捷函数
def parse_time(text: str, language: Optional[Language] = None,
              timezone: Optional[str] = None) -> Dict[str, Any]:
    """
    Parse a time expression string using the ML-based parser.
    
    Args:
        text: Time expression string to parse
        language: Optional language specification
        timezone: Optional timezone specification
        
    Returns:
        Dict with parsed datetime, confidence, and metadata
    """
    return _ml_parser.parse(text, language, timezone)


def parse_time_range(text: str, language: Optional[Language] = None,
                     timezone: Optional[str] = None) -> Dict[str, Any]:
    """
    Parse a time range expression using the ML-based parser.
    
    Args:
        text: Time range expression to parse
        language: Optional language specification
        timezone: Optional timezone specification
        
    Returns:
        Dict with start and end times, confidence, and metadata
    """
    return _ml_parser.parse_range(text, language, timezone)


def set_parser_context(reference_date: Optional[date] = None,
                       reference_time: Optional[time] = None,
                       default_timezone: Optional[str] = None,
                       ambiguity_resolution_preference: str = 'future') -> MLParser:
    """
    Set the context for the ML-based parser.
    
    Args:
        reference_date: Date to use as reference for relative expressions
        reference_time: Time to use as reference for relative expressions
        default_timezone: Default timezone for parsed times
        ambiguity_resolution_preference: 'future' or 'past' for ambiguous dates
        
    Returns:
        The global MLParser instance for chaining
    """
    return _ml_parser.set_context(reference_date, reference_time, 
                                 default_timezone, ambiguity_resolution_preference)


def get_ml_parser() -> MLParser:
    """
    Get the global MLParser instance.
    
    Returns:
        The global MLParser instance
    """
    return _ml_parser