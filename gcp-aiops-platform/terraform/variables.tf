variable "project_id" {
  type = string
}

variable "project_number" {
  type = string
}

variable "org_id" {
  type    = string
  default = ""
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "github_repo" {
  type = string
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "enable_gke" {
  type    = bool
  default = true
}

variable "enable_api_gateway" {
  type    = bool
  default = true
}

variable "enable_model_armor" {
  type    = bool
  default = true
}

variable "enable_vpc_sc" {
  type    = bool
  default = false
}
