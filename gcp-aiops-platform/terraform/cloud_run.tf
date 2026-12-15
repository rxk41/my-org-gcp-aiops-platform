locals {
  repo_url = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.agents_repo.repository_id}"
}

resource "google_cloud_run_v2_service" "log_agent" {
  name                = "aiops-log-agent"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  deletion_protection = false

  template {
    service_account = google_service_account.agent_sa.email
    vpc_access {
      network_interfaces {
        network    = google_compute_network.vpc.id
        subnetwork = google_compute_subnetwork.run_subnet.id
      }
      egress = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image = "${local.repo_url}/log-agent:${var.image_tag}"
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
      env {
        name  = "DATA_STORE_ID"
        value = google_discovery_engine_data_store.runbook_store.data_store_id
      }
    }
  }
}

resource "google_cloud_run_v2_service" "monitor_agent" {
  name                = "aiops-monitor-agent"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  deletion_protection = false

  template {
    service_account = google_service_account.agent_sa.email
    vpc_access {
      network_interfaces {
        network    = google_compute_network.vpc.id
        subnetwork = google_compute_subnetwork.run_subnet.id
      }
      egress = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image = "${local.repo_url}/monitor-agent:${var.image_tag}"
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
    }
  }
}

resource "google_cloud_run_v2_service" "orchestrator" {
  name                = "aiops-orchestrator"
  location            = var.region
  ingress             = var.enable_api_gateway ? "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER" : "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.agent_sa.email
    vpc_access {
      network_interfaces {
        network    = google_compute_network.vpc.id
        subnetwork = google_compute_subnetwork.run_subnet.id
      }
      egress = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image = "${local.repo_url}/orchestrator:${var.image_tag}"
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
      env {
        name  = "REGION"
        value = var.region
      }
      env {
        name  = "LOG_AGENT_URL"
        value = google_cloud_run_v2_service.log_agent.uri
      }
      env {
        name  = "MONITOR_AGENT_URL"
        value = google_cloud_run_v2_service.monitor_agent.uri
      }
      env {
        name  = "DATA_STORE_ID"
        value = google_discovery_engine_data_store.runbook_store.data_store_id
      }
      env {
        name  = "MODEL_ARMOR_TEMPLATE"
        value = var.enable_model_armor ? google_model_armor_template.aiops_guardrail[0].name : ""
      }
    }
  }
}
