
# ============================================================
# 1. ARTIFACT REGISTRY - DOCKER REPOSITORY
# ============================================================

resource "google_artifact_registry_repository" "agents_repo" {
  project       = var.project_id
  location      = var.region
  repository_id = "aiops-agents"
  description   = "Docker images for GCP AIOps platform"
  format        = "DOCKER"

  docker_config {
    immutable_tags = true
  }

  depends_on = [
    google_project_service.apis
  ]
}


# ============================================================
# 2. CLOUD STORAGE - RUNBOOKS BUCKET
# ============================================================

resource "google_storage_bucket" "runbooks_bucket" {
  project                     = var.project_id
  name                        = "${var.project_id}-aiops-runbooks"
  location                    = var.region
  uniform_bucket_level_access = true

  # Protect runbooks from accidental Terraform destruction
  force_destroy = false

  versioning {
    enabled = true
  }

  depends_on = [
    google_project_service.apis
  ]
}


# ============================================================
# 3. UPLOAD GKE OOM RUNBOOK
# ============================================================

resource "google_storage_bucket_object" "gke_oom_runbook" {
  name   = "runbooks/gke-oom-killed.md"
  bucket = google_storage_bucket.runbooks_bucket.name

  source = "${path.module}/../runbooks/gke-oom-killed.md"

  content_type = "text/markdown"
}


# ============================================================
# 4. UPLOAD GKE NODE NOT READY RUNBOOK
# ============================================================

resource "google_storage_bucket_object" "gke_node_notready_runbook" {
  name   = "runbooks/gke-node-notready.md"
  bucket = google_storage_bucket.runbooks_bucket.name

  source = "${path.module}/../runbooks/gke-node-notready.md"

  content_type = "text/markdown"
}


# ============================================================
# 5. UPLOAD ORDER API HTTP 503 RUNBOOK
# ============================================================

resource "google_storage_bucket_object" "order_api_503_runbook" {
  name   = "runbooks/order-api-http-503.md"
  bucket = google_storage_bucket.runbooks_bucket.name

  source = "${path.module}/../runbooks/order-api-http-503.md"

  content_type = "text/markdown"
}


# ============================================================
# 6. UPLOAD DATABASE TIMEOUT RUNBOOK
# ============================================================

resource "google_storage_bucket_object" "database_timeout_runbook" {
  name   = "runbooks/gke-database-timeout.md"
  bucket = google_storage_bucket.runbooks_bucket.name

  source = "${path.module}/../runbooks/gke-database-timeout.md"

  content_type = "text/markdown"
}


# ============================================================
# 7. OUTPUTS
# ============================================================

output "artifact_registry_url" {
  description = "Artifact Registry Docker repository URL"

  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.agents_repo.repository_id}"
}

output "runbooks_bucket_name" {
  description = "GCS bucket containing AIOps runbooks"

  value = google_storage_bucket.runbooks_bucket.name
}
