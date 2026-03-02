terraform {
  required_version = ">= 1.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    # Add GCP and Azure providers if needed for IAM
  }
}

provider "kubernetes" {
  config_path = var.kubeconfig_path
}

provider "aws" {
  region = var.aws_region
}