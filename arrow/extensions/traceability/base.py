"""Base module for time traceability and anti-fraud."""

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid


class TimeStamp:
    """Triple timestamp with physical time, logical clock, and signature."""
    
    def __init__(self, physical_time: datetime, logical_clock: int = 0, node_id: str = "", signature: Optional[str] = None):
        self.physical_time = physical_time
        self.logical_clock = logical_clock
        self.node_id = node_id
        self.signature = signature
        self.timestamp_id = str(uuid.uuid4())
        
        # Generate hash
        self.hash = self._generate_hash()
    
    def _generate_hash(self) -> str:
        """Generate hash of the timestamp data."""
        data = {
            "physical_time": self.physical_time.isoformat(),
            "logical_clock": self.logical_clock,
            "node_id": self.node_id,
            "timestamp_id": self.timestamp_id
        }
        data_str = json.dumps(data, sort_keys=True).encode("utf-8")
        return hashlib.sha256(data_str).hexdigest()
    
    def sign(self, private_key: Any) -> None:
        """Sign the timestamp."""
        # This is a placeholder - in real implementation, use actual cryptography
        # For example, using RSA or ECDSA
        self.signature = hashlib.sha256((self.hash + str(private_key)).encode("utf-8")).hexdigest()
    
    def verify_signature(self, public_key: Any) -> bool:
        """Verify the timestamp signature."""
        if not self.signature:
            return False
        # This is a placeholder - in real implementation, use actual cryptography
        expected_signature = hashlib.sha256((self.hash + str(public_key)).encode("utf-8")).hexdigest()
        return self.signature == expected_signature
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert timestamp to dictionary."""
        return {
            "timestamp_id": self.timestamp_id,
            "physical_time": self.physical_time.isoformat(),
            "logical_clock": self.logical_clock,
            "node_id": self.node_id,
            "hash": self.hash,
            "signature": self.signature
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TimeStamp":
        """Create timestamp from dictionary."""
        timestamp = cls(
            physical_time=datetime.fromisoformat(data["physical_time"]),
            logical_clock=data["logical_clock"],
            node_id=data["node_id"],
            signature=data.get("signature")
        )
        # Override generated values with stored ones
        timestamp.timestamp_id = data["timestamp_id"]
        timestamp.hash = data["hash"]
        return timestamp
    
    def __str__(self) -> str:
        return f"TimeStamp(id={self.timestamp_id[:8]}..., time={self.physical_time}, logical={self.logical_clock}, node={self.node_id})


class TimeStampChain:
    """Blockchain-like chain of timestamps."""
    
    def __init__(self):
        self.chain: List[Dict[str, Any]] = []
        self.current_transactions: List[Dict[str, Any]] = []
    
    def add_timestamp(self, timestamp: TimeStamp, previous_hash: Optional[str] = None) -> Dict[str, Any]:
        """Add a timestamp to the chain."""
        block = {
            "index": len(self.chain) + 1,
            "timestamp": timestamp.to_dict(),
            "previous_hash": previous_hash or self.chain[-1]["hash"] if self.chain else "genesis",
            "timestamp_data": timestamp.to_dict()
        }
        
        # Generate block hash
        block_hash = self._generate_block_hash(block)
        block["hash"] = block_hash
        
        # Add block to chain
        self.chain.append(block)
        
        return block
    
    def _generate_block_hash(self, block: Dict[str, Any]) -> str:
        """Generate hash of a block."""
        block_data = {
            "index": block["index"],
            "timestamp": block["timestamp"],
            "previous_hash": block["previous_hash"]
        }
        block_str = json.dumps(block_data, sort_keys=True).encode("utf-8")
        return hashlib.sha256(block_str).hexdigest()
    
    def is_chain_valid(self) -> bool:
        """Validate the timestamp chain."""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i-1]
            
            # Check block hash
            if current_block["hash"] != self._generate_block_hash(current_block):
                return False
            
            # Check previous hash link
            if current_block["previous_hash"] != previous_block["hash"]:
                return False
        
        return True
    
    def get_chain(self) -> List[Dict[str, Any]]:
        """Get the full chain."""
        return self.chain.copy()
    
    def get_latest_block(self) -> Optional[Dict[str, Any]]:
        """Get the latest block in the chain."""
        return self.chain[-1] if self.chain else None


class AntiFraudDetector:
    """Base class for anti-fraud detection based on time patterns."""
    
    def __init__(self):
        self.rules = []
    
    def add_rule(self, rule_name: str, rule_func: callable, threshold: float = 0.5) -> None:
        """Add a fraud detection rule."""
        self.rules.append({
            "name": rule_name,
            "func": rule_func,
            "threshold": threshold
        })
    
    def detect_fraud(self, timestamps: List[TimeStamp], context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Detect fraud patterns in timestamps."""
        fraud_alerts = []
        
        for rule in self.rules:
            try:
                result = rule["func"](timestamps, context)
                if result["score"] >= rule["threshold"]:
                    fraud_alerts.append({
                        "rule_name": rule["name"],
                        "score": result["score"],
                        "details": result["details"],
                        "timestamp_ids": result["timestamp_ids"]
                    })
            except Exception as e:
                fraud_alerts.append({
                    "rule_name": rule["name"],
                    "score": 0.0,
                    "details": f"Error: {str(e)}",
                    "timestamp_ids": []
                })
        
        return fraud_alerts


