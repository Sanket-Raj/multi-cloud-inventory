from google.cloud import resource_manager, compute_v1
from google.oauth2 import service_account
import logging
from typing import List
from datetime import datetime
from .base import BaseCollector
from ..models.resource import CloudResource

logger = logging.getLogger(__name__)

class GCPCollector(BaseCollector):
    def __init__(self, projects: List[str], credentials_path: str = None):
        self.projects = projects
        if credentials_path:
            self.credentials = service_account.Credentials.from_service_account_file(credentials_path)
        else:
            self.credentials = None  # use default ADC

    def collect(self) -> List[CloudResource]:
        resources = []
        for project in self.projects:
            resources.extend(self._collect_compute(project))
            resources.extend(self._collect_storage(project))
        return resources

    def _collect_compute(self, project: str) -> List[CloudResource]:
        client = compute_v1.InstancesClient(credentials=self.credentials)
        resources = []
        try:
            # List instances across all zones (we'll iterate regions via zones)
            request = compute_v1.AggregatedListInstancesRequest()
            request.project = project
            agg_result = client.aggregated_list(request=request)
            for zone, response in agg_result:
                if response.instances:
                    for instance in response.instances:
                        # Extract tags (labels)
                        tags = instance.labels
                        creation_timestamp = instance.creation_timestamp
                        # Convert to datetime
                        created_at = datetime.fromisoformat(creation_timestamp.replace('Z', '+00:00')) if creation_timestamp else None
                        # Determine region from zone
                        region = '/'.join(zone.split('/')[:-1])  # e.g., zones/us-central1-a -> us-central1

                        resource = CloudResource(
                            resource_id=instance.name,
                            resource_type='vm',
                            cloud_provider='gcp',
                            region=region,
                            name=instance.name,
                            tags=tags,
                            created_at=created_at,
                            configuration={
                                'machine_type': instance.machine_type.split('/')[-1],
                                'status': instance.status,
                                'network_interfaces': [{'network': ni.network, 'ip': ni.network_i_p} for ni in instance.network_interfaces]
                            }
                        )
                        resources.append(resource)
        except Exception as e:
            logger.error(f"GCP compute collection error for project {project}: {e}")
        return resources

    def _collect_storage(self, project: str) -> List[CloudResource]:
        from google.cloud import storage
        client = storage.Client(project=project, credentials=self.credentials)
        resources = []
        try:
            buckets = client.list_buckets()
            for bucket in buckets:
                # Get IAM policy to check public access
                policy = bucket.get_iam_policy()
                public_read = any(
                    binding['role'] == 'roles/storage.objectViewer' and
                    'allUsers' in binding['members']
                    for binding in policy.bindings
                )
                # Get encryption
                encryption = bucket.encryption
                tags = bucket.labels or {}
                resource = CloudResource(
                    resource_id=bucket.name,
                    resource_type='storage',
                    cloud_provider='gcp',
                    region=bucket.location,
                    name=bucket.name,
                    tags=tags,
                    created_at=bucket.time_created,
                    configuration={
                        'encryption_enabled': encryption is not None,
                        'public_read': public_read,
                        'storage_class': bucket.storage_class
                    }
                )
                resources.append(resource)
        except Exception as e:
            logger.error(f"GCP storage collection error for project {project}: {e}")
        return resources