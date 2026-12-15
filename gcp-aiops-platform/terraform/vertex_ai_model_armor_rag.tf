resource "google_discovery_engine_data_store" "runbook_store" {
  location          = "global"
  data_store_id     = "aiops-runbook-datastore"
  display_name      = "AIOps Runbooks Store"
  industry_vertical = "GENERIC"
  content_config    = "CONTENT_REQUIRED"
  solution_types    = ["SOLUTION_TYPE_SEARCH"]
  depends_on        = [google_project_service.apis]
}

resource "google_model_armor_template" "aiops_guardrail" {
  count       = var.enable_model_armor ? 1 : 0
  provider    = google-beta
  location    = var.region
  template_id = "aiops-security-template"

  template_metadata {
    enforcement_type = "INSPECT_AND_BLOCK"
  }

  filter_config {
    pi_and_jailbreak_filter_settings {
      filter_enforcement = "ENABLED"
      confidence_level   = "MEDIUM_AND_ABOVE"
    }
    malicious_uri_filter_settings {
      filter_enforcement = "ENABLED"
    }
  }

  depends_on = [google_project_service.apis]
}
