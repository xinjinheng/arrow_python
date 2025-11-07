"""Base module for dynamic time window and adaptive prediction."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd


class TimeWindow:
    """Class to represent a time window."""
    
    def __init__(self, start_time: datetime, end_time: datetime):
        self.start_time = start_time
        self.end_time = end_time
        
        if self.start_time >= self.end_time:
            raise ValueError("Start time must be before end time")
        
        self.duration = self.end_time - self.start_time
    
    def contains(self, dt: datetime) -> bool:
        """Check if datetime is within the window."""
        return self.start_time <= dt <= self.end_time
    
    def overlap(self, other: "TimeWindow") -> bool:
        """Check if two windows overlap."""
        return not (self.end_time < other.start_time or self.start_time > other.end_time)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert window to dictionary."""
        return {
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "duration_seconds": self.duration.total_seconds()
        }
    
    def __str__(self) -> str:
        return f"TimeWindow({self.start_time} to {self.end_time})
    
    def __repr__(self) -> str:
        return self.__str__()


class WindowOptimizer(ABC):
    """Abstract base class for window optimizers."""
    
    @abstractmethod
    def optimize_window(self, data: pd.DataFrame, time_col: str, value_col: str, current_window: TimeWindow, **kwargs) -> TimeWindow:
        """Optimize the time window based on data."""
        pass


class LSTMWindowOptimizer(WindowOptimizer):
    """Window optimizer using LSTM for prediction error feedback."""
    
    def __init__(self, model: Any = None, window_candidates: Optional[List[timedelta]] = None):
        self.model = model
        self.window_candidates = window_candidates or [
            timedelta(hours=1),
            timedelta(hours=2),
            timedelta(hours=4),
            timedelta(hours=8),
            timedelta(hours=12),
            timedelta(days=1)
        ]
        
        try:
            if not self.model:
                from tensorflow.keras.models import Sequential
                from tensorflow.keras.layers import LSTM, Dense
                
                # Create a simple LSTM model
                self.model = Sequential([
                    LSTM(50, activation='relu', input_shape=(None, 1)),
                    Dense(1)
                ])
                self.model.compile(optimizer='adam', loss='mse')
        except ImportError:
            raise ImportError("TensorFlow/Keras is required for LSTM window optimization")
    
    def optimize_window(self, data: pd.DataFrame, time_col: str, value_col: str, current_window: TimeWindow, **kwargs) -> TimeWindow:
        """Optimize window based on LSTM prediction error."""
        # Sort data
        data = data.sort_values(by=time_col).reset_index(drop=True)
        
        # Convert time to datetime
        data[time_col] = pd.to_datetime(data[time_col])
        
        # Find the best window candidate
        best_window = current_window
        min_error = float('inf')
        
        for window_duration in self.window_candidates:
            # Calculate prediction error for this window size
            error = self._calculate_prediction_error(data, time_col, value_col, window_duration)
            
            if error < min_error:
                min_error = error
                # Create a new window with the best duration
                best_window = TimeWindow(
                    start_time=data[time_col].iloc[-1] - window_duration,
                    end_time=data[time_col].iloc[-1]
                )
        
        return best_window
    
    def _calculate_prediction_error(self, data: pd.DataFrame, time_col: str, value_col: str, window_duration: timedelta) -> float:
        """Calculate prediction error for a given window size."""
        # Prepare data for LSTM
        values = data[value_col].values.reshape(-1, 1)
        
        # Create sequences
        def create_sequences(data, seq_length):
            X = []
            y = []
            for i in range(len(data) - seq_length):
                X.append(data[i:i+seq_length])
                y.append(data[i+seq_length])
            return np.array(X), np.array(y)
        
        seq_length = max(5, int(window_duration.total_seconds() / 3600))  # Use hours as sequence length
        
        if len(values) < seq_length + 1:
            return float('inf')
        
        X, y = create_sequences(values, seq_length)
        
        # Train/test split
        split = int(0.8 * len(X))
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]
        
        try:
            # Train model
            self.model.fit(X_train, y_train, epochs=5, batch_size=32, verbose=0)
            
            # Evaluate
            loss = self.model.evaluate(X_test, y_test, verbose=0)
            return loss
        except Exception:
            return float('inf')


