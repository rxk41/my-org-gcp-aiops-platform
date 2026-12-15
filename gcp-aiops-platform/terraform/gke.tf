
# ============================================================
# GKE REGIONAL STANDARD CLUSTER
# ============================================================

resource "google_container_cluster" "primary" {
  count = var.enable_gke ? 1 : 0

  name     = var.cluster_name
  location = var.region

  # Remove the automatically created default pool
  remove_default_node_pool = true
  initial_node_count       = 1

  network    = google_compute_network.vpc.id
  subnetwork = google_compute_subnetwork.gke_subnet[0].id

  deletion_protection = false

  # Exactly two zones
  node_locations = var.gke_node_zones

  # VPC-native networking
  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  # Private worker nodes
  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = "172.16.0.0/28"
  }

  # Workload Identity
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  depends_on = [
    google_project_service.apis
  ]
}

# ============================================================
# GKE WORKLOAD NODE POOL
# ============================================================

resource "google_container_node_pool" "primary_nodes" {
  count = var.enable_gke ? 1 : 0

  name     = "workload-pool"
  location = var.region
  cluster  = google_container_cluster.primary[0].name

  # One node per zone = 2 nodes total
  node_count = var.gke_node_count

  node_locations = var.gke_node_zones

  node_config {
    machine_type = var.gke_machine_type

    disk_type    = var.gke_disk_type
    disk_size_gb = var.gke_disk_size_gb

    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]

    labels = {
      environment = "aiops"
      node-pool   = "workload-pool"
    }
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }

  depends_on = [
    google_container_cluster.primary
  ]
}
