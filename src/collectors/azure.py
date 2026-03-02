from azure.identity import DefaultAzureCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.storage import StorageManagementClient
import logging
from typing import List
from datetime import datetime
from .base import BaseCollector
from ..models.resource import CloudResource

logger = logging.getLogger(__name__)

class AzureCollector(BaseCollector):
    def __init__(self, subscriptions: List[str], credential=None):
        self.subscriptions = subscriptions
        self.credential = credential or DefaultAzureCredential()

    def collect(self) -> List[CloudResource]:
        resources = []
        for subscription in self.subscriptions:
            resources.extend(self._collect_vms(subscription))
            resources.extend(self._collect_storage(subscription))
        return resources

    def _collect_vms(self, subscription: str) -> List[CloudResource]:
        compute_client = ComputeManagementClient(self.credential, subscription)
        resources = []
        try:
            # List VMs in all regions
            vms = compute_client.virtual_machines.list_all()
            for vm in vms:
                # Extract tags
                tags = vm.tags or {}
                created_at = None  # Azure doesn't provide creation timestamp directly
                # Get location
                region = vm.location
                # Get network profile (simplified)
                network_interfaces = []
                if vm.network_profile and vm.network_profile.network_interfaces:
                    for nic_ref in vm.network_profile.network_interfaces:
                        network_interfaces.append(nic_ref.id)

                resource = CloudResource(
                    resource_id=vm.id,
                    resource_type='vm',
                    cloud_provider='azure',
                    region=region,
                    name=vm.name,
                    tags=tags,
                    created_at=created_at,
                    configuration={
                        'vm_size': vm.hardware_profile.vm_size,
                        'os_type': vm.storage_profile.os_disk.os_type,
                        'network_interfaces': network_interfaces,
                        'provisioning_state': vm.provisioning_state
                    }
                )
                resources.append(resource)
        except Exception as e:
            logger.error(f"Azure VM collection error for subscription {subscription}: {e}")
        return resources

    def _collect_storage(self, subscription: str) -> List[CloudResource]:
        storage_client = StorageManagementClient(self.credential, subscription)
        resources = []
        try:
            accounts = storage_client.storage_accounts.list()
            for acc in accounts:
                tags = acc.tags or {}
                # Check if public access is allowed (simplified: default network rule action)
                public_access = (acc.network_rule_set and acc.network_rule_set.default_action == "Allow") or False
                # Encryption
                encryption_enabled = acc.encryption and acc.encryption.services and acc.encryption.services.blob and acc.encryption.services.blob.enabled

                resource = CloudResource(
                    resource_id=acc.id,
                    resource_type='storage',
                    cloud_provider='azure',
                    region=acc.location,
                    name=acc.name,
                    tags=tags,
                    created_at=None,  # creation time not directly available
                    configuration={
                        'encryption_enabled': encryption_enabled,
                        'public_access': public_access,
                        'sku': acc.sku.name,
                        'kind': acc.kind
                    }
                )
                resources.append(resource)
        except Exception as e:
            logger.error(f"Azure storage collection error for subscription {subscription}: {e}")
        return resources