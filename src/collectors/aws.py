import boto3
from botocore.exceptions import ClientError
import logging
from typing import List
from datetime import datetime
from .base import BaseCollector
from ..models.resource import CloudResource

logger = logging.getLogger(__name__)

class AWSCollector(BaseCollector):
    def __init__(self, accounts: List[str], regions: List[str], role_name: str = None):
        self.accounts = accounts
        self.regions = regions
        self.role_name = role_name

    def _assume_role(self, account_id: str) -> boto3.Session:
        """Assume IAM role in target account."""
        if not self.role_name:
            return boto3.Session()  # use default credentials (for testing)
        sts = boto3.client('sts')
        role_arn = f"arn:aws:iam::{account_id}:role/{self.role_name}"
        response = sts.assume_role(
            RoleArn=role_arn,
            RoleSessionName="MultiCloudInventory"
        )
        credentials = response['Credentials']
        return boto3.Session(
            aws_access_key_id=credentials['AccessKeyId'],
            aws_secret_access_key=credentials['SecretAccessKey'],
            aws_session_token=credentials['SessionToken']
        )

    def collect(self) -> List[CloudResource]:
        resources = []
        for account in self.accounts:
            try:
                session = self._assume_role(account) if self.role_name else boto3.Session()
            except Exception as e:
                logger.error(f"Failed to assume role for account {account}: {e}")
                continue

            for region in self.regions:
                resources.extend(self._collect_ec2(session, account, region))
                resources.extend(self._collect_s3(session, account, region))
                resources.extend(self._collect_iam(session, account, region))
        return resources

    def _collect_ec2(self, session: boto3.Session, account: str, region: str) -> List[CloudResource]:
        ec2 = session.client('ec2', region_name=region)
        resources = []
        try:
            paginator = ec2.get_paginator('describe_instances')
            for page in paginator.paginate():
                for reservation in page['Reservations']:
                    for instance in reservation['Instances']:
                        # Extract tags
                        tags = {t['Key']: t['Value'] for t in instance.get('Tags', [])}
                        created_at = instance.get('LaunchTime')
                        resource = CloudResource(
                            resource_id=instance['InstanceId'],
                            resource_type='vm',
                            cloud_provider='aws',
                            region=region,
                            name=tags.get('Name', instance['InstanceId']),
                            tags=tags,
                            created_at=created_at,
                            configuration={
                                'instance_type': instance['InstanceType'],
                                'state': instance['State']['Name'],
                                'public_ip': instance.get('PublicIpAddress'),
                                'private_ip': instance.get('PrivateIpAddress'),
                                'vpc_id': instance.get('VpcId'),
                                'subnet_id': instance.get('SubnetId')
                            }
                        )
                        resources.append(resource)
        except ClientError as e:
            logger.error(f"EC2 collection error in {region}: {e}")
        return resources

    def _collect_s3(self, session: boto3.Session, account: str, region: str) -> List[CloudResource]:
        # S3 is global, but we'll treat it as a special case (only list from one region, e.g., us-east-1)
        if region != 'us-east-1':
            return []
        s3 = session.client('s3')
        resources = []
        try:
            buckets = s3.list_buckets()
            for bucket in buckets['Buckets']:
                bucket_name = bucket['Name']
                created_at = bucket['CreationDate']
                # Get bucket location
                try:
                    location = s3.get_bucket_location(Bucket=bucket_name)
                    bucket_region = location.get('LocationConstraint', 'us-east-1')
                except:
                    bucket_region = 'unknown'
                # Get bucket encryption
                try:
                    encryption = s3.get_bucket_encryption(Bucket=bucket_name)
                    encrypted = True
                except:
                    encrypted = False
                # Get public access block
                try:
                    public_access = s3.get_public_access_block(Bucket=bucket_name)
                    public_blocked = True
                except:
                    public_blocked = False
                # Get bucket ACL
                try:
                    acl = s3.get_bucket_acl(Bucket=bucket_name)
                    public_read = any(
                        grant.get('Grantee', {}).get('URI') == 'http://acs.amazonaws.com/groups/global/AllUsers'
                        for grant in acl['Grants']
                    )
                except:
                    public_read = False

                # Get bucket tags
                try:
                    tagging = s3.get_bucket_tagging(Bucket=bucket_name)
                    tags = {t['Key']: t['Value'] for t in tagging['TagSet']}
                except:
                    tags = {}

                resource = CloudResource(
                    resource_id=bucket_name,
                    resource_type='storage',
                    cloud_provider='aws',
                    region=bucket_region,
                    name=bucket_name,
                    tags=tags,
                    created_at=created_at,
                    configuration={
                        'encryption_enabled': encrypted,
                        'public_access_blocked': public_blocked,
                        'public_read': public_read,
                    }
                )
                resources.append(resource)
        except ClientError as e:
            logger.error(f"S3 collection error: {e}")
        return resources

    def _collect_iam(self, session: boto3.Session, account: str, region: str) -> List[CloudResource]:
        # IAM is global, collect once per account
        if region != 'us-east-1':
            return []
        iam = session.client('iam')
        resources = []
        try:
            paginator = iam.get_paginator('list_roles')
            for page in paginator.paginate():
                for role in page['Roles']:
                    # Get attached policies
                    attached_policies = []
                    try:
                        policies_paginator = iam.get_paginator('list_attached_role_policies')
                        for policy_page in policies_paginator.paginate(RoleName=role['RoleName']):
                            attached_policies.extend([p['PolicyName'] for p in policy_page['AttachedPolicies']])
                    except:
                        pass
                    resource = CloudResource(
                        resource_id=role['RoleId'],
                        resource_type='iam_role',
                        cloud_provider='aws',
                        region='global',
                        name=role['RoleName'],
                        tags={},  # IAM roles don't always have tags easily accessible
                        created_at=role.get('CreateDate'),
                        configuration={
                            'attached_policies': attached_policies,
                            'assume_role_policy': role.get('AssumeRolePolicyDocument', {})
                        }
                    )
                    resources.append(resource)
        except ClientError as e:
            logger.error(f"IAM collection error: {e}")
        return resources