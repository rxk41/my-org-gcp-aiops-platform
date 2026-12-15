
# ============================================================
# 1. GCP PROJECT CONFIGURATION
# ============================================================

variable "project_id" {
  description = "Google Cloud project ID"
  type        = string
}

variable "project_number" {
  description = "Google Cloud project number"
  type        = string
}

variable "org_id" {
  description = "Google Cloud organization ID for VPC-SC"
  type        = string
  default     = ""
}


# ============================================================
# 2. REGION AND GKE CONFIGURATION
# ============================================================

variable "region" {
  description = "GCP deployment region"
  type        = string
  default     = "us-central1"
}

# Two zones = two worker nodes total
variable "gke_node_zones" {
  description = "Two zones for GKE worker nodes"
  type        = list(string)

  default = [
    "us-central1-b",
    "us-central1-c"
  ]

  validation {
    condition     = length(var.gke_node_zones) == 2
    error_message = "Exactly two GKE node zones must be configured."
  }
}

variable "cluster_name" {
  description = "GKE Standard cluster name"
  type        = string
  default     = "aiops-workload-cluster"
}

# One node per zone = two nodes total
variable "gke_node_count" {
  description = "Number of nodes per zone"
  type        = number
  default     = 1
}

variable "gke_machine_type" {
  description = "GKE node machine type"
  type        = string
  default     = "e2-standard-4"
}

variable "gke_disk_type" {
  description = "GKE node boot disk type"
  type        = string
  default     = "pd-standard"
}

variable "gke_disk_size_gb" {
  description = "GKE node boot disk size"
  type        = number
  default     = 25
}


# ============================================================
# 3. GITHUB AND CI/CD CONFIGURATION
# ============================================================

variable "github_repo" {
  description = "GitHub repository allowed for WIF"
  type        = string
}

variable "image_tag" {
  description = "Docker image tag"
  type        = string
  default     = "latest"
}


# ============================================================
# 4. VERTEX AI CONFIGURATION
# ============================================================

variable "vertex_ai_location" {
  description = "Vertex AI model deployment location"
  type        = string
  default     = "us-central1"
}

variable "gemini_model" {
  description = "Gemini model ID used by the agents"
  type        = string
  default     = "gemini-4-neon"
}


# ============================================================
# 5. CLOUD STORAGE AND ARTIFACT REGISTRY
# ============================================================

variable "runbooks_bucket_name" {
  description = "GCS bucket name for runbooks. Leave empty to use project-based naming."
  type        = string
  default     = ""
}


# ============================================================
# 6. FEATURE FLAGS
# ============================================================

variable "enable_gke" {
  description = "Enable GKE cluster"
  type        = bool
  default     = true
}

variable "enable_api_gateway" {
  description = "Enable API Gateway"
  type        = bool
  default     = true
}

variable "enable_model_armor" {
  description = "Enable Model Armor"
  type        = bool
  default     = true
}

variable "enable_vpc_sc" {
  description = "Enable VPC Service Controls"
  type        = bool
  default     = false
}


# ============================================================
# 7. DISCOVERY ENGINE / RAG CONFIGURATION
# ============================================================

variable "discovery_engine_location" {
  description = "Discovery Engine datastore location"
  type        = string
  default     = "global"
}

variable "datastore_id" {
  description = "Vertex AI Search datastore ID"
  type        = string
  default     = "aiops-runbooks-datastore"
}


# ============================================================
# 8. MODEL ARMOR CONFIGURATION
# ============================================================

variable "model_armor_location" {
  description = "Model Armor deployment location"
  type        = string
  default     = "us-central1"
}

variable "model_armor_template_id" {
  description = "Model Armor security template ID"
  type        = string
  default     = "aiops-security-template"
}


# ============================================================
# 9. VPC SERVICE CONTROLS
# ============================================================

variable "vpc_sc_access_policy_id" {
  description = "VPC Service Controls access policy ID"
  type        = string
  default     = ""
}

variable "vpc_sc_perimeter_name" {
  description = "VPC Service Controls perimeter name"
  type        = string
  default     = "aiops-security-perimeter"
}

variable "vpc_sc_dry_run" {
  description = "Enable VPC SC dry-run mode"
  type        = bool
  default     = true
}
