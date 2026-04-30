"""
Azure Anomaly Detector Integration
"""

import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class AzureConfig:
    """Manage Azure configuration"""
    
    def __init__(self, config_file=None):
        """
        Initialize Azure config
        Args:
            config_file: Path to config JSON file
        """
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self):
        """Load Azure config from file"""
        if self.config_file and Path(self.config_file).exists():
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading config: {e}")
        
        return {
            'endpoint': None,
            'api_key': None,
            'resource_name': None
        }
    
    def save_config(self, endpoint=None, api_key=None, resource_name=None):
        """
        Save Azure config
        Args:
            endpoint: API endpoint
            api_key: API key
            resource_name: Resource name
        """
        config = {
            'endpoint': endpoint or self.config.get('endpoint'),
            'api_key': api_key or self.config.get('api_key'),
            'resource_name': resource_name or self.config.get('resource_name')
        }
        
        if self.config_file:
            Path(self.config_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            logger.info(f"Config saved to {self.config_file}")
        
        self.config = config
        return config


class ExperimentLogger:
    """Log experiment metadata and results"""
    
    def __init__(self, log_file=None):
        """
        Initialize experiment logger
        Args:
            log_file: Path to experiment log JSON file
        """
        self.log_file = log_file
        self.experiment = {
            'experiment_name': 'Procurement Markup Detection - MVP',
            'date': None,
            'method': 'Anomaly Detection via Azure API',
            'parameters': {},
            'results': {},
            'notes': []
        }
    
    def set_metadata(self, **kwargs):
        """Set experiment metadata"""
        for key, value in kwargs.items():
            if key in self.experiment:
                self.experiment[key] = value
    
    def set_parameters(self, **kwargs):
        """Set model parameters"""
        self.experiment['parameters'].update(kwargs)
    
    def set_results(self, **kwargs):
        """Set experiment results"""
        self.experiment['results'].update(kwargs)
    
    def add_note(self, note):
        """Add note to experiment log"""
        self.experiment['notes'].append(note)
    
    def save(self):
        """Save experiment log to file"""
        if self.log_file:
            Path(self.log_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, 'w') as f:
                json.dump(self.experiment, f, indent=2, ensure_ascii=False, default=str)
            logger.info(f"Experiment log saved to {self.log_file}")
        
        return self.experiment
    
    def to_dict(self):
        """Get experiment as dictionary"""
        return self.experiment


# Template configurations
CONFIG_TEMPLATE = {
    "endpoint": "https://YOUR_REGION.api.cognitive.microsoft.com/",
    "api_key": "YOUR_API_KEY",
    "resource_name": "YOUR_RESOURCE_NAME"
}

EXPERIMENT_LOG_TEMPLATE = {
    "experiment_name": "Procurement Markup Detection - MVP",
    "date": "2026-04-30",
    "method": "Anomaly Detection",
    "parameters": {
        "markup_threshold_high": 50,
        "markup_threshold_medium": 30,
        "zscore_threshold": 2.5,
        "similarity_threshold": 70
    },
    "results": {
        "total_items_analyzed": 0,
        "high_risk_count": 0,
        "high_risk_pct": 0,
        "medium_risk_count": 0,
        "medium_risk_pct": 0,
        "low_risk_count": 0,
        "low_risk_pct": 0,
        "total_procurement_value": 0,
        "total_market_value": 0,
        "potential_savings": 0,
        "average_markup_pct": 0,
        "flagged_items_count": 0
    },
    "notes": [
        "MVP implementation using local anomaly detection",
        "Tokopedia scraping with fuzzy matching",
        "Mark percentage calculation and risk flagging"
    ]
}


if __name__ == "__main__":
    # Example: Create config template
    with open('config_template.json', 'w') as f:
        json.dump(CONFIG_TEMPLATE, f, indent=2)
    
    # Example: Create experiment log template
    with open('experiment_log_template.json', 'w') as f:
        json.dump(EXPERIMENT_LOG_TEMPLATE, f, indent=2)
    
    print("Template files created")