class AdaptiveWindowManager:
    """Manager for adaptive time windows."""
    
    def __init__(self, optimizer: WindowOptimizer, initial_window: TimeWindow):
        self.optimizer = optimizer
        self.current_window = initial_window
        self.window_history: List[TimeWindow] = [initial_window]
    
    def update_window(self, data: pd.DataFrame, time_col: str, value_col: str, **kwargs) -> TimeWindow:
        """Update the window based on new data."""
        new_window = self.optimizer.optimize_window(data, time_col, value_col, self.current_window, **kwargs)
        self.current_window = new_window
        self.window_history.append(new_window)
        return new_window
    
    def get_current_window(self) -> TimeWindow:
        """Get current window."""
        return self.current_window
    
    def get_window_history(self) -> List[TimeWindow]:
        """Get window history."""
        return self.window_history.copy()


class Predictor(ABC):
    """Abstract base class for predictors."""
    
    @abstractmethod
    def predict(self, data: pd.DataFrame, time_col: str, value_col: str, window: TimeWindow, **kwargs) -> Dict[str, Any]:
        """Make predictions based on data and window."""
        pass


class LSTMPredictor(Predictor):
    """LSTM-based predictor."""
    
    def __init__(self, model: Any = None):
        self.model = model
        
        try:
            if not self.model:
                from tensorflow.keras.models import Sequential
                from tensorflow.keras.layers import LSTM, Dense
                
                self.model = Sequential([
                    LSTM(50, activation='relu', input_shape=(None, 1)),
                    Dense(1)
                ])
                self.model.compile(optimizer='adam', loss='mse')
        except ImportError:
            raise ImportError("TensorFlow/Keras is required for LSTM prediction")
    
    def predict(self, data: pd.DataFrame, time_col: str, value_col: str, window: TimeWindow, **kwargs) -> Dict[str, Any]:
        """Make LSTM predictions."""
        # Filter data within window
        window_data = data[
            (data[time_col] >= window.start_time) & 
            (data[time_col] <= window.end_time)
        ].sort_values(by=time_col).reset_index(drop=True)
        
        if len(window_data) < 10:
            return {
                "predictions": [],
                "error": "Not enough data in window"
            }
        
        # Prepare data
        values = window_data[value_col].values.reshape(-1, 1)
        
        # Create sequences
        seq_length = max(5, int(window.duration.total_seconds() / 3600))
        
        if len(values) < seq_length + 1:
            return {
                "predictions": [],
                "error": "Not enough data for sequence"
            }
        
        def create_sequences(data, seq_length):
            X = []
            y = []
            for i in range(len(data) - seq_length):
                X.append(data[i:i+seq_length])
                y.append(data[i+seq_length])
            return np.array(X), np.array(y)
        
        X, y = create_sequences(values, seq_length)
        
        # Train model
        self.model.fit(X, y, epochs=10, batch_size=32, verbose=0)
        
        # Make predictions
        last_sequence = values[-seq_length:].reshape(1, seq_length, 1)
        future_steps = kwargs.get("future_steps", 1)
        predictions = []
        
        current_sequence = last_sequence.copy()
        for _ in range(future_steps):
            pred = self.model.predict(current_sequence, verbose=0)[0][0]
            predictions.append(pred)
            # Update sequence for next prediction
            current_sequence = np.roll(current_sequence, -1, axis=1)
            current_sequence[0, -1, 0] = pred
        
        return {
            "predictions": predictions,
            "window": window.to_dict(),
            "future_steps": future_steps
        }
