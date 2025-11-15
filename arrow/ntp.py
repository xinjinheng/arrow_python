"""
NTP (Network Time Protocol) integration for distributed systems.

This module provides enhanced NTPv4 protocol implementation for high-precision time synchronization
in distributed systems, allowing Arrow to act as an NTP client with advanced features like:
- Multi-source time server voting mechanism
- Adaptive synchronization intervals
- Network jitter compensation
- Clock drift detection and correction
- Precision time protocol extensions
- Support for time quality monitoring
"""

import socket
import struct
import time
import threading
import random
import statistics
import heapq
from typing import Dict, List, Optional, Tuple, Union, Set
from datetime import datetime, timedelta
from enum import Enum, auto
from dataclasses import dataclass

from arrow.arrow import Arrow
from arrow.constants import DEFAULT_LOCALE


class NTPLeapIndicator(Enum):
    """NTP leap second indicators."""
    NO_WARNING = 0
    LAST_MINUTE_61 = 1
    LAST_MINUTE_59 = 2
    ALARM = 3


class ClockSourceQuality(Enum):
    """Quality levels for time sources."""
    POOR = 0
    FAIR = 1
    GOOD = 2
    EXCELLENT = 3
    MASTER = 4


@dataclass
class TimeServerStats:
    """Statistics for time server performance."""
    server: str
    success_count: int = 0
    failure_count: int = 0
    avg_response_time: float = 0.0
    last_response_time: float = 0.0
    offset_variance: float = 0.0
    last_error: Optional[str] = None
    last_used: float = 0.0

    def update_stats(self, success: bool, response_time: float, offset: Optional[float] = None):
        """Update server statistics."""
        if success:
            self.success_count += 1
            self.last_response_time = response_time
            # Update average response time with exponential weighting
            self.avg_response_time = (self.avg_response_time * 0.8) + (response_time * 0.2)
            # Update offset variance if offset is provided
            if offset is not None:
                # Simple variance calculation (can be improved)
                self.offset_variance = (self.offset_variance * 0.8) + (abs(offset) * 0.2)
        else:
            self.failure_count += 1
        self.last_used = time.time()

    @property
    def reliability_score(self) -> float:
        """Calculate server reliability score (0-1)."""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.5  # Default middle value for unknown reliability
        reliability = self.success_count / total
        # Penalize servers that haven't been used recently
        time_since_last = time.time() - self.last_used
        if time_since_last > 3600:  # 1 hour
            reliability *= 0.5
        return reliability

    @property
    def quality_score(self) -> float:
        """Calculate overall quality score (0-1)."""
        reliability = self.reliability_score
        # Lower response time and offset variance are better
        response_factor = 1.0 / (1.0 + self.avg_response_time)
        offset_factor = 1.0 / (1.0 + self.offset_variance)
        # Weighted combination
        return 0.4 * reliability + 0.3 * response_factor + 0.3 * offset_factor


class NTPMode(Enum):
    """NTP operational modes."""
    RESERVED = 0
    SYMMETRIC_ACTIVE = 1
    SYMMETRIC_PASSIVE = 2
    CLIENT = 3
    SERVER = 4
    BROADCAST = 5
    CONTROL_MESSAGE = 6
    PRIVATE = 7


class NTPStratum(Enum):
    """NTP stratum levels."""
    UNSPECIFIED = 0
    PRIMARY = 1
    SECONDARY = 2
    # Stratum 3-15 are valid secondary reference sources
    # Stratum 16 is unsynchronized


class NTPException(Exception):
    """Base exception for NTP operations."""
    pass


class NTPTimeoutException(NTPException):
    """Exception raised when NTP request times out."""
    pass


class NTPResponseError(NTPException):
    """Exception raised when NTP server returns invalid response."""
    pass


