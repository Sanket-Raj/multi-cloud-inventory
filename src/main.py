#!/usr/bin/env python3
import logging
import sys
import time
from datetime import datetime
from typing import List

from .collectors.aws import AWSCollector
from .collectors.gcp import GCPCollector
from .collectors.azure import AzureCollector
from .compliance.engine import ComplianceEngine
from .reporters.json import JSONReporter
from .reporters.slack import SlackReporter
from .reporters.metrics import MetricsExporter
from .utils.config import load_config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def collect_all(config):
    resources = []

    # AWS
    if 'aws' in config.get('clouds', {}):
        aws_cfg = config['clouds']['aws']
        collector = AWSCollector(
            accounts=aws_cfg.get('accounts', []),
            regions=aws_cfg.get('regions', ['us-east-1']),
            role_name=aws_cfg.get('role_name')
        )
        logger.info("Starting AWS collection...")
        aws_resources = collector.collect()
        logger.info(f"AWS collected {len(aws_resources)} resources")
        resources.extend(aws_resources)

    # GCP
    if 'gcp' in config.get('clouds', {}):
        gcp_cfg = config['clouds']['gcp']
        collector = GCPCollector(
            projects=gcp_cfg.get('projects', []),
            credentials_path=gcp_cfg.get('credentials_path')
        )
        logger.info("Starting GCP collection...")
        gcp_resources = collector.collect()
        logger.info(f"GCP collected {len(gcp_resources)} resources")
        resources.extend(gcp_resources)

    # Azure
    if 'azure' in config.get('clouds', {}):
        azure_cfg = config['clouds']['azure']
        collector = AzureCollector(
            subscriptions=azure_cfg.get('subscriptions', [])
        )
        logger.info("Starting Azure collection...")
        azure_resources = collector.collect()
        logger.info(f"Azure collected {len(azure_resources)} resources")
        resources.extend(azure_resources)

    return resources

def main():
    config = load_config()
    start_time = time.time()

    # Collect
    resources = collect_all(config)
    logger.info(f"Total resources collected: {len(resources)}")

    # Compliance evaluation
    engine = ComplianceEngine(config['compliance']['rules_path'])
    violations = engine.evaluate(resources)
    logger.info(f"Total violations: {len(violations)}")

    # Reporting
    reporters = config.get('reporters', {})
    if 'json' in reporters:
        json_reporter = JSONReporter(reporters['json'].get('output_path', 'report.json'))
        json_reporter.report(violations, resources)

    if 'slack' in reporters:
        slack_reporter = SlackReporter(
            webhook_url=reporters['slack']['webhook_url'],
            channel=reporters['slack'].get('channel', '#alerts')
        )
        slack_reporter.report_violations(violations)

    # Metrics
    if config.get('metrics', {}).get('enabled', False):
        metrics_exporter = MetricsExporter(port=config['metrics'].get('port', 8000))
        metrics_exporter.start()
        metrics_exporter.update(violations, resources)
        metrics_exporter.scan_duration.set(time.time() - start_time)
        metrics_exporter.last_success.set(time.time())

    logger.info("Scan completed successfully")

if __name__ == '__main__':
    main()