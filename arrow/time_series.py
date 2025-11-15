"""
Time series analysis, anomaly detection, and prediction module.

This module provides tools for analyzing sequences of Arrow time objects,
detecting anomalies, and making predictions using statistical methods and ML algorithms.
"""

import math
import numpy as np
import pandas as pd
from typing import List, Dict, Optional, Tuple, Union, Callable, Any
from datetime import datetime, timedelta
from enum import Enum, auto
from collections import deque

# Try to import ML libraries - fallback if not available
try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import StandardScaler, MinMaxScaler
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

try:
    # Try to import Prophet if available
    from prophet import Prophet
    HAS_PROPHET = True
except ImportError:
    HAS_PROPHET = False

try:
    # Try to import PyTorch for LSTM
    import torch
    import torch.nn as nn
    import torch.optim as optim
    HAS_PYTORCH = True
except ImportError:
    HAS_PYTORCH = False

from arrow.arrow import Arrow
from arrow.util import get_timezone


class AnomalyDetectorType(Enum):
    """Types of anomaly detection algorithms."""
    Z_SCORE = "z_score"
    IQR = "iqr"
    MOVING_AVERAGE = "moving_average"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"


class PredictionModelType(Enum):
    """Types of prediction models."""
    LINEAR_REGRESSION = "linear_regression"
    PROPHET = "prophet"
    LSTM = "lstm"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"


class TimeSeriesPoint:
    """Represents a single point in a time series."""
    
    def __init__(self, timestamp: Arrow, value: float):
        self.timestamp = timestamp
        self.value = value
    
    def __repr__(self):
        return f"TimeSeriesPoint({self.timestamp}, {self.value})"
    
    def to_timezone(self, tz: Union[str, Any]) -> 'TimeSeriesPoint':
        """Convert this point's timestamp to a different timezone."""
        tz_obj = get_timezone(tz)
        return TimeSeriesPoint(self.timestamp.to(tz_obj), self.value)
    
    def copy(self) -> 'TimeSeriesPoint':
        """Create a copy of this time series point."""
        return TimeSeriesPoint(self.timestamp, self.value)


class AnomalyDetectionResult:
    """Result of anomaly detection."""
    
    def __init__(self, point: TimeSeriesPoint, is_anomaly: bool, 
                 score: float, threshold: float):
        self.point = point
        self.is_anomaly = is_anomaly
        self.score = score
        self.threshold = threshold
    
    def __repr__(self):
        status = "Anomaly" if self.is_anomaly else "Normal"
        return f"AnomalyDetectionResult({status}, score={self.score:.4f}, threshold={self.threshold:.4f})"


class TimeSeriesPredictor:
    """
    Base class for time series predictors.
    """
    
    def __init__(self):
        self._trained = False
    
    def train(self, data: List[TimeSeriesPoint]):
        """Train the model with time series data."""
        raise NotImplementedError("Subclasses must implement train method")
    
    def predict(self, horizon: int) -> List[TimeSeriesPoint]:
        """Predict future values for the given horizon."""
        raise NotImplementedError("Subclasses must implement predict method")
    
    @property
    def is_trained(self) -> bool:
        """Check if the model is trained."""
        return self._trained