class NTPTimestamp:
    """NTP timestamp representation."""
    
    # NTP epoch is 1900-01-01 00:00:00 UTC
    NTP_EPOCH = datetime(1900, 1, 1, 0, 0, 0)
    # Unix epoch is 1970-01-01 00:00:00 UTC
    UNIX_EPOCH = datetime(1970, 1, 1, 0, 0, 0)
    # Difference between NTP epoch and Unix epoch in seconds
    EPOCH_DIFF = (UNIX_EPOCH - NTP_EPOCH).total_seconds()
    
    @classmethod
    def from_ntp(cls, ntp_time: Union[int, float]) -> datetime:
        """Convert NTP timestamp to datetime object."""
        # NTP time is seconds since NTP epoch
        return cls.UNIX_EPOCH + timedelta(seconds=ntp_time - cls.EPOCH_DIFF)
    
    @classmethod
    def to_ntp(cls, dt: Union[datetime, float]) -> float:
        """Convert datetime object to NTP timestamp."""
        if isinstance(dt, datetime):
            # Convert to seconds since Unix epoch
            if dt.tzinfo is None:
                # Assume UTC if no timezone
                seconds = (dt - cls.UNIX_EPOCH).total_seconds()
            else:
                # Convert to UTC
                utc_dt = dt.astimezone().replace(tzinfo=None)
                seconds = (utc_dt - cls.UNIX_EPOCH).total_seconds()
        else:
            # Already a Unix timestamp
            seconds = dt
        
        # Add epoch difference to get NTP time
        return seconds + cls.EPOCH_DIFF
    
    @classmethod
    def from_ntp_packet(cls, packet_data: bytes) -> Tuple[float, float, float, float]:
        """Extract timestamps from NTP packet."""
        # NTP packet format (simplified):
        # 0-31: Header
        # 32-63: Root Delay
        # 64-95: Root Dispersion
        # 96-127: Reference Identifier
        # 128-159: Reference Timestamp
        # 160-191: Origin Timestamp (T1)
        # 192-223: Receive Timestamp (T2)
        # 224-255: Transmit Timestamp (T3)
        
        # Extract timestamps (each is 8 bytes)
        t1 = cls._unpack_timestamp(packet_data[40:48])  # Origin Timestamp
        t2 = cls._unpack_timestamp(packet_data[48:56])  # Receive Timestamp
        t3 = cls._unpack_timestamp(packet_data[56:64])  # Transmit Timestamp
        
        # Current time as T4
        t4 = time.time() + cls.EPOCH_DIFF
        
        return t1, t2, t3, t4
    
    @staticmethod
    def _unpack_timestamp(data: bytes) -> float:
        """Unpack 8-byte NTP timestamp from packet."""
        # NTP timestamp is a 64-bit fixed-point number
        # First 32 bits are seconds, last 32 bits are fractional seconds
        seconds, fraction = struct.unpack('!II', data)
        return seconds + fraction / 2**32
    
    @staticmethod
    def _pack_timestamp(timestamp: float) -> bytes:
        """Pack NTP timestamp into 8 bytes for packet."""
        seconds = int(timestamp)
        fraction = int((timestamp - seconds) * 2**32)
        return struct.pack('!II', seconds, fraction)


