import yaml
import os
from typing import Dict, Any

def load_config(path: str = None) -> Dict[str, Any]:
    """Load configuration from YAML file and environment variables."""
    if path is None:
        path = os.environ.get('CONFIG_PATH', 'config.yaml')
    with open(path, 'r') as f:
        config = yaml.safe_load(f)

    # Override with environment variables (simple example)
    if 'SLACK_WEBHOOK_URL' in os.environ:
        config['reporters']['slack']['webhook_url'] = os.environ['SLACK_WEBHOOK_URL']
    return config