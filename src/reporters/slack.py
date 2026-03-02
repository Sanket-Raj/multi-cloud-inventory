import slack_sdk
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class SlackReporter:
    def __init__(self, webhook_url: str, channel: str = "#alerts"):
        self.webhook_url = webhook_url
        self.channel = channel
        self.client = slack_sdk.WebhookClient(webhook_url)

    def report_violations(self, violations: List[Dict]):
        if not violations:
            # Optionally send an "all clear" message
            return

        # Group by severity
        high = [v for v in violations if v['rule']['severity'] == 'HIGH']
        critical = [v for v in violations if v['rule']['severity'] == 'CRITICAL']
        medium = [v for v in violations if v['rule']['severity'] == 'MEDIUM']

        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "🚨 Compliance Violations Detected"}
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Total:* {len(violations)} violations\n*Critical:* {len(critical)} *High:* {len(high)} *Medium:* {len(medium)}"}
            },
            {"type": "divider"}
        ]

        # Show top 10 most severe
        sorted_violations = sorted(violations, key=lambda v: {'CRITICAL':0, 'HIGH':1, 'MEDIUM':2}[v['rule']['severity']])
        for v in sorted_violations[:10]:
            resource = v['resource']
            rule = v['rule']
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{rule['name']}*\nResource: `{resource.resource_id}` ({resource.cloud_provider})\nSeverity: *{rule['severity']}*\nRemediation: {rule['remediation']}"
                }
            })

        try:
            response = self.client.send(blocks=blocks)
            if response.status_code != 200:
                logger.error(f"Slack send failed: {response.body}")
        except Exception as e:
            logger.error(f"Slack error: {e}")