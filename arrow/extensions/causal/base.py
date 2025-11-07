"""Base module for time series causal analysis."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd


class CausalAnalyzer(ABC):
    """Abstract base class for causal analyzers."""
    
    def __init__(self, data: pd.DataFrame, time_col: str, value_cols: List[str]):
        """Initialize the causal analyzer.
        
        Args:
            data: Time series data
            time_col: Name of the time column
            value_cols: List of value column names
        """
        self.data = data.copy()
        self.time_col = time_col
        self.value_cols = value_cols
        
        # Validate time column
        if time_col not in self.data.columns:
            raise ValueError(f"Time column '{time_col}' not found in data")
        
        # Validate value columns
        for col in value_cols:
            if col not in self.data.columns:
                raise ValueError(f"Value column '{col}' not found in data")
        
        # Convert time column to datetime
        self.data[time_col] = pd.to_datetime(self.data[time_col])
        
        # Sort data by time
        self.data.sort_values(by=time_col, inplace=True)
        self.data.reset_index(drop=True, inplace=True)
    
    @abstractmethod
    def detect_causality(self, **kwargs) -> Dict[str, Any]:
        """Detect causal relationships in the time series data.
        
        Returns:
            Dictionary containing causal analysis results
        """
        pass
    
    @abstractmethod
    def visualize_causality(self, results: Dict[str, Any], **kwargs) -> Any:
        """Visualize causal relationships.
        
        Args:
            results: Causal analysis results
            
        Returns:
            Visualization object
        """
        pass


class GrangerCausalityAnalyzer(CausalAnalyzer):
    """Granger causality analyzer."""
    
    def __init__(self, data: pd.DataFrame, time_col: str, value_cols: List[str]):
        super().__init__(data, time_col, value_cols)
        
        try:
            from statsmodels.tsa.stattools import grangercausalitytests
            self.grangercausalitytests = grangercausalitytests
        except ImportError:
            raise ImportError("statsmodels library is required for Granger causality analysis")
    
    def detect_causality(self, max_lag: int = 2, test: str = "ssr_ftest", **kwargs) -> Dict[str, Any]:
        """Detect Granger causality.
        
        Args:
            max_lag: Maximum lag to test
            test: Type of test to use
            
        Returns:
            Dictionary containing Granger causality results
        """
        results = {}
        
        # Test all pairs
        for i, col1 in enumerate(self.value_cols):
            for j, col2 in enumerate(self.value_cols):
                if i == j:
                    continue
                
                pair_key = f"{col1}->{col2}"
                
                # Prepare data for Granger test
                test_data = self.data[[col2, col1]]  # [target, predictor]
                
                try:
                    granger_result = self.grangercausalitytests(
                        test_data, max_lag, verbose=False
                    )
                    
                    # Extract results for each lag
                    lag_results = {}
                    for lag in range(1, max_lag + 1):
                        lag_result = granger_result[lag][0][test]
                        lag_results[lag] = {
                            "F-statistic": lag_result[0],
                            "p-value": lag_result[1],
                            "df": lag_result[2]
                        }
                    
                    results[pair_key] = lag_results
                except Exception as e:
                    results[pair_key] = {"error": str(e)}
        
        return {
            "method": "granger",
            "max_lag": max_lag,
            "test_type": test,
            "results": results
        }
    
    def visualize_causality(self, results: Dict[str, Any], **kwargs) -> Any:
        """Visualize Granger causality results."""
        try:
            import matplotlib.pyplot as plt
            import seaborn as sns
        except ImportError:
            raise ImportError("matplotlib and seaborn are required for visualization")
        
        # Extract p-values for heatmap
        pairs = list(results["results"].keys())
        lags = list(results["results"][pairs[0]].keys())
        
        pvalue_matrix = np.zeros((len(pairs), len(lags)))
        
        for i, pair in enumerate(pairs):
            for j, lag in enumerate(lags):
                pvalue = results["results"][pair][lag]["p-value"]
                pvalue_matrix[i, j] = pvalue
        
        # Create heatmap
        plt.figure(figsize=(10, 8))
        sns.heatmap(
            pvalue_matrix,
            annot=True,
            xticklabels=[f"Lag {lag}" for lag in lags],
            yticklabels=pairs,
            cmap="coolwarm_r",
            center=0.05,
            cbar_kws={"label": "p-value"}
        )
        plt.title("Granger Causality p-values")
        plt.tight_layout()
        
        return plt


class CausalResult:
    """Class to represent causal analysis results."""
    
    def __init__(self, method: str, results: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None):
        self.method = method
        self.results = results
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert results to dictionary."""
        return {
            "method": self.method,
            "results": self.results,
            "metadata": self.metadata
        }
    
    def __str__(self) -> str:
        return f"CausalResult(method={self.method}, results={self.results})


class CausalAnalysisPipeline:
    """Pipeline for causal analysis."""
    
    def __init__(self):
        self.analyzers = []
    
    def add_analyzer(self, analyzer: CausalAnalyzer) -> None:
        """Add an analyzer to the pipeline."""
        self.analyzers.append(analyzer)
    
    def run(self, **kwargs) -> List[CausalResult]:
        """Run all analyzers in the pipeline."""
        results = []
        
        for analyzer in self.analyzers:
            result_dict = analyzer.detect_causality(**kwargs)
            result = CausalResult(
                method=result_dict["method"],
                results=result_dict["results"],
                metadata={k: v for k, v in result_dict.items() if k not in ["method", "results"]}
            )
            results.append(result)
        
        return results
