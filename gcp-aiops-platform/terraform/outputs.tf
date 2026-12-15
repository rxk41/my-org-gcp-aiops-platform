output "orchestrator_uri" {
  value = google_cloud_run_v2_service.orchestrator.uri
}

output "api_gateway_hostname" {
  value = var.enable_api_gateway ? google_api_gateway_gateway.aiops_gateway[0].default_hostname : "disabled"
}

output "gke_cluster_name" {
  value = var.enable_gke ? google_container_cluster.primary[0].name : "disabled"
}

output "wif_provider" {
  value = google_iam_workload_identity_pool_provider.github_provider.name
}