class NTPClient:
    """
    Enhanced NTPv4 client implementation for high-precision time synchronization.
    Includes multi-source voting, adaptive polling, and drift correction.
    """
    
    # Default NTP servers - diverse set for better reliability
    DEFAULT_NTP_SERVERS = [
        "pool.ntp.org",
        "time.google.com",
        "time.cloudflare.com",
        "0.pool.ntp.org",
        "1.pool.ntp.org",
        "time.nist.gov",
        "ntp.ubuntu.com"
    ]
    
    # Default NTP port
    DEFAULT_PORT = 123
    
    # Default timeout in seconds
    DEFAULT_TIMEOUT = 3.0
    
    # Default retry count
    DEFAULT_RETRIES = 3
    
    # Default minimum poll interval in seconds
    DEFAULT_MIN_POLL_INTERVAL = 32
    
    # Default maximum poll interval in seconds
    DEFAULT_MAX_POLL_INTERVAL = 1024
    
    # Threshold for considering time sources as reliable (seconds)
    RELIABLE_DELAY_THRESHOLD = 0.2
    
    # Threshold for detecting significant clock drift (seconds/hour)
    DRIFT_THRESHOLD = 0.005  # 5ms per hour
    
    def __init__(self, servers: Optional[List[str]] = None, 
                 port: int = DEFAULT_PORT,
                 timeout: float = DEFAULT_TIMEOUT,
                 retries: int = DEFAULT_RETRIES):
        self._servers = servers or self.DEFAULT_NTP_SERVERS
        self._port = port
        self._timeout = timeout
        self._retries = retries
        self._offset = 0.0  # Time offset in seconds
        self._jitter = 0.0  # Estimated jitter
        self._last_sync = None  # Last successful sync time
        self._lock = threading.RLock()
        self._sync_thread = None
        self._running = False
        self._min_poll_interval = self.DEFAULT_MIN_POLL_INTERVAL
        self._max_poll_interval = self.DEFAULT_MAX_POLL_INTERVAL
        self._current_poll_interval = self.DEFAULT_MIN_POLL_INTERVAL
        
        # Server statistics tracking
        self._server_stats: Dict[str, TimeServerStats] = {}
        for server in self._servers:
            self._server_stats[server] = TimeServerStats(server)
        
        # Clock drift tracking
        self._drift_history: List[Tuple[float, float]] = []  # (timestamp, offset)
        self._clock_drift_rate = 0.0  # Estimated drift rate in seconds/second
        
        # Offset history for voting mechanism
        self._offset_history: List[Tuple[float, float]] = []  # (timestamp, offset)
        
        # Quality of last sync
        self._last_sync_quality = ClockSourceQuality.POOR.value
    
    def __del__(self):
        self.stop()
    
    def _create_ntp_packet(self) -> bytes:
        """Create NTP request packet."""
        # NTP packet format:
        # 0: Leap Indicator (2 bits), Version Number (3 bits), Mode (3 bits)
        # 1: Stratum
        # 2: Poll Interval
        # 3: Precision
        # 4-7: Root Delay
        # 8-11: Root Dispersion
        # 12-15: Reference Identifier
        # 16-23: Reference Timestamp
        # 24-31: Origin Timestamp
        # 32-39: Receive Timestamp
        # 40-47: Transmit Timestamp
        
        # Initialize packet with zeros
        packet = bytearray(48)
        
        # Set version (4), mode (3 - client)
        # LI = 0 (no warning), VN = 4 (NTPv4), Mode = 3 (client)
        packet[0] = 0x1B  # 0b00 100 011
        
        # Set transmit timestamp to current time
        current_time = NTPTimestamp.to_ntp(time.time())
        packet[40:48] = NTPTimestamp._pack_timestamp(current_time)
        
        return bytes(packet)
    
    def _parse_ntp_response(self, packet: bytes) -> Dict[str, any]:
        """Parse NTP response packet."""
        if len(packet) < 48:
            raise NTPResponseError("Invalid NTP packet: too short")
        
        # Extract header
        li_vn_mode = packet[0]
        leap = (li_vn_mode >> 6) & 0x03
        version = (li_vn_mode >> 3) & 0x07
        mode = li_vn_mode & 0x07
        
        stratum = packet[1]
        poll = packet[2]
        precision = struct.unpack('!b', bytes([packet[3]]))[0]
        
        # Extract timestamps
        t1, t2, t3, t4 = NTPTimestamp.from_ntp_packet(packet)
        
        return {
            "leap": leap,
            "version": version,
            "mode": mode,
            "stratum": stratum,
            "poll": poll,
            "precision": precision,
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "t4": t4
        }
    
    def _calculate_offset(self, response: Dict[str, any]) -> float:
        """Calculate time offset from NTP response."""
        t1, t2, t3, t4 = response["t1"], response["t2"], response["t3"], response["t4"]
        
        # NTP offset calculation: ((T2 - T1) + (T3 - T4)) / 2
        offset = ((t2 - t1) + (t3 - t4)) / 2
        
        # Network delay: (T4 - T1) - (T3 - T2)
        delay = (t4 - t1) - (t3 - t2)
        
        return offset, delay
    
    def _query_server(self, server: str) -> Dict[str, any]:
        """Query a single NTP server with timing measurements."""
        packet = self._create_ntp_packet()
        
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(self._timeout)
            
            # Record precise send time
            send_time = time.perf_counter()
            
            # Send request
            sock.sendto(packet, (server, self._port))
            
            # Receive response
            data, _ = sock.recvfrom(1024)
            
            # Record precise receive time
            receive_time = time.perf_counter()
            
            # Parse response
            response = self._parse_ntp_response(data)
            
            # Validate response mode (should be server or symmetric active)
            if response["mode"] not in (NTPMode.SERVER.value, NTPMode.SYMMETRIC_ACTIVE.value):
                raise NTPResponseError(f"Invalid response mode: {response['mode']}")
            
            # Add network timing information
            response["network_rtt"] = receive_time - send_time
            response["server"] = server
            
            return response
    
    def _voting_algorithm(self, results: List[Dict[str, any]]) -> Tuple[float, float, ClockSourceQuality]:
        """
        Advanced voting algorithm to select the most reliable time offset.
        Uses median filtering, statistical outlier detection, and server quality weighting.
        """
        if not results:
            raise ValueError("No results to vote on")
        
        # Extract offsets with quality scores
        offset_samples = []
        for result in results:
            server = result["server"]
            offset, delay = result["offset"], result["delay"]
            
            # Get server quality score
            quality_score = self._server_stats[server].quality_score
            
            # Calculate time source quality based on delay and server reliability
            if delay < 0.05 and quality_score > 0.8:
                source_quality = ClockSourceQuality.EXCELLENT
            elif delay < 0.1 and quality_score > 0.6:
                source_quality = ClockSourceQuality.GOOD
            elif delay < 0.2 and quality_score > 0.4:
                source_quality = ClockSourceQuality.FAIR
            else:
                source_quality = ClockSourceQuality.POOR
            
            # Assign weight based on quality
            weight = (source_quality.value + 1) * (1.0 / max(delay, 0.001))
            
            offset_samples.append((offset, weight, source_quality))
        
        # Apply median filtering to remove outliers
        offsets = [sample[0] for sample in offset_samples]
        median_offset = statistics.median(offsets)
        
        # Remove statistical outliers (beyond 2 standard deviations if possible)
        if len(offsets) > 2:
            stdev = statistics.stdev(offsets)
            filtered_samples = [s for s in offset_samples if abs(s[0] - median_offset) <= 2 * stdev]
        else:
            filtered_samples = offset_samples
        
        # If too many samples were filtered, use all samples
        if len(filtered_samples) < max(2, len(offset_samples) // 2):
            filtered_samples = offset_samples
        
        # Calculate weighted average
        total_weight = sum(s[1] for s in filtered_samples)
        if total_weight > 0:
            weighted_offset = sum(s[0] * s[1] for s in filtered_samples) / total_weight
        else:
            weighted_offset = median_offset
        
        # Determine overall quality
        quality_values = [s[2].value for s in filtered_samples]
        avg_quality = sum(quality_values) / len(quality_values)
        
        # Map average quality to enum
        if avg_quality >= 3.5:
            overall_quality = ClockSourceQuality.EXCELLENT
        elif avg_quality >= 2.5:
            overall_quality = ClockSourceQuality.GOOD
        elif avg_quality >= 1.5:
            overall_quality = ClockSourceQuality.FAIR
        else:
            overall_quality = ClockSourceQuality.POOR
        
        return weighted_offset, median_offset, overall_quality
    
    def _update_drift_estimate(self, timestamp: float, offset: float):
        """Update clock drift rate estimate based on historical offset data."""
        with self._lock:
            # Add current measurement
            self._drift_history.append((timestamp, offset))
            
            # Keep only recent history (last 24 hours worth of measurements)
            cutoff_time = timestamp - 86400  # 24 hours
            self._drift_history = [(t, o) for t, o in self._drift_history if t > cutoff_time]
            
            # Need at least 3 points to estimate drift
            if len(self._drift_history) >= 3:
                # Sort by timestamp
                sorted_history = sorted(self._drift_history)
                
                # Calculate time differences
                time_diffs = [sorted_history[i+1][0] - sorted_history[i][0] 
                             for i in range(len(sorted_history) - 1)]
                
                # Calculate offset differences
                offset_diffs = [sorted_history[i+1][1] - sorted_history[i][1] 
                               for i in range(len(sorted_history) - 1)]
                
                # Calculate drift rates between consecutive points
                drift_rates = [offset_diff / time_diff for offset_diff, time_diff 
                             in zip(offset_diffs, time_diffs) if time_diff > 0]
                
                if drift_rates:
                    # Use median to avoid outliers
                    self._clock_drift_rate = statistics.median(drift_rates)
    
    def _adjust_poll_interval(self, quality: ClockSourceQuality, sync_success: bool):
        """Adjust poll interval based on synchronization quality and stability."""
        with self._lock:
            if not sync_success:
                # If sync failed, decrease interval to try again sooner
                self._current_poll_interval = max(self._min_poll_interval, 
                                                self._current_poll_interval // 2)
                return
            
            # Adjust based on quality
            if quality == ClockSourceQuality.EXCELLENT:
                # Can increase interval if system is stable
                if self._jitter < 0.001 and abs(self._clock_drift_rate) < 1e-7:
                    self._current_poll_interval = min(self._max_poll_interval, 
                                                    self._current_poll_interval * 2)
            elif quality == ClockSourceQuality.POOR:
                # Decrease interval to get more frequent updates
                self._current_poll_interval = max(self._min_poll_interval, 
                                                self._current_poll_interval // 2)
            
            # Ensure interval stays within bounds
            self._current_poll_interval = max(self._min_poll_interval, 
                                            min(self._max_poll_interval, 
                                                self._current_poll_interval))
    
    def sync(self) -> float:
        """
        Synchronize time with NTP servers using advanced algorithms.
        Features:
        - Multi-server voting mechanism
        - Network jitter compensation
        - Adaptive poll intervals
        - Clock drift detection and correction
        
        Returns:
            float: The calculated time offset in seconds
            
        Raises:
            NTPException: If synchronization fails
        """
        # Get current time for drift calculation
        current_time = time.time()
        
        # Sort servers by quality score (highest first)
        servers = sorted(self._servers, 
                        key=lambda s: self._server_stats[s].quality_score, 
                        reverse=True)
        
        # Limit to top servers (avoid querying all servers every time)
        servers = servers[:min(5, len(servers))]
        
        # Shuffle to avoid bias towards earlier servers
        random.shuffle(servers)
        
        results = []
        sync_success = False
        
        for server in servers:
            for attempt in range(self._retries):
                try:
                    start_time = time.perf_counter()
                    response = self._query_server(server)
                    response_time = time.perf_counter() - start_time
                    
                    offset, delay = self._calculate_offset(response)
                    
                    # Only consider reliable responses
                    if delay > 0 and delay < self.RELIABLE_DELAY_THRESHOLD:
                        result = response.copy()
                        result["offset"] = offset
                        result["delay"] = delay
                        results.append(result)
                        
                        # Update server statistics
                        self._server_stats[server].update_stats(True, response_time, offset)
                    
                    break  # Success, move to next server
                    
                except (socket.timeout, NTPResponseError) as e:
                    # Update server statistics with failure
                    self._server_stats[server].update_stats(False, 0)
                    self._server_stats[server].last_error = str(e)
                    
                    if attempt == self._retries - 1:
                        # Last attempt failed
                        continue
                    # Wait with exponential backoff
                    backoff = 0.1 * (2 ** attempt)
                    time.sleep(min(backoff, 1.0))  # Cap at 1 second
        
        if not results:
            # No successful syncs, try to use fallback mechanism
            with self._lock:
                if self._offset_history:
                    # Use last known offset with drift correction
                    last_ts, last_offset = self._offset_history[-1]
                    time_diff = current_time - last_ts
                    drift_correction = self._clock_drift_rate * time_diff
                    adjusted_offset = last_offset + drift_correction
                    
                    # Update offset and mark as poor quality sync
                    self._offset = adjusted_offset
                    self._last_sync = current_time
                    self._last_sync_quality = ClockSourceQuality.POOR.value
                    self._jitter += 0.001  # Increase jitter estimate
                    
                    # Adjust poll interval
                    self._adjust_poll_interval(ClockSourceQuality.POOR, False)
                    
                    return adjusted_offset
                
            raise NTPException("Failed to synchronize with any NTP server and no fallback available")
        
        # Use voting algorithm to determine best offset
        weighted_offset, median_offset, quality = self._voting_algorithm(results)
        sync_success = True
        
        # Calculate jitter as statistical deviation of offsets
        offsets = [r["offset"] for r in results]
        if len(offsets) > 1:
            jitter = statistics.stdev(offsets)
        else:
            jitter = 0.0
        
        with self._lock:
            # Update current offset
            self._offset = weighted_offset
            self._jitter = jitter
            self._last_sync = current_time
            self._last_sync_quality = quality.value
            
            # Update offset history
            self._offset_history.append((current_time, weighted_offset))
            # Keep last 100 offsets
            if len(self._offset_history) > 100:
                self._offset_history.pop(0)
            
            # Update drift estimate
            self._update_drift_estimate(current_time, weighted_offset)
        
        # Adjust poll interval based on results
        self._adjust_poll_interval(quality, sync_success)
        
        return weighted_offset
    
    def get_synchronized_time(self, high_precision: bool = False) -> Arrow:
        """
        Get current time with NTP synchronization applied.
        
        Args:
            high_precision: If True, use drift compensation for higher precision
            
        Returns:
            Arrow: Current time with offset and optional drift compensation applied
        """
        with self._lock:
            offset = self._offset
            last_sync = self._last_sync
            drift_rate = self._clock_drift_rate
            
            # Only apply drift compensation if we have valid data
            if high_precision and last_sync is not None:
                current_time = time.time()
                time_since_sync = current_time - last_sync
                # Apply drift compensation for high precision
                total_offset = offset + (drift_rate * time_since_sync)
            else:
                total_offset = offset
        
        # Get current time and apply offset
        current_time = time.time() + total_offset
        return Arrow.fromtimestamp(current_time)
    
    def start_auto_sync(self, poll_interval: Optional[float] = None):
        """
        Start automatic periodic synchronization with adaptive intervals.
        
        Args:
            poll_interval: Initial interval between synchronizations in seconds.
                          If None, adaptive polling will be used.
        """
        if self._running:
            return
        
        if poll_interval is not None:
            self._current_poll_interval = poll_interval
        
        self._running = True
        
        def sync_loop():
            while self._running:
                try:
                    # Perform initial sync
                    self.sync()
                except NTPException as e:
                    # Log error but continue
                    print(f"NTP sync error: {e}")
                
                # Get current poll interval
                with self._lock:
                    current_interval = self._current_poll_interval
                
                # Wait for next sync with adaptive interval
                wait_seconds = min(current_interval, 3600)  # Cap at 1 hour
                remaining = wait_seconds
                
                while remaining > 0 and self._running:
                    # Sleep in smaller increments to allow for graceful shutdown
                    sleep_time = min(1.0, remaining)
                    time.sleep(sleep_time)
                    remaining -= sleep_time
        
        # Start sync thread
        self._sync_thread = threading.Thread(target=sync_loop, daemon=True, name="NTP-Sync-Thread")
        self._sync_thread.start()
    
    @property
    def poll_interval(self) -> float:
        """Get current poll interval."""
        with self._lock:
            return self._current_poll_interval
    
    @property
    def clock_drift_rate(self) -> float:
        """Get estimated clock drift rate in seconds/second."""
        with self._lock:
            return self._clock_drift_rate
    
    @property
    def last_sync_quality(self) -> int:
        """Get quality score of last synchronization."""
        with self._lock:
            return self._last_sync_quality
    
    def stop(self):
        """Stop automatic synchronization."""
        self._running = False
        if self._sync_thread:
            self._sync_thread.join(timeout=5.0)
            self._sync_thread = None
    
    @property
    def offset(self) -> float:
        """Get current time offset."""
        with self._lock:
            return self._offset
    
    @property
    def jitter(self) -> float:
        """Get estimated jitter."""
        with self._lock:
            return self._jitter
    
    @property
    def last_sync_time(self) -> Optional[float]:
        """Get time of last successful synchronization."""
        with self._lock:
            return self._last_sync
    
    @property
    def synchronized(self) -> bool:
        """Check if client has been successfully synchronized."""
        with self._lock:
            return self._last_sync is not None


class TimeSynchronizer:
    """
    High-level time synchronization service for distributed systems.
    Provides enhanced features like time quality monitoring and drift compensation.
    """
    
    def __init__(self):
        self._ntp_client = NTPClient()
        self._lock = threading.RLock()
        self._compensation_enabled = True
        self._local_clock_calibration = 0.0  # Local clock calibration offset
        self._sync_priority_servers: Set[str] = set()  # High priority servers
    
    def sync(self) -> float:
        """Synchronize with NTP servers."""
        return self._ntp_client.sync()
    
    def add_priority_server(self, server: str):
        """Add a server to the priority list for synchronization."""
        with self._lock:
            self._sync_priority_servers.add(server)
            # Update NTP client with new server if not already present
            if server not in self._ntp_client._servers:
                self._ntp_client._servers.append(server)
                self._ntp_client._server_stats[server] = TimeServerStats(server)
    
    def remove_priority_server(self, server: str):
        """Remove a server from the priority list."""
        with self._lock:
            self._sync_priority_servers.discard(server)
    
    def get_time(self, high_precision: bool = False) -> Arrow:
        """
        Get current synchronized time.
        
        Args:
            high_precision: If True, use higher precision timing with drift compensation
            
        Returns:
            Arrow: Current time with synchronization applied
        """
        with self._lock:
            enabled = self._compensation_enabled
            calibrated = self._local_clock_calibration
        
        if enabled and self._ntp_client.synchronized:
            # Get synchronized time with optional high precision
            sync_time = self._ntp_client.get_synchronized_time(high_precision=high_precision)
            # Apply local calibration if needed
            if calibrated != 0:
                return sync_time.shift(seconds=calibrated)
            return sync_time
        else:
            # Return local time with calibration
            local_time = Arrow.now()
            if calibrated != 0:
                return local_time.shift(seconds=calibrated)
            return local_time
    
    def get_network_time(self) -> Arrow:
        """
        Force getting time from NTP server (sync first).
        
        Returns:
            Arrow: Current network time
        """
        self.sync()
        return self.get_time(high_precision=True)
    
    def calibrate_local_clock(self, reference_time: Union[Arrow, datetime, float]):
        """
        Calibrate local clock against a known reference time.
        Useful when NTP is unavailable but a trusted time source is available.
        
        Args:
            reference_time: The trusted reference time
        """
        # Convert reference time to timestamp
        if isinstance(reference_time, Arrow):
            ref_timestamp = reference_time.timestamp()
        elif isinstance(reference_time, datetime):
            ref_timestamp = reference_time.timestamp()
        else:
            ref_timestamp = float(reference_time)
        
        # Calculate calibration offset
        local_timestamp = time.time()
        with self._lock:
            self._local_clock_calibration = ref_timestamp - local_timestamp
    
    def reset_calibration(self):
        """Reset local clock calibration."""
        with self._lock:
            self._local_clock_calibration = 0.0
    
    def enable_compensation(self, enable: bool = True):
        """Enable or disable time compensation."""
        self._compensation_enabled = enable
    
    def start_auto_sync(self, interval: Optional[float] = None):
        """Start automatic periodic synchronization."""
        self._ntp_client.start_auto_sync(interval)
    
    def stop_auto_sync(self):
        """Stop automatic synchronization."""
        self._ntp_client.stop()
    
    @property
    def sync_status(self) -> Dict[str, any]:
        """Get detailed synchronization status information."""
        with self._lock:
            calibration = self._local_clock_calibration
            priority_servers = list(self._sync_priority_servers)
        
        # Map quality code to readable string
        quality_map = {
            0: "POOR",
            1: "FAIR",
            2: "GOOD",
            3: "EXCELLENT",
            4: "MASTER"
        }
        
        return {
            "synchronized": self._ntp_client.synchronized,
            "offset": self._ntp_client.offset,
            "jitter": self._ntp_client.jitter,
            "drift_rate": self._ntp_client.clock_drift_rate,
            "drift_rate_hr": self._ntp_client.clock_drift_rate * 3600,  # Drift per hour
            "last_sync": self._ntp_client.last_sync_time,
            "last_sync_quality": quality_map.get(self._ntp_client.last_sync_quality, "UNKNOWN"),
            "compensation_enabled": self._compensation_enabled,
            "poll_interval": self._ntp_client.poll_interval,
            "local_calibration": calibration,
            "priority_servers": priority_servers,
            "server_count": len(self._ntp_client._servers)
        }
    
    def create_timestamp(self, precision: str = "us") -> Tuple[Arrow, int]:
        """
        Create a high-precision timestamp with sequence number.
        
        Args:
            precision: Precision level (s, ms, us, ns)
            
        Returns:
            Tuple of (Arrow timestamp, sequence number)
        """
        # Get synchronized time
        ts = self.get_time(high_precision=True)
        
        # Generate sequence number (simplified implementation)
        seq = int(time.time() * 1000) & 0xFFFF
        
        return ts, seq


# Global synchronizer instance
_time_synchronizer = TimeSynchronizer()


def get_synchronized_time(high_precision: bool = False) -> Arrow:
    """
    Get current time with NTP synchronization if available.
    
    Args:
        high_precision: If True, use high precision time with drift compensation
        
    Returns:
        Arrow: Current synchronized time
    """
    return _time_synchronizer.get_time(high_precision=high_precision)


def create_timestamp_with_quality() -> Dict[str, any]:
    """
    Create a timestamp with associated quality metadata.
    
    Returns:
        Dict containing timestamp and quality information
    """
    ts = get_synchronized_time(high_precision=True)
    status = get_sync_status()
    
    return {
        "timestamp": ts,
        "quality": status["last_sync_quality"],
        "synchronized": status["synchronized"],
        "jitter": status["jitter"],
        "time_since_sync": time.time() - status["last_sync"] if status["last_sync"] else None
    }


def get_precision_time() -> float:
    """
    Get high precision timestamp with synchronization applied.
    
    Returns:
        float: High precision timestamp in seconds since epoch
    """
    return get_synchronized_time(high_precision=True).timestamp()


def sync_time() -> float:
    """
    Synchronize with NTP servers.
    
    Returns:
        float: Calculated time offset
    """
    return _time_synchronizer.sync()


def start_auto_sync(interval: Optional[float] = None):
    """
    Start automatic time synchronization.
    
    Args:
        interval: Sync interval in seconds
    """
    _time_synchronizer.start_auto_sync(interval)


def stop_auto_sync():
    """Stop automatic time synchronization."""
    _time_synchronizer.stop_auto_sync()


def get_sync_status() -> Dict[str, any]:
    """
    Get current synchronization status.
    
    Returns:
        Dict with synchronization information
    """
    return _time_synchronizer.sync_status
