import yaml
import logging
from datetime import datetime
from typing import List, Dict
from ..models.resource import CloudResource

logger = logging.getLogger(__name__)

class ComplianceEngine:
    def __init__(self, rules_path: str):
        with open(rules_path, 'r') as f:
            data = yaml.safe_load(f)
        self.rules = data.get('rules', [])

    def evaluate(self, resources: List[CloudResource]) -> List[Dict]:
        """
        Evaluate resources against rules.
        Returns a list of violations: each is a dict with resource, rule, and timestamp.
        """
        violations = []
        for resource in resources:
            resource.compliance_status = {}
            for rule in self.rules:
                if rule['cloud_provider'] != resource.cloud_provider:
                    continue
                if rule['resource_type'] != resource.resource_type:
                    continue
                # Evaluate condition using a safe method (simple eval of configuration dict)
                passed = self._evaluate_condition(rule['condition'], resource.configuration)
                resource.compliance_status[rule['id']] = passed
                if not passed:
                    violations.append({
                        'resource': resource,
                        'rule': rule,
                        'timestamp': datetime.utcnow().isoformat()
                    })
        return violations

    def _evaluate_condition(self, condition: str, config: Dict) -> bool:
        """
        Safely evaluate a condition string against config dict.
        Example condition: "configuration.public_access_blocked == True"
        We'll parse using a simple expression evaluator (for demo, use eval with restricted globals).
        In production, use a proper expression parser like 'simpleeval'.
        """
        # Restrict builtins to None for safety
        allowed_names = {"configuration": config, "True": True, "False": False}
        try:
            # Replace "configuration." with "config['']" pattern? Simpler: just eval with config as variable
            # We'll create a local namespace with config
            code = compile(condition, '<string>', 'eval')
            for name in code.co_names:
                if name not in allowed_names:
                    raise NameError(f"Expression contains forbidden name: {name}")
            result = eval(condition, {"__builtins__": {}}, allowed_names)
            return bool(result)
        except Exception as e:
            logger.error(f"Condition evaluation failed for '{condition}': {e}")
            return False