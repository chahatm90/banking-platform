variable "subscription_id" {
  description = "Azure Subscription ID"
  type        = string
  sensitive   = true
}
variable "location" {
  description = "Azure region"
  type        = string
  default     = "westus3"
}
variable "environment" {
  description = "Environment"
  type        = string
  default     = "prod"
}
variable "project_name" {
  description = "Project name prefix"
  type        = string
  default     = "banking"
}
variable "tags" {
  description = "Common tags"
  type        = map(string)
  default     = {}
}
variable "vnet_address_space" {
  type    = list(string)
  default = ["10.10.0.0/16"]
}
variable "aks_subnet_cidr" {
  type    = string
  default = "10.10.2.0/24"
}
variable "app_gateway_subnet_cidr" {
  type    = string
  default = "10.10.1.0/24"
}
variable "postgres_subnet_cidr" {
  type    = string
  default = "10.10.3.0/24"
}
variable "aks_kubernetes_version" {
  type    = string
  default = "1.32.10"
}
variable "aks_system_node_count" {
  type    = number
  default = 1
}
variable "aks_system_node_vm_size" {
  type    = string
  default = "Standard_D2s_v3"
}
variable "aks_user_node_min_count" {
  type    = number
  default = 1
}
variable "aks_user_node_max_count" {
  type    = number
  default = 3
}
variable "aks_user_node_vm_size" {
  type    = string
  default = "Standard_D2s_v3"
}
variable "acr_sku" {
  type    = string
  default = "Basic"
}
variable "postgres_sku_name" {
  type    = string
  default = "B_Standard_B1ms"
}
variable "postgres_version" {
  type    = string
  default = "15"
}
variable "postgres_storage_mb" {
  type    = number
  default = 32768
}
variable "postgres_admin_username" {
  type      = string
  default   = "bankingadmin"
  sensitive = true
}
variable "postgres_high_availability" {
  type    = bool
  default = false
}
variable "key_vault_sku" {
  type    = string
  default = "standard"
}
variable "key_vault_soft_delete_retention_days" {
  type    = number
  default = 7
}
variable "log_analytics_sku" {
  type    = string
  default = "PerGB2018"
}
variable "log_analytics_retention_days" {
  type    = number
  default = 30
}
variable "app_gateway_sku_name" {
  type    = string
  default = "WAF_v2"
}
variable "app_gateway_sku_tier" {
  type    = string
  default = "WAF_v2"
}
variable "app_gateway_capacity" {
  type    = number
  default = 1
}