class LinearRegressionPredictor(TimeSeriesPredictor):
    """Time series predictor using linear regression."""
    
    def __init__(self):
        super().__init__()
        self._model = LinearRegression() if HAS_SKLEARN else None
        self._scaler = StandardScaler() if HAS_SKLEARN else None
        self._last_timestamp = None
        self._time_unit = "seconds"  # Default time unit for conversion
    
    def train(self, data: List[TimeSeriesPoint]):
        """Train linear regression model on time series data."""
        if not HAS_SKLEARN:
            raise ImportError("scikit-learn is required for LinearRegressionPredictor")
        
        if len(data) < 2:
            raise ValueError("Need at least 2 data points to train")
        
        # Sort data by timestamp
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        self._last_timestamp = sorted_data[-1].timestamp
        
        # Convert timestamps to numerical values (seconds since first timestamp)
        first_ts = sorted_data[0].timestamp.timestamp()
        X = np.array([(point.timestamp.timestamp() - first_ts) for point in sorted_data]).reshape(-1, 1)
        y = np.array([point.value for point in sorted_data])
        
        # Scale features
        X_scaled = self._scaler.fit_transform(X)
        
        # Train model
        self._model.fit(X_scaled, y)
        self._trained = True
    
    def predict(self, horizon: int) -> List[TimeSeriesPoint]:
        """Predict future values using linear regression."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        if horizon <= 0:
            raise ValueError("Horizon must be positive")
        
        # Determine time interval between predictions
        # Use average interval from training data if possible
        # For now, we'll use 1 day as default interval
        interval = timedelta(days=1)
        
        predictions = []
        current_ts = self._last_timestamp
        
        # Create future timestamps
        future_timestamps = []
        for i in range(1, horizon + 1):
            future_ts = current_ts.shift(seconds=interval.total_seconds())
            future_timestamps.append(future_ts)
            current_ts = future_ts
        
        # Convert to numerical features
        first_ts = self._last_timestamp.timestamp() - (interval.total_seconds() * (len(future_timestamps) + 1))
        X_future = np.array([(ts.timestamp() - first_ts) for ts in future_timestamps]).reshape(-1, 1)
        
        # Scale and predict
        X_future_scaled = self._scaler.transform(X_future)
        y_pred = self._model.predict(X_future_scaled)
        
        # Create result points
        for ts, pred in zip(future_timestamps, y_pred):
            predictions.append(TimeSeriesPoint(ts, pred))
        
        return predictions


class ProphetPredictor(TimeSeriesPredictor):
    """Time series predictor using Facebook Prophet."""
    
    def __init__(self, yearly_seasonality: bool = True, 
                 weekly_seasonality: bool = True,
                 daily_seasonality: bool = False):
        super().__init__()
        self._model = Prophet(
            yearly_seasonality=yearly_seasonality,
            weekly_seasonality=weekly_seasonality,
            daily_seasonality=daily_seasonality
        ) if HAS_PROPHET else None
        self._last_timestamp = None
    
    def train(self, data: List[TimeSeriesPoint]):
        """Train Prophet model on time series data."""
        if not HAS_PROPHET:
            raise ImportError("Prophet is required for ProphetPredictor")
        
        if len(data) < 2:
            raise ValueError("Need at least 2 data points to train")
        
        # Sort data by timestamp
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        self._last_timestamp = sorted_data[-1].timestamp
        
        # Create DataFrame in Prophet format
        df = pd.DataFrame({
            'ds': [point.timestamp.datetime for point in sorted_data],
            'y': [point.value for point in sorted_data]
        })
        
        # Train model
        self._model.fit(df)
        self._trained = True
    
    def predict(self, horizon: int) -> List[TimeSeriesPoint]:
        """Predict future values using Prophet."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        if horizon <= 0:
            raise ValueError("Horizon must be positive")
        
        # Create future dataframe
        future = self._model.make_future_dataframe(periods=horizon)
        
        # Predict
        forecast = self._model.predict(future)
        
        # Extract predictions
        predictions = []
        for _, row in forecast.tail(horizon).iterrows():
            ts = Arrow.fromdatetime(row['ds'])
            predictions.append(TimeSeriesPoint(ts, row['yhat']))
        
        return predictions


