resource "google_api_gateway_api" "aiops_api" {
  count        = var.enable_api_gateway ? 1 : 0
  provider     = google-beta
  api_id       = "aiops-gateway-api"
  display_name = "AIOps Gateway API"
  depends_on   = [google_project_service.apis]
}

resource "google_api_gateway_api_config" "aiops_config" {
  count         = var.enable_api_gateway ? 1 : 0
  provider      = google-beta
  api           = google_api_gateway_api.aiops_api[0].api_id
  api_config_id = "aiops-config-v1"

  openapi_documents {
    document {
      path = "openapi.yaml"
      contents = base64encode(<<-EOF
        swagger: '2.0'
        info:
          title: AIOps Orchestrator API
          version: 1.0.0
        schemes:
          - https
        x-google-backend:
          address: ${google_cloud_run_v2_service.orchestrator.uri}
        paths:
          /investigate:
            post:
              summary: Investigate incident
              operationId: investigateIncident
              responses:
                '200':
                  description: OK
      EOF
      )
    }
  }

  gateway_config {
    backend_config {
      google_service_account = google_service_account.agent_sa.email
    }
  }
}

resource "google_api_gateway_gateway" "aiops_gateway" {
  count      = var.enable_api_gateway ? 1 : 0
  provider   = google-beta
  api_config = google_api_gateway_api_config.aiops_config[0].id
  gateway_id = "aiops-gateway"
  region     = var.region
}
