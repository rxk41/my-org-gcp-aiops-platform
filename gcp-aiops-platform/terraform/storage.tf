resource "google_artifact_registry_repository" "agents_repo" {
  location      = var.region
  repository_id = "aiops-agents"
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

resource "google_storage_bucket" "runbooks_bucket" {
  name                        = "${var.project_id}-aiops-runbooks"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
  depends_on                  = [google_project_service.apis]
}

resource "google_storage_bucket_object" "gke_oom_runbook" {
  name   = "runbooks/gke-oom-killed.md"
  bucket = google_storage_bucket.runbooks_bucket.name
  source = "${path.module}/../runbooks/gke-oom-killed.md"
}
