resource "google_access_context_manager_access_policy" "policy" {
  count  = var.enable_vpc_sc ? 1 : 0
  parent = "organizations/${var.org_id}"
  title  = "aiops-access-policy"
}

resource "google_access_context_manager_service_perimeter" "aiops_perimeter" {
  count  = var.enable_vpc_sc ? 1 : 0
  parent = "accessPolicies/${google_access_context_manager_access_policy.policy[0].name}"
  name   = "accessPolicies/${google_access_context_manager_access_policy.policy[0].name}/servicePerimeters/aiops_perimeter"
  title  = "AIOps Vertex AI & Data Perimeter"

  status {
    resources = ["projects/${var.project_number}"]
    restricted_services = [
      "aiplatform.googleapis.com",
      "discoveryengine.googleapis.com",
      "storage.googleapis.com"
    ]
  }
}
