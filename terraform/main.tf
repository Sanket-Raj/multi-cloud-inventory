# Namespace
resource "kubernetes_namespace" "inventory" {
  metadata {
    name = "multi-cloud-inventory"
  }
}

# Service Account
resource "kubernetes_service_account" "inventory" {
  metadata {
    name      = "inventory-sa"
    namespace = kubernetes_namespace.inventory.metadata[0].name
  }
}

# Secret for Slack webhook (and optionally GitHub token)
resource "kubernetes_secret" "cloud_credentials" {
  metadata {
    name      = "cloud-credentials"
    namespace = kubernetes_namespace.inventory.metadata[0].name
  }

  data = {
    slack-webhook = var.slack_webhook_url
    # Add other secrets as needed (AWS keys, GCP SA, etc.) - better to use external secrets operator
  }

  type = "Opaque"
}

# ConfigMap for inventory config
resource "kubernetes_config_map" "inventory_config" {
  metadata {
    name      = "inventory-config"
    namespace = kubernetes_namespace.inventory.metadata[0].name
  }

  data = {
    "config.yaml" = file("${path.module}/../config.yaml")
    "rules.yaml"  = file("${path.module}/../src/compliance/rules.yaml")
  }
}

# CronJob (using the Docker image built from this repo)
resource "kubernetes_cron_job" "inventory" {
  metadata {
    name      = "multi-cloud-inventory"
    namespace = kubernetes_namespace.inventory.metadata[0].name
  }

  spec {
    schedule = "0 */6 * * *"  # every 6 hours
    job_template {
      metadata {}
      spec {
        template {
          metadata {}
          spec {
            service_account_name = kubernetes_service_account.inventory.metadata[0].name
            restart_policy       = "OnFailure"
            container {
              name  = "inventory"
              image = "your-registry/multi-cloud-inventory:latest"  # replace with your image
              env {
                name  = "CONFIG_PATH"
                value = "/app/config/config.yaml"
              }
              env {
                name  = "SLACK_WEBHOOK_URL"
                value_from {
                  secret_key_ref {
                    name = kubernetes_secret.cloud_credentials.metadata[0].name
                    key  = "slack-webhook"
                  }
                }
              }
              volume_mount {
                name       = "config"
                mount_path = "/app/config"
              }
              volume_mount {
                name       = "reports"
                mount_path = "/app/reports"
              }
            }
            volume {
              name = "config"
              config_map {
                name = kubernetes_config_map.inventory_config.metadata[0].name
              }
            }
            volume {
              name = "reports"
              empty_dir {}
            }
          }
        }
      }
    }
  }
}