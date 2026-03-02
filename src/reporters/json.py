import json
from typing import List, Dict
from datetime import datetime

class JSONReporter:
    def __init__(self, output_path: str = None):
        self.output_path = output_path

    def report(self, violations: List[Dict], resources: List):
        report_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_resources": len(resources),
            "total_violations": len(violations),
            "violations": []
        }
        for v in violations:
            report_data["violations"].append({
                "resource_id": v['resource'].resource_id,
                "resource_name": v['resource'].name,
                "cloud_provider": v['resource'].cloud_provider,
                "resource_type": v['resource'].resource_type,
                "rule_id": v['rule']['id'],
                "rule_name": v['rule']['name'],
                "severity": v['rule']['severity'],
                "remediation": v['rule']['remediation'],
                "timestamp": v['timestamp']
            })
        json_output = json.dumps(report_data, indent=2, default=str)
        if self.output_path:
            with open(self.output_path, 'w') as f:
                f.write(json_output)
        return json_output