class TimeAnomalyDetector:
    """Detector for time anomalies."""
    
    @staticmethod
    def detect_time_travel(timestamps: List[TimeStamp], max_allowed_offset: timedelta = timedelta(seconds=30)) -> Dict[str, Any]:
        """Detect time travel anomalies (timestamps out of order)."""
        if len(timestamps) < 2:
            return {
                "score": 0.0,
                "details": "Not enough timestamps",
                "timestamp_ids": []
            }
        
        # Sort timestamps by physical time
        sorted_ts = sorted(timestamps, key=lambda x: x.physical_time)
        
        anomalies = []
        for i in range(1, len(sorted_ts)):
            prev_ts = sorted_ts[i-1]
            curr_ts = sorted_ts[i]
            
            # Check if logical clock is out of order relative to physical time
            if curr_ts.logical_clock < prev_ts.logical_clock:
                time_diff = curr_ts.physical_time - prev_ts.physical_time
                if time_diff < max_allowed_offset:
                    anomalies.append((prev_ts, curr_ts))
        
        score = len(anomalies) / len(timestamps) if timestamps else 0.0
        
        return {
            "score": score,
            "details": f"Found {len(anomalies)} time travel anomalies",
            "timestamp_ids": [ts.timestamp_id for anomaly in anomalies for ts in anomaly]
        }
    
    @staticmethod
    def detect_fast_transactions(timestamps: List[TimeStamp], max_interval: timedelta = timedelta(milliseconds=100)) -> Dict[str, Any]:
        """Detect unusually fast transactions."""
        if len(timestamps) < 2:
            return {
                "score": 0.0,
                "details": "Not enough timestamps",
                "timestamp_ids": []
            }
        
        # Sort timestamps by physical time
        sorted_ts = sorted(timestamps, key=lambda x: x.physical_time)
        
        anomalies = []
        for i in range(1, len(sorted_ts)):
            prev_ts = sorted_ts[i-1]
            curr_ts = sorted_ts[i]
            
            time_diff = curr_ts.physical_time - prev_ts.physical_time
            if time_diff < max_interval:
                anomalies.append((prev_ts, curr_ts))
        
        score = len(anomalies) / len(timestamps) if timestamps else 0.0
        
        return {
            "score": score,
            "details": f"Found {len(anomalies)} fast transaction anomalies",
            "timestamp_ids": [ts.timestamp_id for anomaly in anomalies for ts in anomaly]
        }
    
    @staticmethod
    def detect_cross_node_anomalies(timestamps: List[TimeStamp], max_time_diff: timedelta = timedelta(seconds=1)) -> Dict[str, Any]:
        """Detect anomalies across different nodes."""
        if len(timestamps) < 2:
            return {
                "score": 0.0,
                "details": "Not enough timestamps",
                "timestamp_ids": []
            }
        
        # Group timestamps by node
        node_timestamps: Dict[str, List[TimeStamp]] = {}
        for ts in timestamps:
            if ts.node_id not in node_timestamps:
                node_timestamps[ts.node_id] = []
            node_timestamps[ts.node_id].append(ts)
        
        # Check time differences across nodes
        all_timestamps = sorted(timestamps, key=lambda x: x.physical_time)
        anomalies = []
        
        for i in range(1, len(all_timestamps)):
            prev_ts = all_timestamps[i-1]
            curr_ts = all_timestamps[i]
            
            if prev_ts.node_id != curr_ts.node_id:
                time_diff = abs(curr_ts.physical_time - prev_ts.physical_time)
                if time_diff > max_time_diff:
                    anomalies.append((prev_ts, curr_ts))
        
        score = len(anomalies) / len(all_timestamps) if all_timestamps else 0.0
        
        return {
            "score": score,
            "details": f"Found {len(anomalies)} cross-node time anomalies",
            "timestamp_ids": [ts.timestamp_id for anomaly in anomalies for ts in anomaly]
        }
