from prometheus_client import Gauge, Counter, start_http_server
import threading
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class MetricsExporter:
    def __init__(self, port: int = 8000):
        self.port = port
        self.violations_gauge = Gauge(
            'compliance_violations_total',
            'Total number of compliance violations',
            ['cloud_provider', 'severity', 'rule_id']
        )
        self.resource_count_gauge = Gauge(
            'cloud_resources_total',
            'Total number of cloud resources by type',
            ['cloud_provider', 'resource_type']
        )
        self.scan_duration = Gauge('scan_duration_seconds', 'Duration of last scan')
        self.last_success = Gauge('last_successful_scan_timestamp', 'Timestamp of last successful scan')

    def start(self):
        threading.Thread(target=start_http_server, args=(self.port,), daemon=True).start()
        logger.info(f"Metrics exporter started on port {self.port}")

    def update(self, violations: List[Dict], resources: List):
        # Reset gauges
        self.violations_gauge.clear()
        self.resource_count_gauge.clear()

        # Count violations
        counts = {}
        for v in violations:
            provider = v['resource'].cloud_provider
            severity = v['rule']['severity']
            rule_id = v['rule']['id']
            key = (provider, severity, rule_id)
            counts[key] = counts.get(key, 0) + 1

        for (provider, severity, rule_id), count in counts.items():
            self.violations_gauge.labels(
                cloud_provider=provider,
                severity=severity,
                rule_id=rule_id
            ).set(count)

        # Count resources by type
        type_counts = {}
        for r in resources:
            key = (r.cloud_provider, r.resource_type)
            type_counts[key] = type_counts.get(key, 0) + 1

        for (provider, rtype), count in type_counts.items():
            self.resource_count_gauge.labels(
                cloud_provider=provider,
                resource_type=rtype
            ).set(count)