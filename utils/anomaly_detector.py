"""
Anomaly Detection Module
Detects markup anomalies in procurement prices
"""

import pandas as pd
import numpy as np
from scipy import stats


class MarkupDetector:
    """Detect procurement markup anomalies"""
    
    def __init__(self, high_risk_threshold=50, medium_risk_threshold=30):
        """
        Initialize detector
        Args:
            high_risk_threshold: Markup % for HIGH risk
            medium_risk_threshold: Markup % for MEDIUM risk
        """
        self.high_risk_threshold = high_risk_threshold
        self.medium_risk_threshold = medium_risk_threshold
    
    def calculate_markup_percentage(self, procurement_price, market_price):
        """
        Calculate markup percentage
        Args:
            procurement_price: Government procurement price
            market_price: Market/Tokopedia price
        Returns:
            Markup percentage
        """
        if market_price <= 0:
            return 0
        
        markup = ((procurement_price - market_price) / market_price) * 100
        return markup
    
    def flag_risk_level(self, markup_pct):
        """
        Flag risk level based on markup %
        Args:
            markup_pct: Markup percentage
        Returns:
            Risk level string: 'HIGH', 'MEDIUM', 'LOW'
        """
        if markup_pct > self.high_risk_threshold:
            return 'HIGH'
        elif markup_pct > self.medium_risk_threshold:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def calculate_zscore(self, values):
        """
        Calculate Z-scores for outlier detection
        Args:
            values: Array of numeric values
        Returns:
            Array of Z-scores
        """
        return stats.zscore(values, nan_policy='omit')
    
    def detect_anomalies(self, merged_df):
        """
        Detect markup anomalies in merged procurement + market price data
        Args:
            merged_df: DataFrame with procurement_price and tokopedia_price columns
        Returns:
            DataFrame with anomaly detection results
        """
        df = merged_df.copy()
        
        # Calculate markup %
        df['markup_pct'] = df.apply(
            lambda row: self.calculate_markup_percentage(
                row.get('procurement_price', 0),
                row.get('tokopedia_price', 1)
            ),
            axis=1
        )
        
        # Flag risk levels
        df['risk_level'] = df['markup_pct'].apply(self.flag_risk_level)
        
        # Calculate Z-scores for additional outlier detection
        df['zscore_markup'] = self.calculate_zscore(df['markup_pct'].fillna(0))
        
        # Flag statistical outliers
        df['is_statistical_outlier'] = np.abs(df['zscore_markup']) > 2.5
        
        # Combine risk assessment
        df['anomaly_flag'] = (df['risk_level'].isin(['HIGH', 'MEDIUM'])) | df['is_statistical_outlier']
        
        return df
    
    def generate_summary(self, anomaly_df):
        """
        Generate summary statistics
        Args:
            anomaly_df: DataFrame with anomaly detection results
        Returns:
            Dictionary with summary stats
        """
        total_items = len(anomaly_df)
        high_risk = len(anomaly_df[anomaly_df['risk_level'] == 'HIGH'])
        medium_risk = len(anomaly_df[anomaly_df['risk_level'] == 'MEDIUM'])
        low_risk = len(anomaly_df[anomaly_df['risk_level'] == 'LOW'])
        
        # Calculate savings potential
        anomaly_df['potential_savings'] = (
            anomaly_df['procurement_price'] - anomaly_df['tokopedia_price']
        ).clip(lower=0)
        
        total_savings = anomaly_df['potential_savings'].sum()
        avg_markup = anomaly_df['markup_pct'].mean()
        
        return {
            'total_items': total_items,
            'high_risk_count': high_risk,
            'high_risk_pct': (high_risk / total_items * 100) if total_items > 0 else 0,
            'medium_risk_count': medium_risk,
            'medium_risk_pct': (medium_risk / total_items * 100) if total_items > 0 else 0,
            'low_risk_count': low_risk,
            'low_risk_pct': (low_risk / total_items * 100) if total_items > 0 else 0,
            'total_procurement_value': anomaly_df['procurement_price'].sum(),
            'total_market_value': anomaly_df['tokopedia_price'].sum(),
            'potential_savings': int(total_savings),
            'average_markup_pct': round(avg_markup, 2),
            'flagged_items_count': len(anomaly_df[anomaly_df['anomaly_flag']])
        }
    
    def get_top_markup_items(self, anomaly_df, n=10):
        """
        Get top n items with highest markup
        Args:
            anomaly_df: DataFrame with anomaly detection results
            n: Number of top items to return
        Returns:
            DataFrame with top markup items
        """
        return anomaly_df.nlargest(n, 'markup_pct')[
            ['procurement_item', 'tokopedia_item_name', 'procurement_price', 
             'tokopedia_price', 'markup_pct', 'risk_level']
        ]
    
    def get_high_risk_suppliers(self, anomaly_df):
        """
        Get suppliers with consistently high markup
        Args:
            anomaly_df: DataFrame with anomaly detection results
        Returns:
            DataFrame with supplier analysis
        """
        if 'supplier' not in anomaly_df.columns:
            return pd.DataFrame()
        
        supplier_analysis = anomaly_df.groupby('supplier').agg({
            'markup_pct': ['mean', 'max', 'count'],
            'procurement_price': 'sum',
            'risk_level': lambda x: (x == 'HIGH').sum()
        }).round(2)
        
        supplier_analysis.columns = [
            'avg_markup_pct', 'max_markup_pct', 'items_count',
            'total_value', 'high_risk_items'
        ]
        
        return supplier_analysis.sort_values('avg_markup_pct', ascending=False)


class AzureAnomalyDetector:
    """Wrapper for Azure Anomaly Detector API"""
    
    def __init__(self, endpoint, api_key):
        """
        Initialize Azure detector
        Args:
            endpoint: Azure Anomaly Detector endpoint
            api_key: Azure API key
        """
        self.endpoint = endpoint
        self.api_key = api_key
    
    def detect_anomalies_azure(self, time_series_data):
        """
        Send time series to Azure Anomaly Detector
        Args:
            time_series_data: List of values to analyze
        Returns:
            Detection results from Azure
        """
        try:
            import requests
            headers = {
                'Content-Type': 'application/json',
                'Ocp-Apim-Subscription-Key': self.api_key
            }
            
            # Prepare data
            body = {
                'series': [{'value': float(v)} for v in time_series_data],
                'sensitivity': 95
            }
            
            # Call API
            response = requests.post(
                f"{self.endpoint}/anomalydetector/v1.1/detect",
                headers=headers,
                json=body,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Azure API error: {response.status_code}")
                return None
        
        except Exception as e:
            print(f"Error calling Azure: {e}")
            return None


if __name__ == "__main__":
    # Example usage
    detector = MarkupDetector(high_risk_threshold=50, medium_risk_threshold=30)
    
    # Create sample data
    sample_data = pd.DataFrame({
        'procurement_item': ['Buku A', 'Buku B', 'Webcam'],
        'procurement_price': [100000, 80000, 1500000],
        'tokopedia_price': [50000, 60000, 900000]
    })
    
    # Detect anomalies
    results = detector.detect_anomalies(sample_data)
    print(results)
    
    # Get summary
    summary = detector.generate_summary(results)
    print(f"\nSummary: {summary}")
