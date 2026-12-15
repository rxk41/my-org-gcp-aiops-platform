
# ============================================================
# 1. AIOPS AGENT RUNTIME SERVICE ACCOUNT
# ============================================================

resource "google_service_account" "agent_sa" {
  project      = var.project_id
  account_id   = "aiops-agent-runtime"
  display_name = "AIOps Agent Runtime SA"
}


# ============================================================
# 2. AGENT RUNTIME IAM PERMISSIONS
# ============================================================

resource "google_project_iam_member" "agent_roles" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/discoveryengine.viewer",
    "roles/modelarmor.user",
    "roles/logging.viewer",
    "roles/monitoring.viewer",
    "roles/run.invoker"
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}


# ============================================================
# 3. GITHUB ACTIONS DEPLOYER SERVICE ACCOUNT
# ============================================================

resource "google_service_account" "github_sa" {
  project      = var.project_id
  account_id   = "github-actions-deployer"
  display_name = "GitHub Actions Deployer SA"
}


# ============================================================
# 4. GITHUB ACTIONS IAM PERMISSIONS
# ============================================================

resource "google_project_iam_member" "github_roles" {
  for_each = toset([
    "roles/run.admin",
    "roles/container.developer",
    "roles/iam.serviceAccountUser"
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.github_sa.email}"
}


# ============================================================
# 5. GKE NODE SERVICE ACCOUNT
# ============================================================

resource "google_service_account" "gke_node_sa" {
  project      = var.project_id
  account_id   = "aiops-gke-node"
  display_name = "AIOps GKE Node Service Account"
}


# ============================================================
# 6. GKE NODE BASELINE PERMISSIONS
# ============================================================

resource "google_project_iam_member" "gke_node_default_role" {
  project = var.project_id
  role    = "roles/container.defaultNodeServiceAccount"

  member = "serviceAccount:${google_service_account.gke_node_sa.email}"
}


# ============================================================
# 7. GITHUB WORKLOAD IDENTITY POOL
# ============================================================

resource "google_iam_workload_identity_pool" "github_pool" {
  project                   = var.project_id
  workload_identity_pool_id = "github-aiops-pool"
  display_name              = "GitHub Actions WIF Pool"

  depends_on = [
    google_project_service.apis
  ]
}


# ============================================================
# 8. GITHUB OIDC PROVIDER
# ============================================================

resource "google_iam_workload_identity_pool_provider" "github_provider" {
  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github_pool.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC Provider"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
  }

  # Restrict federation to your GitHub repository
  attribute_condition = "assertion.repository == '${var.github_repo}'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}


# ============================================================
# 9. WIF SERVICE ACCOUNT IMPERSONATION BINDING
# ============================================================

resource "google_service_account_iam_member" "wif_binding" {
  service_account_id = google_service_account.github_sa.name

  role = "roles/iam.workloadIdentityUser"

  member = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github_pool.name}/attribute.repository/${var.github_repo}"
}


# ============================================================
# 10. ARTIFACT REGISTRY - GITHUB ACTIONS WRITER
# ============================================================

resource "google_artifact_registry_repository_iam_member" "github_writer" {
  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.agents_repo.repository_id

  role = "roles/artifactregistry.writer"

  member = "serviceAccount:${google_service_account.github_sa.email}"
}


# ============================================================
# 11. ARTIFACT REGISTRY - GKE NODE READER
# ============================================================

resource "google_artifact_registry_repository_iam_member" "gke_reader" {
  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.agents_repo.repository_id

  role = "roles/artifactregistry.reader"

  member = "serviceAccount:${google_service_account.gke_node_sa.email}"
}