class LSTMPredictor(TimeSeriesPredictor):
    """Time series predictor using LSTM neural network."""
    
    def __init__(self, hidden_size: int = 50, num_layers: int = 2,
                 dropout: float = 0.2, batch_size: int = 32,
                 epochs: int = 100, learning_rate: float = 0.001,
                 window_size: int = 5, use_minmax_scaler: bool = False):
        super().__init__()
        
        if HAS_PYTORCH:
            self._model = LSTMModel(hidden_size, num_layers, dropout)
            self._criterion = nn.MSELoss()
            self._optimizer = optim.Adam(self._model.parameters(), lr=learning_rate)
        else:
            self._model = None
            
        self._hidden_size = hidden_size
        self._num_layers = num_layers
        self._dropout = dropout
        self._batch_size = batch_size
        self._epochs = epochs
        self._learning_rate = learning_rate
        self._window_size = window_size
        self._training_data = None
        self._timestamps = None
        self._last_timestamp = None
        
        # Use appropriate scaler
        if HAS_SKLEARN:
            self._scaler = MinMaxScaler() if use_minmax_scaler else StandardScaler()
        else:
            self._scaler = None
        
        # Calculate time interval from data
        self._interval = None
    
    def train(self, data: List[TimeSeriesPoint]):
        """Train LSTM model on time series data."""
        if not HAS_PYTORCH:
            raise ImportError("PyTorch is required for LSTMPredictor")
        
        if not HAS_SKLEARN:
            raise ImportError("scikit-learn is required for LSTMPredictor")
        
        if len(data) < self._window_size + 1:
            raise ValueError(f"Need at least {self._window_size + 1} data points to train")
        
        # Sort data by timestamp
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        self._last_timestamp = sorted_data[-1].timestamp
        self._training_data = sorted_data
        self._timestamps = [point.timestamp for point in sorted_data]
        
        # Calculate average time interval
        intervals = []
        for i in range(1, len(self._timestamps)):
            interval = (self._timestamps[i].timestamp() - self._timestamps[i-1].timestamp())
            intervals.append(interval)
        self._interval = timedelta(seconds=np.mean(intervals))
        
        # Prepare data
        values = np.array([point.value for point in sorted_data]).reshape(-1, 1)
        
        # Scale values
        self._scaler.fit(values)
        values_scaled = self._scaler.transform(values).flatten()
        
        # Create sequences for LSTM
        X, y = [], []
        for i in range(len(values_scaled) - self._window_size):
            X.append(values_scaled[i:i+self._window_size])
            y.append(values_scaled[i+self._window_size])
        
        X = np.array(X).reshape(-1, self._window_size, 1)
        y = np.array(y)
        
        # Convert to tensors
        X_tensor = torch.FloatTensor(X)
        y_tensor = torch.FloatTensor(y)
        
        # Train model
        self._model.train()
        for epoch in range(self._epochs):
            # Forward pass
            outputs = self._model(X_tensor)
            loss = self._criterion(outputs.squeeze(), y_tensor)
            
            # Backward pass and optimization
            self._optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self._model.parameters(), max_norm=1.0)  # Prevent gradient explosion
            self._optimizer.step()
        
        self._trained = True
    
    def predict(self, horizon: int) -> List[TimeSeriesPoint]:
        """Predict future values using LSTM with proper multi-step prediction."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        if horizon <= 0:
            raise ValueError("Horizon must be positive")
        
        # Use last window of training data to start prediction
        predictions = []
        current_ts = self._last_timestamp
        
        # Extract last window from training data
        last_values = np.array([point.value for point in self._training_data[-self._window_size:]]).reshape(-1, 1)
        last_values_scaled = self._scaler.transform(last_values).flatten()
        input_sequence = torch.FloatTensor(last_values_scaled).view(1, -1, 1)
        
        self._model.eval()
        with torch.no_grad():
            for i in range(horizon):
                # Predict next value
                pred_scaled = self._model(input_sequence).item()
                
                # Inverse transform to get actual value
                pred_actual = self._scaler.inverse_transform([[pred_scaled]])[0, 0]
                
                # Create time series point
                future_ts = current_ts.shift(seconds=self._interval.total_seconds())
                predictions.append(TimeSeriesPoint(future_ts, pred_actual))
                
                # Update input sequence for next prediction
                input_sequence = torch.cat([
                    input_sequence[:, 1:, :], 
                    torch.FloatTensor([[[pred_scaled]]])
                ], dim=1)
                
                current_ts = future_ts
        
        return predictions


class LSTMModel(nn.Module):
    """Simple LSTM model for time series prediction."""
    
    def __init__(self, hidden_size: int, num_layers: int, dropout: float):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=1,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            batch_first=True
        )
        self.fc = nn.Linear(hidden_size, 1)
    
    def forward(self, x):
        # Forward pass through LSTM
        out, _ = self.lstm(x)
        # Take the output from the last time step
        out = self.fc(out[:, -1, :])
        return out


class AnomalyDetector:
    """
    Base class for anomaly detectors.
    """
    
    def __init__(self, threshold: float = 3.0):
        self._threshold = threshold
    
    def detect(self, data: List[TimeSeriesPoint]) -> List[AnomalyDetectionResult]:
        """Detect anomalies in time series data."""
        raise NotImplementedError("Subclasses must implement detect method")


class MovingAverageDetector(AnomalyDetector):
    """Anomaly detector using moving average method."""
    
    def __init__(self, threshold: float = 3.0, window_size: int = 5):
        super().__init__(threshold)
        self._window_size = window_size
    
    def detect(self, data: List[TimeSeriesPoint]) -> List[AnomalyDetectionResult]:
        """Detect anomalies using moving average method."""
        if len(data) < self._window_size + 1:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in data]
        
        # Sort data
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        values = np.array([point.value for point in sorted_data])
        
        # Calculate moving average
        ma = np.convolve(values, np.ones(self._window_size)/self._window_size, mode='same')
        
        # Calculate differences
        diffs = np.abs(values - ma)
        
        # Calculate threshold based on standard deviation of differences
        std_diff = np.std(diffs)
        if std_diff == 0:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in sorted_data]
        
        # Detect anomalies
        results = []
        for point, diff in zip(sorted_data, diffs):
            score = diff / std_diff
            is_anomaly = score > self._threshold
            results.append(AnomalyDetectionResult(point, is_anomaly, score, self._threshold))
        
        return results


class ExponentialSmoothingDetector(AnomalyDetector):
    """Anomaly detector using exponential smoothing method."""
    
    def __init__(self, threshold: float = 3.0, alpha: float = 0.3):
        super().__init__(threshold)
        self._alpha = alpha  # Smoothing factor
    
    def detect(self, data: List[TimeSeriesPoint]) -> List[AnomalyDetectionResult]:
        """Detect anomalies using exponential smoothing method."""
        if len(data) < 2:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in data]
        
        # Sort data
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        values = np.array([point.value for point in sorted_data])
        
        # Calculate exponential smoothing
        smoothed = np.zeros_like(values)
        smoothed[0] = values[0]
        
        for i in range(1, len(values)):
            smoothed[i] = self._alpha * values[i] + (1 - self._alpha) * smoothed[i-1]
        
        # Calculate differences
        diffs = np.abs(values - smoothed)
        
        # Calculate threshold based on standard deviation of differences
        std_diff = np.std(diffs)
        if std_diff == 0:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in sorted_data]
        
        # Detect anomalies
        results = []
        for point, diff in zip(sorted_data, diffs):
            score = diff / std_diff
            is_anomaly = score > self._threshold
            results.append(AnomalyDetectionResult(point, is_anomaly, score, self._threshold))
        
        return results


class ZScoreDetector(AnomalyDetector):
    """Anomaly detector using Z-score method."""
    
    def detect(self, data: List[TimeSeriesPoint]) -> List[AnomalyDetectionResult]:
        """Detect anomalies using Z-score statistical method."""
        if len(data) < 3:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in data]
        
        # Calculate mean and standard deviation
        values = np.array([point.value for point in data])
        mean = np.mean(values)
        std = np.std(values)
        
        # Handle case where all values are the same
        if std == 0:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in data]
        
        # Calculate Z-scores and detect anomalies
        results = []
        for point in data:
            z_score = abs((point.value - mean) / std)
            is_anomaly = z_score > self._threshold
            results.append(AnomalyDetectionResult(point, is_anomaly, z_score, self._threshold))
        
        return results


class IQRDetector(AnomalyDetector):
    """Anomaly detector using Interquartile Range (IQR) method."""
    
    def detect(self, data: List[TimeSeriesPoint]) -> List[AnomalyDetectionResult]:
        """Detect anomalies using IQR statistical method."""
        if len(data) < 4:
            return [AnomalyDetectionResult(point, False, 0.0, self._threshold) for point in data]
        
        # Calculate quartiles
        values = np.array([point.value for point in data])
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1
        
        # Define anomaly bounds
        lower_bound = q1 - self._threshold * iqr
        upper_bound = q3 + self._threshold * iqr
        
        # Detect anomalies
        results = []
        for point in data:
            # Calculate normalized distance from nearest bound
            if point.value < lower_bound:
                score = (lower_bound - point.value) / iqr
                is_anomaly = True
            elif point.value > upper_bound:
                score = (point.value - upper_bound) / iqr
                is_anomaly = True
            else:
                score = 0.0
                is_anomaly = False
            
            results.append(AnomalyDetectionResult(point, is_anomaly, score, self._threshold))
        
        return results


class TimeSeriesAnalyzer:
    """
    Main class for time series analysis, anomaly detection, and prediction.
    """
    
    def __init__(self, default_timezone: Optional[str] = None):
        """Initialize time series analyzer.
        
        Args:
            default_timezone: Default timezone to use for analysis
        """
        self._detectors = {
            AnomalyDetectorType.Z_SCORE: ZScoreDetector(),
            AnomalyDetectorType.IQR: IQRDetector(),
            AnomalyDetectorType.MOVING_AVERAGE: MovingAverageDetector(),
            AnomalyDetectorType.EXPONENTIAL_SMOOTHING: ExponentialSmoothingDetector(),
        }
        
        # Initialize predictors if libraries are available
        self._predictors = {}
        
        if HAS_SKLEARN:
            self._predictors[PredictionModelType.LINEAR_REGRESSION] = LinearRegressionPredictor()
        
        if HAS_PROPHET:
            self._predictors[PredictionModelType.PROPHET] = ProphetPredictor()
        
        if HAS_PYTORCH and HAS_SKLEARN:
            self._predictors[PredictionModelType.LSTM] = LSTMPredictor()
        
        # Set default timezone
        self._default_timezone = default_timezone
    
    def _prepare_data(self, data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]], 
                     timezone: Optional[str] = None) -> List[TimeSeriesPoint]:
        """
        Prepare data for analysis by converting to TimeSeriesPoint objects and handling timezone.
        
        Args:
            data: List of time series points or tuples
            timezone: Target timezone for all points
            
        Returns:
            List of processed TimeSeriesPoint objects
        """
        points = []
        target_tz = timezone or self._default_timezone
        
        for item in data:
            if isinstance(item, TimeSeriesPoint):
                point = item.copy()
            elif isinstance(item, tuple) and len(item) == 2:
                timestamp, value = item
                if not isinstance(timestamp, Arrow):
                    timestamp = Arrow.get(timestamp)
                point = TimeSeriesPoint(timestamp, float(value))
            else:
                raise ValueError(f"Unsupported data type: {type(item)}")
            
            # Convert to target timezone if specified
            if target_tz:
                point = point.to_timezone(target_tz)
            
            points.append(point)
        
        # Sort points by timestamp
        return sorted(points, key=lambda x: x.timestamp)
    
    def detect_anomalies(self, data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                         method: AnomalyDetectorType = AnomalyDetectorType.Z_SCORE,
                         threshold: Optional[float] = None,
                         timezone: Optional[str] = None,
                         **detector_kwargs) -> List[AnomalyDetectionResult]:
        """
        Detect anomalies in time series data.
        
        Args:
            data: List of time series points or tuples (timestamp, value)
            method: Anomaly detection method to use
            threshold: Custom threshold for anomaly detection
            timezone: Target timezone for all points
            detector_kwargs: Additional parameters for the specific detector
            
        Returns:
            List of anomaly detection results
        """
        # Prepare data
        points = self._prepare_data(data, timezone)
        
        # Get detector and configure it
        detector = self._detectors.get(method)
        if not detector:
            raise ValueError(f"Unsupported detection method: {method}")
        
        # Set threshold if provided
        if threshold is not None:
            detector._threshold = threshold
        
        # Apply any additional detector-specific parameters
        for key, value in detector_kwargs.items():
            if hasattr(detector, f"_{key}"):
                setattr(detector, f"_{key}", value)
        
        # Detect anomalies
        return detector.detect(points)
    
    def predict(self, data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                horizon: int,
                model_type: PredictionModelType = PredictionModelType.LINEAR_REGRESSION,
                timezone: Optional[str] = None,
                **predictor_kwargs) -> List[TimeSeriesPoint]:
        """
        Predict future values in the time series.
        
        Args:
            data: List of time series points or tuples (timestamp, value)
            horizon: Number of future points to predict
            model_type: Type of prediction model to use
            timezone: Target timezone for all points
            predictor_kwargs: Additional parameters for the specific predictor
            
        Returns:
            List of predicted time series points
        """
        # Prepare data
        points = self._prepare_data(data, timezone)
        
        # Get or create predictor with custom parameters
        if predictor_kwargs:
            # Create a new predictor instance with custom parameters
            if model_type == PredictionModelType.LINEAR_REGRESSION and HAS_SKLEARN:
                predictor = LinearRegressionPredictor()
            elif model_type == PredictionModelType.PROPHET and HAS_PROPHET:
                predictor = ProphetPredictor(**predictor_kwargs)
            elif model_type == PredictionModelType.LSTM and HAS_PYTORCH and HAS_SKLEARN:
                predictor = LSTMPredictor(**predictor_kwargs)
            else:
                raise ValueError(f"Unsupported prediction model with custom parameters: {model_type}")
        else:
            # Use existing predictor
            predictor = self._predictors.get(model_type)
            if not predictor:
                raise ValueError(f"Unsupported prediction model: {model_type}")
        
        # Train and predict
        predictor.train(points)
        predictions = predictor.predict(horizon)
        
        # Ensure predictions are in the correct timezone
        if timezone or self._default_timezone:
            target_tz = timezone or self._default_timezone
            predictions = [p.to_timezone(target_tz) for p in predictions]
        
        return predictions
    
    def analyze_trends(self, data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                       timezone: Optional[str] = None) -> Dict[str, float]:
        """
        Analyze trends in the time series data.
        
        Args:
            data: List of time series points or tuples (timestamp, value)
            timezone: Target timezone for all points
            
        Returns:
            Dictionary with trend analysis metrics
        """
        # Prepare data
        points = self._prepare_data(data, timezone)
        
        # Calculate basic trend metrics
        if len(points) < 2:
            return {
                "trend_slope": 0.0,
                "percent_change": 0.0,
                "volatility": 0.0,
                "mean": 0.0,
                "median": 0.0,
                "min": 0.0,
                "max": 0.0,
                "data_points": 0
            }
        
        values = [p.value for p in points]
        values_array = np.array(values)
        
        # Calculate percent change
        first_value = values[0]
        last_value = values[-1]
        percent_change = ((last_value - first_value) / first_value * 100) if first_value != 0 else 0
        
        # Calculate volatility (standard deviation)
        volatility = np.std(values_array)
        
        # Calculate trend slope if sklearn is available
        trend_slope = 0.0
        if HAS_SKLEARN:
            timestamps = np.array([p.timestamp.timestamp() for p in points]).reshape(-1, 1)
            model = LinearRegression()
            model.fit(timestamps, values_array)
            trend_slope = model.coef_[0]
        
        # Calculate additional statistics
        stats = {
            "trend_slope": trend_slope,
            "percent_change": percent_change,
            "volatility": volatility,
            "mean": np.mean(values_array),
            "median": np.median(values_array),
            "min": np.min(values_array),
            "max": np.max(values_array),
            "data_points": len(points)
        }
        
        # Calculate seasonality metrics if enough data points
        if len(points) >= 24:  # At least a day of hourly data
            # Simple seasonality check using autocorrelation
            try:
                # Calculate daily seasonality (assuming hourly data)
                daily_lag = 24
                if len(values) > daily_lag:
                    daily_corr = np.corrcoef(values[:-daily_lag], values[daily_lag:])[0, 1]
                    stats["daily_seasonality"] = daily_corr
            except:
                pass
        
        return stats
    
    def resample(self, data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                 frequency: str = "D",
                 timezone: Optional[str] = None,
                 aggregation: str = "mean") -> List[TimeSeriesPoint]:
        """
        Resample time series data to a different frequency.
        
        Args:
            data: List of time series points or tuples (timestamp, value)
            frequency: Resampling frequency (e.g., 'H' for hourly, 'D' for daily)
            timezone: Target timezone for resampling
            aggregation: Aggregation method ('mean', 'sum', 'min', 'max')
            
        Returns:
            Resampled time series points
        """
        # Prepare data
        points = self._prepare_data(data, timezone)
        
        # Create DataFrame for resampling
        df = pd.DataFrame({
            'timestamp': [p.timestamp.datetime for p in points],
            'value': [p.value for p in points]
        })
        
        # Set timestamp as index
        df.set_index('timestamp', inplace=True)
        
        # Resample
        if aggregation == 'mean':
            resampled = df.resample(frequency).mean()
        elif aggregation == 'sum':
            resampled = df.resample(frequency).sum()
        elif aggregation == 'min':
            resampled = df.resample(frequency).min()
        elif aggregation == 'max':
            resampled = df.resample(frequency).max()
        else:
            raise ValueError(f"Unsupported aggregation method: {aggregation}")
        
        # Convert back to TimeSeriesPoint objects
        result = []
        for timestamp, row in resampled.iterrows():
            if pd.notna(row['value']):  # Skip NaN values
                result.append(TimeSeriesPoint(Arrow.fromdatetime(timestamp), row['value']))
        
        return result


# Create a global analyzer instance for convenience
_time_series_analyzer = TimeSeriesAnalyzer()


def detect_anomalies(data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                     method: AnomalyDetectorType = AnomalyDetectorType.Z_SCORE,
                     threshold: Optional[float] = None,
                     timezone: Optional[str] = None,
                     **detector_kwargs) -> List[AnomalyDetectionResult]:
    """
    Convenience function to detect anomalies in time series data.
    
    Args:
        data: List of time series points or tuples (timestamp, value)
        method: Anomaly detection method to use
        threshold: Custom threshold for anomaly detection
        timezone: Target timezone for all points
        detector_kwargs: Additional parameters for the specific detector
        
    Returns:
        List of anomaly detection results
    """
    return _time_series_analyzer.detect_anomalies(
        data, method, threshold, timezone, **detector_kwargs
    )


def predict(data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
            horizon: int,
            model_type: PredictionModelType = PredictionModelType.LINEAR_REGRESSION,
            timezone: Optional[str] = None,
            **predictor_kwargs) -> List[TimeSeriesPoint]:
    """
    Convenience function to predict future values in a time series.
    
    Args:
        data: List of time series points or tuples (timestamp, value)
        horizon: Number of future points to predict
        model_type: Type of prediction model to use
        timezone: Target timezone for all points
        predictor_kwargs: Additional parameters for the specific predictor
        
    Returns:
        List of predicted time series points
    """
    return _time_series_analyzer.predict(
        data, horizon, model_type, timezone, **predictor_kwargs
    )


def analyze_trends(data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
                   timezone: Optional[str] = None) -> Dict[str, float]:
    """
    Convenience function to analyze trends in time series data.
    
    Args:
        data: List of time series points or tuples (timestamp, value)
        timezone: Target timezone for all points
        
    Returns:
        Dictionary with trend analysis metrics
    """
    return _time_series_analyzer.analyze_trends(data, timezone)


def resample(data: List[Union[TimeSeriesPoint, Tuple[Arrow, float]]],
             frequency: str = "D",
             timezone: Optional[str] = None,
             aggregation: str = "mean") -> List[TimeSeriesPoint]:
    """
    Convenience function to resample time series data to a different frequency.
    
    Args:
        data: List of time series points or tuples (timestamp, value)
        frequency: Resampling frequency (e.g., 'H' for hourly, 'D' for daily)
        timezone: Target timezone for resampling
        aggregation: Aggregation method ('mean', 'sum', 'min', 'max')
        
    Returns:
        Resampled time series points
    """
    return _time_series_analyzer.resample(data, frequency, timezone, aggregation)
