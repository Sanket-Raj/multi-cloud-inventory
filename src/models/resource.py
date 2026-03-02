from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

class CloudResource(BaseModel):
    """Normalized cloud resource model."""
    resource_id: str
    resource_type: str  # e.g., 'vm', 'storage', 'iam_role', 'database'
    cloud_provider: str  # 'aws', 'gcp', 'azure'
    region: str
    name: str
    tags: Dict[str, str] = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    configuration: Dict[str, Any] = Field(default_factory=dict)  # cloud-specific details
    compliance_status: Dict[str, bool] = Field(default_factory=dict)  # rule_id -> pass/fail