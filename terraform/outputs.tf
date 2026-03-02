output "namespace" {
  value = kubernetes_namespace.inventory.metadata[0].name
}