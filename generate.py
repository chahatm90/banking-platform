#!/usr/bin/env python3
"""
AKS Digital Banking Application - Complete Project Generator
Run this script to generate the full project structure.
"""

import os
import stat

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(content)
    print(f"  Created: {path}")

BASE = "/home/claude/banking-app"

# ==============================================================
# TERRAFORM FILES
# ==============================================================

write_file(f"{BASE}/terraform/providers.tf", '''
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 3.90.0" }
    azuread = { source = "hashicorp/azuread", version = "~> 2.47.0" }
    random  = { source = "hashicorp/random",  version = "~> 3.6.0"  }
  }
  backend "azurerm" {
    resource_group_name  = "rg-banking-tfstate"
    storage_account_name = "stbankingtfstate"
    container_name       = "tfstate"
    key                  = "banking-app.terraform.tfstate"
  }
}
provider "azurerm" {
  features {
    key_vault { purge_soft_delete_on_destroy = false; recover_soft_deleted_key_vaults = true }
    resource_group { prevent_deletion_if_contains_resources = false }
  }
  subscription_id = var.subscription_id
}
provider "azuread" {}
provider "random"  {}
''')

write_file(f"{BASE}/terraform/variables.tf", '''
variable "subscription_id"                 { description = "Azure Subscription ID";                           type = string;  sensitive = true }
variable "location"                        { description = "Azure region";                                    type = string;  default = "eastus" }
variable "environment"                     { description = "Environment (dev/staging/prod)";                  type = string;  default = "prod" }
variable "project_name"                    { description = "Project name prefix";                             type = string;  default = "banking" }
variable "tags"                            { description = "Common tags";                                     type = map(string); default = {} }
variable "vnet_address_space"              { description = "VNet address space";                              type = list(string); default = ["10.0.0.0/16"] }
variable "aks_subnet_cidr"                 { description = "AKS subnet CIDR";                                type = string;  default = "10.0.2.0/24" }
variable "app_gateway_subnet_cidr"         { description = "App Gateway subnet CIDR";                        type = string;  default = "10.0.1.0/24" }
variable "aks_kubernetes_version"          { description = "Kubernetes version";                              type = string;  default = "1.28.5" }
variable "aks_system_node_count"           { description = "System node count";                               type = number;  default = 2 }
variable "aks_system_node_vm_size"         { description = "System node VM size";                             type = string;  default = "Standard_D2s_v3" }
variable "aks_user_node_min_count"         { description = "User node min count";                             type = number;  default = 2 }
variable "aks_user_node_max_count"         { description = "User node max count";                             type = number;  default = 10 }
variable "aks_user_node_vm_size"           { description = "User node VM size";                               type = string;  default = "Standard_D4s_v3" }
variable "acr_sku"                         { description = "ACR SKU";                                        type = string;  default = "Premium" }
variable "postgres_sku_name"               { description = "PostgreSQL SKU";                                  type = string;  default = "GP_Standard_D2s_v3" }
variable "postgres_version"                { description = "PostgreSQL version";                              type = string;  default = "15" }
variable "postgres_storage_mb"             { description = "PostgreSQL storage MB";                           type = number;  default = 32768 }
variable "postgres_admin_username"         { description = "PostgreSQL admin username";                       type = string;  default = "bankingadmin"; sensitive = true }
variable "postgres_high_availability"      { description = "PostgreSQL HA enabled";                           type = bool;    default = false }
variable "key_vault_sku"                   { description = "Key Vault SKU";                                   type = string;  default = "standard" }
variable "key_vault_soft_delete_retention_days" { description = "Key Vault soft delete days";                type = number;  default = 90 }
variable "log_analytics_retention_days"    { description = "Log Analytics retention days";                    type = number;  default = 30 }
variable "log_analytics_sku"               { description = "Log Analytics SKU";                               type = string;  default = "PerGB2018" }
variable "app_gateway_sku_name"            { description = "App Gateway SKU name";                            type = string;  default = "WAF_v2" }
variable "app_gateway_sku_tier"            { description = "App Gateway SKU tier";                            type = string;  default = "WAF_v2" }
variable "app_gateway_capacity"            { description = "App Gateway capacity";                            type = number;  default = 2 }
''')

write_file(f"{BASE}/terraform/main.tf", '''
locals {
  common_tags = merge(var.tags, {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  })
  name_prefix = "${var.project_name}-${var.environment}"
}

resource "azurerm_resource_group" "main" {
  name     = "rg-${local.name_prefix}"
  location = var.location
  tags     = local.common_tags
}

resource "random_string" "acr_suffix" { length = 4; special = false; upper = false }
resource "random_string" "kv_suffix"  { length = 4; special = false; upper = false }
resource "random_password" "postgres_password" {
  length = 24; special = true; override_special = "!#$%&*()-_=+[]{}<>:?"
}

module "log_analytics" {
  source              = "./modules/log-analytics"
  name                = "law-${local.name_prefix}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = var.log_analytics_sku
  retention_in_days   = var.log_analytics_retention_days
  tags                = local.common_tags
}

module "vnet" {
  source                  = "./modules/vnet"
  name                    = "vnet-${local.name_prefix}"
  resource_group_name     = azurerm_resource_group.main.name
  location                = azurerm_resource_group.main.location
  address_space           = var.vnet_address_space
  aks_subnet_cidr         = var.aks_subnet_cidr
  app_gateway_subnet_cidr = var.app_gateway_subnet_cidr
  tags                    = local.common_tags
}

module "acr" {
  source              = "./modules/acr"
  name                = "acr${replace(local.name_prefix, "-", "")}${random_string.acr_suffix.result}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = var.acr_sku
  tags                = local.common_tags
}

module "aks" {
  source                     = "./modules/aks"
  name                       = "aks-${local.name_prefix}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  kubernetes_version         = var.aks_kubernetes_version
  aks_subnet_id              = module.vnet.aks_subnet_id
  log_analytics_workspace_id = module.log_analytics.workspace_id
  system_node_count          = var.aks_system_node_count
  system_node_vm_size        = var.aks_system_node_vm_size
  user_node_min_count        = var.aks_user_node_min_count
  user_node_max_count        = var.aks_user_node_max_count
  user_node_vm_size          = var.aks_user_node_vm_size
  tags                       = local.common_tags
  depends_on                 = [module.vnet, module.log_analytics]
}

resource "azurerm_role_assignment" "aks_acr_pull" {
  scope                = module.acr.acr_id
  role_definition_name = "AcrPull"
  principal_id         = module.aks.kubelet_identity_object_id
}

module "keyvault" {
  source                     = "./modules/keyvault"
  name                       = "kv-${local.name_prefix}-${random_string.kv_suffix.result}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  sku_name                   = var.key_vault_sku
  soft_delete_retention_days = var.key_vault_soft_delete_retention_days
  aks_identity_principal_id  = module.aks.identity_principal_id
  tags                       = local.common_tags
  depends_on                 = [module.aks]
}

module "postgres" {
  source              = "./modules/postgres"
  name                = "psql-${local.name_prefix}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku_name            = var.postgres_sku_name
  pg_version          = var.postgres_version
  storage_mb          = var.postgres_storage_mb
  admin_username      = var.postgres_admin_username
  admin_password      = random_password.postgres_password.result
  high_availability   = var.postgres_high_availability
  aks_subnet_id       = module.vnet.aks_subnet_id
  vnet_id             = module.vnet.vnet_id
  key_vault_id        = module.keyvault.key_vault_id
  tags                = local.common_tags
  depends_on          = [module.vnet, module.keyvault]
}

module "app_gateway" {
  source                     = "./modules/app-gateway"
  name                       = "agw-${local.name_prefix}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  app_gateway_subnet_id      = module.vnet.app_gateway_subnet_id
  sku_name                   = var.app_gateway_sku_name
  sku_tier                   = var.app_gateway_sku_tier
  capacity                   = var.app_gateway_capacity
  log_analytics_workspace_id = module.log_analytics.workspace_id
  tags                       = local.common_tags
  depends_on                 = [module.vnet, module.log_analytics]
}
''')

write_file(f"{BASE}/terraform/outputs.tf", '''
output "resource_group_name"        { value = azurerm_resource_group.main.name }
output "aks_cluster_name"           { value = module.aks.cluster_name }
output "acr_login_server"           { value = module.acr.login_server }
output "key_vault_uri"              { value = module.keyvault.key_vault_uri }
output "postgres_fqdn"             { value = module.postgres.fqdn; sensitive = true }
output "app_gateway_public_ip"      { value = module.app_gateway.public_ip_address }
output "log_analytics_workspace_id" { value = module.log_analytics.workspace_id }
''')

write_file(f"{BASE}/terraform/terraform.tfvars.example", '''
subscription_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
location        = "eastus"
environment     = "prod"
project_name    = "banking"
tags = { Owner = "platform-team", CostCenter = "engineering", Compliance = "pci-dss" }
vnet_address_space      = ["10.0.0.0/16"]
aks_subnet_cidr         = "10.0.2.0/24"
app_gateway_subnet_cidr = "10.0.1.0/24"
aks_kubernetes_version  = "1.28.5"
aks_system_node_count   = 2
aks_system_node_vm_size = "Standard_D2s_v3"
aks_user_node_min_count = 2
aks_user_node_max_count = 10
aks_user_node_vm_size   = "Standard_D4s_v3"
acr_sku                 = "Premium"
postgres_sku_name       = "GP_Standard_D2s_v3"
postgres_version        = "15"
postgres_storage_mb     = 32768
postgres_admin_username = "bankingadmin"
postgres_high_availability = false
key_vault_sku           = "standard"
key_vault_soft_delete_retention_days = 90
log_analytics_sku       = "PerGB2018"
log_analytics_retention_days = 30
app_gateway_sku_name    = "WAF_v2"
app_gateway_sku_tier    = "WAF_v2"
app_gateway_capacity    = 2
''')

# ---- MODULE: vnet ----
write_file(f"{BASE}/terraform/modules/vnet/main.tf", '''
resource "azurerm_virtual_network" "main" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  address_space       = var.address_space
  tags                = var.tags
}
resource "azurerm_subnet" "app_gateway" {
  name                 = "snet-app-gateway"
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [var.app_gateway_subnet_cidr]
}
resource "azurerm_subnet" "aks" {
  name                 = "snet-aks"
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [var.aks_subnet_cidr]
  service_endpoints    = ["Microsoft.Sql", "Microsoft.KeyVault", "Microsoft.ContainerRegistry"]
}
resource "azurerm_network_security_group" "aks" {
  name                = "nsg-aks-${var.name}"
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
  security_rule {
    name = "allow-agw-http";  priority = 100; direction = "Inbound"; access = "Allow"
    protocol = "Tcp"; source_port_range = "*"; destination_port_range = "80"
    source_address_prefix = var.app_gateway_subnet_cidr; destination_address_prefix = "*"
  }
  security_rule {
    name = "allow-agw-https"; priority = 110; direction = "Inbound"; access = "Allow"
    protocol = "Tcp"; source_port_range = "*"; destination_port_range = "443"
    source_address_prefix = var.app_gateway_subnet_cidr; destination_address_prefix = "*"
  }
  security_rule {
    name = "deny-internet-inbound"; priority = 4000; direction = "Inbound"; access = "Deny"
    protocol = "*"; source_port_range = "*"; destination_port_range = "*"
    source_address_prefix = "Internet"; destination_address_prefix = "*"
  }
}
resource "azurerm_subnet_network_security_group_association" "aks" {
  subnet_id                 = azurerm_subnet.aks.id
  network_security_group_id = azurerm_network_security_group.aks.id
}
resource "azurerm_network_security_group" "app_gateway" {
  name                = "nsg-agw-${var.name}"
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
  security_rule {
    name = "allow-gw-manager"; priority = 100; direction = "Inbound"; access = "Allow"
    protocol = "*"; source_port_range = "*"; destination_port_range = "65200-65535"
    source_address_prefix = "GatewayManager"; destination_address_prefix = "*"
  }
  security_rule {
    name = "allow-internet-https"; priority = 110; direction = "Inbound"; access = "Allow"
    protocol = "Tcp"; source_port_range = "*"; destination_port_range = "443"
    source_address_prefix = "Internet"; destination_address_prefix = "*"
  }
  security_rule {
    name = "allow-internet-http"; priority = 120; direction = "Inbound"; access = "Allow"
    protocol = "Tcp"; source_port_range = "*"; destination_port_range = "80"
    source_address_prefix = "Internet"; destination_address_prefix = "*"
  }
}
resource "azurerm_subnet_network_security_group_association" "app_gateway" {
  subnet_id                 = azurerm_subnet.app_gateway.id
  network_security_group_id = azurerm_network_security_group.app_gateway.id
}
''')

write_file(f"{BASE}/terraform/modules/vnet/variables.tf", '''
variable "name"                    { type = string }
variable "location"                { type = string }
variable "resource_group_name"     { type = string }
variable "address_space"           { type = list(string) }
variable "aks_subnet_cidr"         { type = string }
variable "app_gateway_subnet_cidr" { type = string }
variable "tags"                    { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/vnet/outputs.tf", '''
output "vnet_id"               { value = azurerm_virtual_network.main.id }
output "vnet_name"             { value = azurerm_virtual_network.main.name }
output "aks_subnet_id"         { value = azurerm_subnet.aks.id }
output "app_gateway_subnet_id" { value = azurerm_subnet.app_gateway.id }
''')

# ---- MODULE: log-analytics ----
write_file(f"{BASE}/terraform/modules/log-analytics/main.tf", '''
resource "azurerm_log_analytics_workspace" "main" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = var.sku
  retention_in_days   = var.retention_in_days
  tags                = var.tags
}
resource "azurerm_log_analytics_solution" "containers" {
  solution_name         = "ContainerInsights"
  location              = var.location
  resource_group_name   = var.resource_group_name
  workspace_resource_id = azurerm_log_analytics_workspace.main.id
  workspace_name        = azurerm_log_analytics_workspace.main.name
  plan {
    publisher = "Microsoft"
    product   = "OMSGallery/ContainerInsights"
  }
  tags = var.tags
}
''')

write_file(f"{BASE}/terraform/modules/log-analytics/variables.tf", '''
variable "name"                { type = string }
variable "location"            { type = string }
variable "resource_group_name" { type = string }
variable "sku"                 { type = string; default = "PerGB2018" }
variable "retention_in_days"   { type = number; default = 30 }
variable "tags"                { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/log-analytics/outputs.tf", '''
output "workspace_id"          { value = azurerm_log_analytics_workspace.main.id }
output "workspace_name"        { value = azurerm_log_analytics_workspace.main.name }
output "primary_shared_key"    { value = azurerm_log_analytics_workspace.main.primary_shared_key; sensitive = true }
''')

# ---- MODULE: acr ----
write_file(f"{BASE}/terraform/modules/acr/main.tf", '''
resource "azurerm_container_registry" "main" {
  name                = var.name
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = var.sku
  admin_enabled       = false
  tags                = var.tags

  dynamic "georeplications" {
    for_each = var.sku == "Premium" ? var.geo_replication_locations : []
    content {
      location                = georeplications.value
      zone_redundancy_enabled = true
      tags                    = var.tags
    }
  }
}
''')

write_file(f"{BASE}/terraform/modules/acr/variables.tf", '''
variable "name"                      { type = string }
variable "resource_group_name"       { type = string }
variable "location"                  { type = string }
variable "sku"                       { type = string; default = "Premium" }
variable "geo_replication_locations" { type = list(string); default = [] }
variable "tags"                      { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/acr/outputs.tf", '''
output "acr_id"       { value = azurerm_container_registry.main.id }
output "login_server" { value = azurerm_container_registry.main.login_server }
output "name"         { value = azurerm_container_registry.main.name }
''')

# ---- MODULE: aks ----
write_file(f"{BASE}/terraform/modules/aks/main.tf", '''
resource "azurerm_kubernetes_cluster" "main" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  dns_prefix          = "${var.name}-dns"
  kubernetes_version  = var.kubernetes_version
  node_resource_group = "${var.resource_group_name}-nodes"

  default_node_pool {
    name                 = "system"
    node_count           = var.system_node_count
    vm_size              = var.system_node_vm_size
    vnet_subnet_id       = var.aks_subnet_id
    os_disk_size_gb      = 128
    type                 = "VirtualMachineScaleSets"
    only_critical_addons_enabled = true
    node_labels = {
      "nodepool-type" = "system"
      "environment"   = "production"
    }
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin    = "azure"
    network_policy    = "azure"
    load_balancer_sku = "standard"
    outbound_type     = "loadBalancer"
  }

  oms_agent {
    log_analytics_workspace_id = var.log_analytics_workspace_id
  }

  role_based_access_control_enabled = true

  azure_active_directory_role_based_access_control {
    managed                = true
    azure_rbac_enabled     = true
  }

  auto_scaler_profile {
    balance_similar_node_groups  = true
    expander                     = "random"
    scale_down_delay_after_add   = "10m"
    scale_down_unneeded          = "10m"
  }

  tags = var.tags

  lifecycle {
    ignore_changes = [default_node_pool[0].node_count]
  }
}

resource "azurerm_kubernetes_cluster_node_pool" "user" {
  name                  = "user"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = var.user_node_vm_size
  enable_auto_scaling   = true
  min_count             = var.user_node_min_count
  max_count             = var.user_node_max_count
  vnet_subnet_id        = var.aks_subnet_id
  os_disk_size_gb       = 128
  mode                  = "User"
  node_labels = {
    "nodepool-type" = "user"
    "environment"   = "production"
    "workload"      = "banking"
  }
  node_taints = []
  tags        = var.tags

  lifecycle {
    ignore_changes = [node_count]
  }
}
''')

write_file(f"{BASE}/terraform/modules/aks/variables.tf", '''
variable "name"                       { type = string }
variable "location"                   { type = string }
variable "resource_group_name"        { type = string }
variable "kubernetes_version"         { type = string }
variable "aks_subnet_id"              { type = string }
variable "log_analytics_workspace_id" { type = string }
variable "system_node_count"          { type = number; default = 2 }
variable "system_node_vm_size"        { type = string; default = "Standard_D2s_v3" }
variable "user_node_min_count"        { type = number; default = 2 }
variable "user_node_max_count"        { type = number; default = 10 }
variable "user_node_vm_size"          { type = string; default = "Standard_D4s_v3" }
variable "tags"                       { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/aks/outputs.tf", '''
output "cluster_name"               { value = azurerm_kubernetes_cluster.main.name }
output "cluster_id"                 { value = azurerm_kubernetes_cluster.main.id }
output "kube_config_raw"            { value = azurerm_kubernetes_cluster.main.kube_config_raw; sensitive = true }
output "identity_principal_id"      { value = azurerm_kubernetes_cluster.main.identity[0].principal_id }
output "kubelet_identity_object_id" { value = azurerm_kubernetes_cluster.main.kubelet_identity[0].object_id }
output "host"                       { value = azurerm_kubernetes_cluster.main.kube_config[0].host; sensitive = true }
''')

# ---- MODULE: keyvault ----
write_file(f"{BASE}/terraform/modules/keyvault/main.tf", '''
data "azurerm_client_config" "current" {}

resource "azurerm_key_vault" "main" {
  name                        = var.name
  location                    = var.location
  resource_group_name         = var.resource_group_name
  tenant_id                   = data.azurerm_client_config.current.tenant_id
  sku_name                    = var.sku_name
  soft_delete_retention_days  = var.soft_delete_retention_days
  purge_protection_enabled    = true
  enable_rbac_authorization   = true
  tags                        = var.tags

  network_acls {
    default_action = "Allow"
    bypass         = "AzureServices"
  }
}

# Allow AKS managed identity to read secrets
resource "azurerm_role_assignment" "aks_kv_reader" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = var.aks_identity_principal_id
}

# Allow Terraform runner (current) to manage secrets
resource "azurerm_role_assignment" "terraform_kv_admin" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Administrator"
  principal_id         = data.azurerm_client_config.current.object_id
}
''')

write_file(f"{BASE}/terraform/modules/keyvault/variables.tf", '''
variable "name"                       { type = string }
variable "location"                   { type = string }
variable "resource_group_name"        { type = string }
variable "sku_name"                   { type = string; default = "standard" }
variable "soft_delete_retention_days" { type = number; default = 90 }
variable "aks_identity_principal_id"  { type = string }
variable "tags"                       { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/keyvault/outputs.tf", '''
output "key_vault_id"   { value = azurerm_key_vault.main.id }
output "key_vault_name" { value = azurerm_key_vault.main.name }
output "key_vault_uri"  { value = azurerm_key_vault.main.vault_uri }
''')

# ---- MODULE: postgres ----
write_file(f"{BASE}/terraform/modules/postgres/main.tf", '''
resource "azurerm_private_dns_zone" "postgres" {
  name                = "${var.name}.private.postgres.database.azure.com"
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "postgres" {
  name                  = "postgres-vnet-link"
  private_dns_zone_name = azurerm_private_dns_zone.postgres.name
  virtual_network_id    = var.vnet_id
  resource_group_name   = var.resource_group_name
  registration_enabled  = false
  tags                  = var.tags
}

resource "azurerm_postgresql_flexible_server" "main" {
  name                   = var.name
  resource_group_name    = var.resource_group_name
  location               = var.location
  version                = var.pg_version
  administrator_login    = var.admin_username
  administrator_password = var.admin_password
  storage_mb             = var.storage_mb
  sku_name               = var.sku_name
  delegated_subnet_id    = var.aks_subnet_id
  private_dns_zone_id    = azurerm_private_dns_zone.postgres.id
  backup_retention_days  = 7
  geo_redundant_backup_enabled = false
  tags                   = var.tags

  dynamic "high_availability" {
    for_each = var.high_availability ? [1] : []
    content { mode = "ZoneRedundant" }
  }

  depends_on = [azurerm_private_dns_zone_virtual_network_link.postgres]
}

resource "azurerm_postgresql_flexible_server_database" "banking_core" {
  name      = "banking_core"
  server_id = azurerm_postgresql_flexible_server.main.id
  collation = "en_US.utf8"
  charset   = "utf8"
}

resource "azurerm_postgresql_flexible_server_database" "transaction" {
  name      = "transaction_db"
  server_id = azurerm_postgresql_flexible_server.main.id
  collation = "en_US.utf8"
  charset   = "utf8"
}

resource "azurerm_postgresql_flexible_server_configuration" "ssl" {
  name      = "require_secure_transport"
  server_id = azurerm_postgresql_flexible_server.main.id
  value     = "on"
}

# Store password in Key Vault
resource "azurerm_key_vault_secret" "postgres_password" {
  name         = "postgres-admin-password"
  value        = var.admin_password
  key_vault_id = var.key_vault_id
  content_type = "text/plain"
  tags         = var.tags
}

resource "azurerm_key_vault_secret" "postgres_connection_banking_core" {
  name         = "postgres-connection-banking-core"
  value        = "jdbc:postgresql://${azurerm_postgresql_flexible_server.main.fqdn}:5432/banking_core?sslmode=require"
  key_vault_id = var.key_vault_id
  content_type = "text/plain"
  tags         = var.tags
}

resource "azurerm_key_vault_secret" "postgres_connection_transaction" {
  name         = "postgres-connection-transaction"
  value        = "jdbc:postgresql://${azurerm_postgresql_flexible_server.main.fqdn}:5432/transaction_db?sslmode=require"
  key_vault_id = var.key_vault_id
  content_type = "text/plain"
  tags         = var.tags
}
''')

write_file(f"{BASE}/terraform/modules/postgres/variables.tf", '''
variable "name"               { type = string }
variable "location"           { type = string }
variable "resource_group_name"{ type = string }
variable "sku_name"           { type = string }
variable "pg_version"         { type = string; default = "15" }
variable "storage_mb"         { type = number; default = 32768 }
variable "admin_username"     { type = string; sensitive = true }
variable "admin_password"     { type = string; sensitive = true }
variable "high_availability"  { type = bool;   default = false }
variable "aks_subnet_id"      { type = string }
variable "vnet_id"            { type = string }
variable "key_vault_id"       { type = string }
variable "tags"               { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/postgres/outputs.tf", '''
output "fqdn"          { value = azurerm_postgresql_flexible_server.main.fqdn; sensitive = true }
output "server_name"   { value = azurerm_postgresql_flexible_server.main.name }
output "server_id"     { value = azurerm_postgresql_flexible_server.main.id }
''')

# ---- MODULE: app-gateway ----
write_file(f"{BASE}/terraform/modules/app-gateway/main.tf", '''
resource "azurerm_public_ip" "app_gateway" {
  name                = "pip-${var.name}"
  resource_group_name = var.resource_group_name
  location            = var.location
  allocation_method   = "Static"
  sku                 = "Standard"
  tags                = var.tags
}

locals {
  frontend_port_name             = "frontend-port-80"
  frontend_ip_configuration_name = "frontend-ip-config"
  backend_address_pool_frontend  = "backend-pool-frontend"
  backend_address_pool_core      = "backend-pool-core"
  backend_address_pool_tx        = "backend-pool-tx"
  http_setting_name              = "http-settings"
  listener_name                  = "http-listener"
  frontend_routing_rule_name     = "routing-rule"
}

resource "azurerm_application_gateway" "main" {
  name                = var.name
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = var.tags

  sku {
    name     = var.sku_name
    tier     = var.sku_tier
    capacity = var.capacity
  }

  waf_configuration {
    enabled          = true
    firewall_mode    = "Prevention"
    rule_set_type    = "OWASP"
    rule_set_version = "3.2"
    request_body_check          = true
    max_request_body_size_kb    = 128
    file_upload_limit_mb        = 100
  }

  gateway_ip_configuration {
    name      = "gateway-ip-config"
    subnet_id = var.app_gateway_subnet_id
  }

  frontend_port {
    name = local.frontend_port_name
    port = 80
  }

  frontend_ip_configuration {
    name                 = local.frontend_ip_configuration_name
    public_ip_address_id = azurerm_public_ip.app_gateway.id
  }

  backend_address_pool { name = local.backend_address_pool_frontend }
  backend_address_pool { name = local.backend_address_pool_core }
  backend_address_pool { name = local.backend_address_pool_tx }

  backend_http_settings {
    name                  = "${local.http_setting_name}-frontend"
    cookie_based_affinity = "Disabled"
    protocol              = "Http"
    port                  = 8080
    request_timeout       = 30
    pick_host_name_from_backend_address = false
  }

  backend_http_settings {
    name                  = "${local.http_setting_name}-core"
    cookie_based_affinity = "Disabled"
    protocol              = "Http"
    port                  = 8081
    request_timeout       = 30
    pick_host_name_from_backend_address = false
  }

  backend_http_settings {
    name                  = "${local.http_setting_name}-tx"
    cookie_based_affinity = "Disabled"
    protocol              = "Http"
    port                  = 8082
    request_timeout       = 30
    pick_host_name_from_backend_address = false
  }

  http_listener {
    name                           = local.listener_name
    frontend_ip_configuration_name = local.frontend_ip_configuration_name
    frontend_port_name             = local.frontend_port_name
    protocol                       = "Http"
  }

  request_routing_rule {
    name               = local.frontend_routing_rule_name
    rule_type          = "PathBasedRouting"
    http_listener_name = local.listener_name
    url_path_map_name  = "banking-path-map"
    priority           = 100
  }

  url_path_map {
    name                               = "banking-path-map"
    default_backend_address_pool_name  = local.backend_address_pool_frontend
    default_backend_http_settings_name = "${local.http_setting_name}-frontend"

    path_rule {
      name                       = "core-api-rule"
      paths                      = ["/api/core/*", "/api/core"]
      backend_address_pool_name  = local.backend_address_pool_core
      backend_http_settings_name = "${local.http_setting_name}-core"
    }

    path_rule {
      name                       = "transaction-api-rule"
      paths                      = ["/api/tx/*", "/api/tx"]
      backend_address_pool_name  = local.backend_address_pool_tx
      backend_http_settings_name = "${local.http_setting_name}-tx"
    }
  }

  lifecycle {
    ignore_changes = [
      backend_address_pool,
      backend_http_settings,
      http_listener,
      probe,
      request_routing_rule,
      url_path_map,
      tags["managed-by-k8s-ingress"]
    ]
  }
}

resource "azurerm_monitor_diagnostic_setting" "app_gateway" {
  name                       = "diag-${var.name}"
  target_resource_id         = azurerm_application_gateway.main.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  enabled_log { category = "ApplicationGatewayAccessLog" }
  enabled_log { category = "ApplicationGatewayPerformanceLog" }
  enabled_log { category = "ApplicationGatewayFirewallLog" }

  metric {
    category = "AllMetrics"
    enabled  = true
  }
}
''')

write_file(f"{BASE}/terraform/modules/app-gateway/variables.tf", '''
variable "name"                       { type = string }
variable "location"                   { type = string }
variable "resource_group_name"        { type = string }
variable "app_gateway_subnet_id"      { type = string }
variable "sku_name"                   { type = string; default = "WAF_v2" }
variable "sku_tier"                   { type = string; default = "WAF_v2" }
variable "capacity"                   { type = number; default = 2 }
variable "log_analytics_workspace_id" { type = string }
variable "tags"                       { type = map(string); default = {} }
''')

write_file(f"{BASE}/terraform/modules/app-gateway/outputs.tf", '''
output "app_gateway_id"      { value = azurerm_application_gateway.main.id }
output "app_gateway_name"    { value = azurerm_application_gateway.main.name }
output "public_ip_address"   { value = azurerm_public_ip.app_gateway.ip_address }
output "public_ip_id"        { value = azurerm_public_ip.app_gateway.id }
''')

# ==============================================================
# PHASE 3 - JAVA APPLICATION: pom.xml files
# ==============================================================

FRONTEND_POM = '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0
         https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.2.2</version>
    <relativePath/>
  </parent>
  <groupId>com.bank</groupId>
  <artifactId>frontend-service</artifactId>
  <version>1.0.0</version>
  <name>frontend-service</name>
  <description>Digital Banking Web Frontend</description>

  <properties>
    <java.version>17</java.version>
  </properties>

  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-thymeleaf</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webflux</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
    <dependency><groupId>nz.net.ultraq.thymeleaf</groupId><artifactId>thymeleaf-layout-dialect</artifactId></dependency>
    <dependency><groupId>org.thymeleaf.extras</groupId><artifactId>thymeleaf-extras-springsecurity6</artifactId></dependency>
    <dependency><groupId>io.micrometer</groupId><artifactId>micrometer-registry-prometheus</artifactId></dependency>
    <dependency><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId><optional>true</optional></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId><scope>test</scope></dependency>
    <dependency><groupId>io.projectreactor</groupId><artifactId>reactor-test</artifactId><scope>test</scope></dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
        <configuration>
          <excludes>
            <exclude><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId></exclude>
          </excludes>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
'''

CORE_POM = '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0
         https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.2.2</version>
    <relativePath/>
  </parent>
  <groupId>com.bank</groupId>
  <artifactId>banking-core-service</artifactId>
  <version>1.0.0</version>
  <name>banking-core-service</name>
  <description>Digital Banking Core Service</description>

  <properties>
    <java.version>17</java.version>
  </properties>

  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
    <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
    <dependency><groupId>org.flywaydb</groupId><artifactId>flyway-core</artifactId></dependency>
    <dependency><groupId>io.micrometer</groupId><artifactId>micrometer-registry-prometheus</artifactId></dependency>
    <dependency><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId><optional>true</optional></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId><scope>test</scope></dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
        <configuration>
          <excludes>
            <exclude><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId></exclude>
          </excludes>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
'''

TX_POM = '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0
         https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.2.2</version>
    <relativePath/>
  </parent>
  <groupId>com.bank</groupId>
  <artifactId>transaction-service</artifactId>
  <version>1.0.0</version>
  <name>transaction-service</name>
  <description>Digital Banking Transaction Service</description>

  <properties>
    <java.version>17</java.version>
  </properties>

  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webflux</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
    <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
    <dependency><groupId>org.flywaydb</groupId><artifactId>flyway-core</artifactId></dependency>
    <dependency><groupId>io.micrometer</groupId><artifactId>micrometer-registry-prometheus</artifactId></dependency>
    <dependency><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId><optional>true</optional></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId><scope>test</scope></dependency>
    <dependency><groupId>io.projectreactor</groupId><artifactId>reactor-test</artifactId><scope>test</scope></dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
        <configuration>
          <excludes>
            <exclude><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId></exclude>
          </excludes>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
'''

write_file(f"{BASE}/frontend-service/pom.xml", FRONTEND_POM)
write_file(f"{BASE}/banking-core-service/pom.xml", CORE_POM)
write_file(f"{BASE}/transaction-service/pom.xml", TX_POM)

# ==============================================================
# application.yml files
# ==============================================================

write_file(f"{BASE}/frontend-service/src/main/resources/application.yml", '''
server:
  port: 8080
  servlet:
    context-path: /

spring:
  application:
    name: frontend-service
  thymeleaf:
    cache: false
    prefix: classpath:/templates/
    suffix: .html
  web:
    resources:
      add-mappings: true

banking:
  core-service:
    base-url: ${BANKING_CORE_SERVICE_URL:http://banking-core-service:8081}
  transaction-service:
    base-url: ${TRANSACTION_SERVICE_URL:http://transaction-service:8082}

management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics
  endpoint:
    health:
      show-details: always
      probes:
        enabled: true
  health:
    livenessState:
      enabled: true
    readinessState:
      enabled: true

logging:
  level:
    com.bank: INFO
    root: WARN
  pattern:
    console: >
      {"timestamp":"%d{yyyy-MM-dd HH:mm:ss.SSS}","level":"%level",
       "service":"frontend-service","thread":"%thread",
       "logger":"%logger{36}","message":"%msg"}%n
''')

write_file(f"{BASE}/banking-core-service/src/main/resources/application.yml", '''
server:
  port: 8081
  servlet:
    context-path: /

spring:
  application:
    name: banking-core-service
  datasource:
    url: ${DB_URL:jdbc:postgresql://localhost:5432/banking_core}
    username: ${DB_USERNAME:bankingadmin}
    password: ${DB_PASSWORD:password}
    driver-class-name: org.postgresql.Driver
    hikari:
      maximum-pool-size: 10
      minimum-idle: 2
      connection-timeout: 30000
      idle-timeout: 600000
  jpa:
    hibernate:
      ddl-auto: validate
    show-sql: false
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
        format_sql: true
  flyway:
    enabled: true
    locations: classpath:db/migration
    baseline-on-migrate: true

management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics
  endpoint:
    health:
      show-details: always
      probes:
        enabled: true
  health:
    livenessState:
      enabled: true
    readinessState:
      enabled: true

logging:
  level:
    com.bank: INFO
    org.hibernate.SQL: WARN
    root: WARN
  pattern:
    console: >
      {"timestamp":"%d{yyyy-MM-dd HH:mm:ss.SSS}","level":"%level",
       "service":"banking-core-service","thread":"%thread",
       "logger":"%logger{36}","message":"%msg"}%n
''')

write_file(f"{BASE}/transaction-service/src/main/resources/application.yml", '''
server:
  port: 8082
  servlet:
    context-path: /

spring:
  application:
    name: transaction-service
  datasource:
    url: ${DB_URL:jdbc:postgresql://localhost:5432/transaction_db}
    username: ${DB_USERNAME:bankingadmin}
    password: ${DB_PASSWORD:password}
    driver-class-name: org.postgresql.Driver
    hikari:
      maximum-pool-size: 15
      minimum-idle: 3
      connection-timeout: 30000
      idle-timeout: 600000
  jpa:
    hibernate:
      ddl-auto: validate
    show-sql: false
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
  flyway:
    enabled: true
    locations: classpath:db/migration
    baseline-on-migrate: true

banking:
  core-service:
    base-url: ${BANKING_CORE_SERVICE_URL:http://banking-core-service:8081}

management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics
  endpoint:
    health:
      show-details: always
      probes:
        enabled: true
  health:
    livenessState:
      enabled: true
    readinessState:
      enabled: true

logging:
  level:
    com.bank: INFO
    org.hibernate.SQL: WARN
    root: WARN
  pattern:
    console: >
      {"timestamp":"%d{yyyy-MM-dd HH:mm:ss.SSS}","level":"%level",
       "service":"transaction-service","thread":"%thread",
       "logger":"%logger{36}","message":"%msg"}%n
''')

# ==============================================================
# JAVA SOURCE: Banking Core Service
# ==============================================================

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/BankingCoreApplication.java", '''
package com.bank.core;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class BankingCoreApplication {
    public static void main(String[] args) {
        SpringApplication.run(BankingCoreApplication.class, args);
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/model/Customer.java", '''
package com.bank.core.model;

import jakarta.persistence.*;
import jakarta.validation.constraints.*;
import lombok.*;
import java.time.LocalDateTime;
import java.util.List;

@Entity
@Table(name = "customers")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Customer {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @NotBlank(message = "First name is required")
    @Column(name = "first_name", nullable = false)
    private String firstName;

    @NotBlank(message = "Last name is required")
    @Column(name = "last_name", nullable = false)
    private String lastName;

    @NotBlank(message = "Email is required")
    @Email(message = "Email must be valid")
    @Column(name = "email", nullable = false, unique = true)
    private String email;

    @NotBlank(message = "Phone is required")
    @Column(name = "phone")
    private String phone;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at")
    private LocalDateTime updatedAt;

    @OneToMany(mappedBy = "customer", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    private List<Account> accounts;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        updatedAt = LocalDateTime.now();
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = LocalDateTime.now();
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/model/Account.java", '''
package com.bank.core.model;

import jakarta.persistence.*;
import jakarta.validation.constraints.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "accounts")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Account {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "account_number", nullable = false, unique = true)
    private String accountNumber;

    @Enumerated(EnumType.STRING)
    @Column(name = "account_type", nullable = false)
    private AccountType accountType;

    @DecimalMin(value = "0.0", message = "Balance cannot be negative")
    @Column(name = "balance", nullable = false, precision = 19, scale = 4)
    private BigDecimal balance;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false)
    private AccountStatus status;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "customer_id", nullable = false)
    private Customer customer;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at")
    private LocalDateTime updatedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        updatedAt = LocalDateTime.now();
        if (balance == null) balance = BigDecimal.ZERO;
        if (status == null) status = AccountStatus.ACTIVE;
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = LocalDateTime.now();
    }

    public enum AccountType { CHECKING, SAVINGS, LOAN }
    public enum AccountStatus { ACTIVE, INACTIVE, SUSPENDED, CLOSED }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/repository/CustomerRepository.java", '''
package com.bank.core.repository;

import com.bank.core.model.Customer;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.Optional;

@Repository
public interface CustomerRepository extends JpaRepository<Customer, Long> {
    Optional<Customer> findByEmail(String email);
    boolean existsByEmail(String email);
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/repository/AccountRepository.java", '''
package com.bank.core.repository;

import com.bank.core.model.Account;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

@Repository
public interface AccountRepository extends JpaRepository<Account, Long> {
    List<Account> findByCustomerId(Long customerId);
    Optional<Account> findByAccountNumber(String accountNumber);

    @Query("SELECT a.balance FROM Account a WHERE a.id = :id")
    Optional<BigDecimal> findBalanceById(@Param("id") Long id);
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/exception/GlobalExceptionHandler.java", '''
package com.bank.core.exception;

import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;
import java.time.LocalDateTime;
import java.util.*;
import java.util.stream.Collectors;

@RestControllerAdvice
@Slf4j
public class GlobalExceptionHandler {

    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ErrorResponse> handleResourceNotFound(ResourceNotFoundException ex) {
        log.warn("Resource not found: {}", ex.getMessage());
        return ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(ErrorResponse.of(HttpStatus.NOT_FOUND.value(), ex.getMessage()));
    }

    @ExceptionHandler(DuplicateResourceException.class)
    public ResponseEntity<ErrorResponse> handleDuplicate(DuplicateResourceException ex) {
        log.warn("Duplicate resource: {}", ex.getMessage());
        return ResponseEntity.status(HttpStatus.CONFLICT)
            .body(ErrorResponse.of(HttpStatus.CONFLICT.value(), ex.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ErrorResponse> handleValidation(MethodArgumentNotValidException ex) {
        List<String> errors = ex.getBindingResult().getFieldErrors().stream()
            .map(fe -> fe.getField() + ": " + fe.getDefaultMessage())
            .collect(Collectors.toList());
        log.warn("Validation failed: {}", errors);
        return ResponseEntity.status(HttpStatus.BAD_REQUEST)
            .body(ErrorResponse.of(HttpStatus.BAD_REQUEST.value(), "Validation failed", errors));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleGeneral(Exception ex) {
        log.error("Unexpected error", ex);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(ErrorResponse.of(500, "Internal server error"));
    }

    public record ErrorResponse(int status, String message, List<String> errors, LocalDateTime timestamp) {
        static ErrorResponse of(int status, String message) {
            return new ErrorResponse(status, message, null, LocalDateTime.now());
        }
        static ErrorResponse of(int status, String message, List<String> errors) {
            return new ErrorResponse(status, message, errors, LocalDateTime.now());
        }
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/exception/ResourceNotFoundException.java", '''
package com.bank.core.exception;
public class ResourceNotFoundException extends RuntimeException {
    public ResourceNotFoundException(String message) { super(message); }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/exception/DuplicateResourceException.java", '''
package com.bank.core.exception;
public class DuplicateResourceException extends RuntimeException {
    public DuplicateResourceException(String message) { super(message); }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/exception/InsufficientFundsException.java", '''
package com.bank.core.exception;
public class InsufficientFundsException extends RuntimeException {
    public InsufficientFundsException(String message) { super(message); }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/service/CustomerService.java", '''
package com.bank.core.service;

import com.bank.core.exception.*;
import com.bank.core.model.Customer;
import com.bank.core.repository.CustomerRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;

@Service
@RequiredArgsConstructor
@Slf4j
@Transactional
public class CustomerService {

    private final CustomerRepository customerRepository;

    public Customer createCustomer(Customer customer) {
        log.info("Creating customer with email: {}", customer.getEmail());
        if (customerRepository.existsByEmail(customer.getEmail())) {
            throw new DuplicateResourceException("Customer with email already exists: " + customer.getEmail());
        }
        Customer saved = customerRepository.save(customer);
        log.info("Customer created with id: {}", saved.getId());
        return saved;
    }

    @Transactional(readOnly = true)
    public Customer getCustomer(Long id) {
        return customerRepository.findById(id)
            .orElseThrow(() -> new ResourceNotFoundException("Customer not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public List<Customer> getAllCustomers() {
        return customerRepository.findAll();
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/service/AccountService.java", '''
package com.bank.core.service;

import com.bank.core.exception.*;
import com.bank.core.model.Account;
import com.bank.core.model.Customer;
import com.bank.core.repository.AccountRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
@Transactional
public class AccountService {

    private final AccountRepository accountRepository;
    private final CustomerService customerService;

    public Account createAccount(Long customerId, Account.AccountType accountType) {
        log.info("Creating {} account for customer id: {}", accountType, customerId);
        Customer customer = customerService.getCustomer(customerId);
        Account account = Account.builder()
            .accountNumber(generateAccountNumber())
            .accountType(accountType)
            .balance(BigDecimal.ZERO)
            .status(Account.AccountStatus.ACTIVE)
            .customer(customer)
            .build();
        Account saved = accountRepository.save(account);
        log.info("Account created: {} for customer: {}", saved.getAccountNumber(), customerId);
        return saved;
    }

    @Transactional(readOnly = true)
    public Account getAccount(Long id) {
        return accountRepository.findById(id)
            .orElseThrow(() -> new ResourceNotFoundException("Account not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public BigDecimal getBalance(Long id) {
        return accountRepository.findBalanceById(id)
            .orElseThrow(() -> new ResourceNotFoundException("Account not found with id: " + id));
    }

    @Transactional(readOnly = true)
    public List<Account> getAccountsByCustomer(Long customerId) {
        customerService.getCustomer(customerId); // validate customer exists
        return accountRepository.findByCustomerId(customerId);
    }

    public void updateBalance(Long id, BigDecimal amount) {
        Account account = getAccount(id);
        BigDecimal newBalance = account.getBalance().add(amount);
        if (newBalance.compareTo(BigDecimal.ZERO) < 0) {
            throw new InsufficientFundsException("Insufficient funds in account: " + id);
        }
        account.setBalance(newBalance);
        accountRepository.save(account);
    }

    private String generateAccountNumber() {
        return "BANK" + UUID.randomUUID().toString().replace("-", "").substring(0, 12).toUpperCase();
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/controller/CustomerController.java", '''
package com.bank.core.controller;

import com.bank.core.model.Customer;
import com.bank.core.service.CustomerService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/customers")
@RequiredArgsConstructor
@Slf4j
public class CustomerController {

    private final CustomerService customerService;

    @PostMapping
    public ResponseEntity<Customer> createCustomer(@Valid @RequestBody Customer customer) {
        Customer created = customerService.createCustomer(customer);
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }

    @GetMapping("/{id}")
    public ResponseEntity<Customer> getCustomer(@PathVariable Long id) {
        return ResponseEntity.ok(customerService.getCustomer(id));
    }

    @GetMapping
    public ResponseEntity<List<Customer>> getAllCustomers() {
        return ResponseEntity.ok(customerService.getAllCustomers());
    }
}
''')

write_file(f"{BASE}/banking-core-service/src/main/java/com/bank/core/controller/AccountController.java", '''
package com.bank.core.controller;

import com.bank.core.model.Account;
import com.bank.core.service.AccountService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/accounts")
@RequiredArgsConstructor
@Slf4j
public class AccountController {

    private final AccountService accountService;

    @PostMapping
    public ResponseEntity<Account> createAccount(@Valid @RequestBody CreateAccountRequest request) {
        Account created = accountService.createAccount(request.customerId(), request.accountType());
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }

    @GetMapping("/{id}")
    public ResponseEntity<Account> getAccount(@PathVariable Long id) {
        return ResponseEntity.ok(accountService.getAccount(id));
    }

    @GetMapping("/{id}/balance")
    public ResponseEntity<BalanceResponse> getBalance(@PathVariable Long id) {
        BigDecimal balance = accountService.getBalance(id);
        return ResponseEntity.ok(new BalanceResponse(id, balance));
    }

    @GetMapping("/customer/{customerId}")
    public ResponseEntity<List<Account>> getAccountsByCustomer(@PathVariable Long customerId) {
        return ResponseEntity.ok(accountService.getAccountsByCustomer(customerId));
    }

    @PutMapping("/{id}/balance")
    public ResponseEntity<Void> updateBalance(@PathVariable Long id, @RequestBody BalanceUpdateRequest request) {
        accountService.updateBalance(id, request.amount());
        return ResponseEntity.ok().build();
    }

    public record CreateAccountRequest(
        @NotNull Long customerId,
        @NotNull Account.AccountType accountType
    ) {}

    public record BalanceResponse(Long accountId, BigDecimal balance) {}
    public record BalanceUpdateRequest(BigDecimal amount) {}
}
''')

# DB Migration for banking-core
write_file(f"{BASE}/banking-core-service/src/main/resources/db/migration/V1__init_schema.sql", '''
CREATE TABLE IF NOT EXISTS customers (
    id          BIGSERIAL PRIMARY KEY,
    first_name  VARCHAR(100) NOT NULL,
    last_name   VARCHAR(100) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    phone       VARCHAR(20),
    created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS accounts (
    id              BIGSERIAL PRIMARY KEY,
    account_number  VARCHAR(50) NOT NULL UNIQUE,
    account_type    VARCHAR(20) NOT NULL,
    balance         NUMERIC(19, 4) NOT NULL DEFAULT 0.0000,
    status          VARCHAR(20) NOT NULL DEFAULT \'ACTIVE\',
    customer_id     BIGINT NOT NULL REFERENCES customers(id),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_accounts_account_number ON accounts(account_number);
CREATE INDEX idx_customers_email ON customers(email);
''')

# ==============================================================
# JAVA SOURCE: Transaction Service
# ==============================================================

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/TransactionApplication.java", '''
package com.bank.transaction;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class TransactionApplication {
    public static void main(String[] args) {
        SpringApplication.run(TransactionApplication.class, args);
    }
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/model/Transaction.java", '''
package com.bank.transaction.model;

import jakarta.persistence.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "transactions")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Transaction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "reference_number", nullable = false, unique = true)
    private String referenceNumber;

    @Enumerated(EnumType.STRING)
    @Column(name = "transaction_type", nullable = false)
    private TransactionType transactionType;

    @Column(name = "source_account_id")
    private Long sourceAccountId;

    @Column(name = "target_account_id")
    private Long targetAccountId;

    @Column(name = "amount", nullable = false, precision = 19, scale = 4)
    private BigDecimal amount;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false)
    private TransactionStatus status;

    @Column(name = "description")
    private String description;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        if (status == null) status = TransactionStatus.COMPLETED;
    }

    public enum TransactionType { DEPOSIT, WITHDRAWAL, TRANSFER }
    public enum TransactionStatus { PENDING, COMPLETED, FAILED, REVERSED }
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/repository/TransactionRepository.java", '''
package com.bank.transaction.repository;

import com.bank.transaction.model.Transaction;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface TransactionRepository extends JpaRepository<Transaction, Long> {

    @Query("SELECT t FROM Transaction t WHERE t.sourceAccountId = :accountId OR t.targetAccountId = :accountId ORDER BY t.createdAt DESC")
    List<Transaction> findByAccountId(@Param("accountId") Long accountId);
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/config/WebClientConfig.java", '''
package com.bank.transaction.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Value("${banking.core-service.base-url}")
    private String coreServiceBaseUrl;

    @Bean
    public WebClient bankingCoreWebClient(WebClient.Builder builder) {
        return builder
            .baseUrl(coreServiceBaseUrl)
            .defaultHeader("Content-Type", "application/json")
            .defaultHeader("Accept", "application/json")
            .build();
    }
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/service/TransactionService.java", '''
package com.bank.transaction.service;

import com.bank.transaction.exception.*;
import com.bank.transaction.model.Transaction;
import com.bank.transaction.repository.TransactionRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
@Transactional
public class TransactionService {

    private final TransactionRepository transactionRepository;
    private final WebClient bankingCoreWebClient;

    public Transaction deposit(Long accountId, BigDecimal amount, String description) {
        log.info("Processing deposit of {} to account {}", amount, accountId);
        validateAccount(accountId);
        updateBalance(accountId, amount);

        Transaction transaction = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.DEPOSIT)
            .targetAccountId(accountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(transaction);
    }

    public Transaction withdraw(Long accountId, BigDecimal amount, String description) {
        log.info("Processing withdrawal of {} from account {}", amount, accountId);
        validateAccount(accountId);
        updateBalance(accountId, amount.negate());

        Transaction transaction = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.WITHDRAWAL)
            .sourceAccountId(accountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(transaction);
    }

    public Transaction transfer(Long fromAccountId, Long toAccountId, BigDecimal amount, String description) {
        log.info("Processing transfer of {} from account {} to account {}", amount, fromAccountId, toAccountId);
        validateAccount(fromAccountId);
        validateAccount(toAccountId);
        updateBalance(fromAccountId, amount.negate());
        updateBalance(toAccountId, amount);

        Transaction transaction = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.TRANSFER)
            .sourceAccountId(fromAccountId)
            .targetAccountId(toAccountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(transaction);
    }

    @Transactional(readOnly = true)
    public List<Transaction> getTransactionsByAccount(Long accountId) {
        return transactionRepository.findByAccountId(accountId);
    }

    private void validateAccount(Long accountId) {
        try {
            bankingCoreWebClient.get()
                .uri("/api/accounts/{id}", accountId)
                .retrieve()
                .toBodilessEntity()
                .block();
        } catch (WebClientResponseException ex) {
            if (ex.getStatusCode() == HttpStatus.NOT_FOUND) {
                throw new ResourceNotFoundException("Account not found: " + accountId);
            }
            throw new ServiceException("Failed to validate account: " + ex.getMessage());
        }
    }

    private void updateBalance(Long accountId, BigDecimal amount) {
        try {
            bankingCoreWebClient.put()
                .uri("/api/accounts/{id}/balance", accountId)
                .bodyValue(Map.of("amount", amount))
                .retrieve()
                .toBodilessEntity()
                .block();
        } catch (WebClientResponseException ex) {
            if (ex.getStatusCode() == HttpStatus.CONFLICT || ex.getStatusCode().value() == 422) {
                throw new InsufficientFundsException("Insufficient funds in account: " + accountId);
            }
            throw new ServiceException("Failed to update balance: " + ex.getMessage());
        }
    }

    private String generateReference() {
        return "TXN" + UUID.randomUUID().toString().replace("-", "").substring(0, 15).toUpperCase();
    }
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/controller/TransactionController.java", '''
package com.bank.transaction.controller;

import com.bank.transaction.model.Transaction;
import com.bank.transaction.service.TransactionService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/transactions")
@RequiredArgsConstructor
@Slf4j
public class TransactionController {

    private final TransactionService transactionService;

    @PostMapping("/deposit")
    public ResponseEntity<Transaction> deposit(@Valid @RequestBody DepositRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.deposit(req.accountId(), req.amount(), req.description()));
    }

    @PostMapping("/withdraw")
    public ResponseEntity<Transaction> withdraw(@Valid @RequestBody WithdrawRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.withdraw(req.accountId(), req.amount(), req.description()));
    }

    @PostMapping("/transfer")
    public ResponseEntity<Transaction> transfer(@Valid @RequestBody TransferRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.transfer(req.fromAccountId(), req.toAccountId(), req.amount(), req.description()));
    }

    @GetMapping("/account/{accountId}")
    public ResponseEntity<List<Transaction>> getTransactions(@PathVariable Long accountId) {
        return ResponseEntity.ok(transactionService.getTransactionsByAccount(accountId));
    }

    public record DepositRequest(
        @NotNull Long accountId,
        @NotNull @DecimalMin("0.01") BigDecimal amount,
        String description
    ) {}

    public record WithdrawRequest(
        @NotNull Long accountId,
        @NotNull @DecimalMin("0.01") BigDecimal amount,
        String description
    ) {}

    public record TransferRequest(
        @NotNull Long fromAccountId,
        @NotNull Long toAccountId,
        @NotNull @DecimalMin("0.01") BigDecimal amount,
        String description
    ) {}
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/exception/GlobalExceptionHandler.java", '''
package com.bank.transaction.exception;

import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;
import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@RestControllerAdvice
@Slf4j
public class GlobalExceptionHandler {

    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ErrorResponse> handleNotFound(ResourceNotFoundException ex) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(ErrorResponse.of(404, ex.getMessage()));
    }

    @ExceptionHandler(InsufficientFundsException.class)
    public ResponseEntity<ErrorResponse> handleInsufficientFunds(InsufficientFundsException ex) {
        return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY).body(ErrorResponse.of(422, ex.getMessage()));
    }

    @ExceptionHandler(ServiceException.class)
    public ResponseEntity<ErrorResponse> handleService(ServiceException ex) {
        log.error("Service error: {}", ex.getMessage());
        return ResponseEntity.status(HttpStatus.BAD_GATEWAY).body(ErrorResponse.of(502, ex.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ErrorResponse> handleValidation(MethodArgumentNotValidException ex) {
        List<String> errors = ex.getBindingResult().getFieldErrors().stream()
            .map(fe -> fe.getField() + ": " + fe.getDefaultMessage()).collect(Collectors.toList());
        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(ErrorResponse.of(400, "Validation failed", errors));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleGeneral(Exception ex) {
        log.error("Unexpected error", ex);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(ErrorResponse.of(500, "Internal server error"));
    }

    public record ErrorResponse(int status, String message, List<String> errors, LocalDateTime timestamp) {
        static ErrorResponse of(int status, String message) {
            return new ErrorResponse(status, message, null, LocalDateTime.now());
        }
        static ErrorResponse of(int status, String message, List<String> errors) {
            return new ErrorResponse(status, message, errors, LocalDateTime.now());
        }
    }
}
''')

write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/exception/ResourceNotFoundException.java",
    'package com.bank.transaction.exception;\npublic class ResourceNotFoundException extends RuntimeException { public ResourceNotFoundException(String msg){super(msg);} }')
write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/exception/InsufficientFundsException.java",
    'package com.bank.transaction.exception;\npublic class InsufficientFundsException extends RuntimeException { public InsufficientFundsException(String msg){super(msg);} }')
write_file(f"{BASE}/transaction-service/src/main/java/com/bank/transaction/exception/ServiceException.java",
    'package com.bank.transaction.exception;\npublic class ServiceException extends RuntimeException { public ServiceException(String msg){super(msg);} }')

write_file(f"{BASE}/transaction-service/src/main/resources/db/migration/V1__init_schema.sql", '''
CREATE TABLE IF NOT EXISTS transactions (
    id                BIGSERIAL PRIMARY KEY,
    reference_number  VARCHAR(50)    NOT NULL UNIQUE,
    transaction_type  VARCHAR(20)    NOT NULL,
    source_account_id BIGINT,
    target_account_id BIGINT,
    amount            NUMERIC(19,4)  NOT NULL,
    status            VARCHAR(20)    NOT NULL DEFAULT \'COMPLETED\',
    description       VARCHAR(500),
    created_at        TIMESTAMP      NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transactions_source ON transactions(source_account_id);
CREATE INDEX idx_transactions_target ON transactions(target_account_id);
CREATE INDEX idx_transactions_type   ON transactions(transaction_type);
CREATE INDEX idx_transactions_date   ON transactions(created_at);
''')

# ==============================================================
# JAVA SOURCE: Frontend Service
# ==============================================================

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/FrontendApplication.java", '''
package com.bank.frontend;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class FrontendApplication {
    public static void main(String[] args) {
        SpringApplication.run(FrontendApplication.class, args);
    }
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/config/WebClientConfig.java", '''
package com.bank.frontend.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Value("${banking.core-service.base-url}")
    private String coreServiceUrl;

    @Value("${banking.transaction-service.base-url}")
    private String transactionServiceUrl;

    @Bean("coreWebClient")
    public WebClient coreWebClient(WebClient.Builder builder) {
        return builder.baseUrl(coreServiceUrl)
            .defaultHeader("Content-Type", "application/json")
            .build();
    }

    @Bean("transactionWebClient")
    public WebClient transactionWebClient(WebClient.Builder builder) {
        return builder.baseUrl(transactionServiceUrl)
            .defaultHeader("Content-Type", "application/json")
            .build();
    }
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/model/CustomerDto.java", '''
package com.bank.frontend.model;

import jakarta.validation.constraints.*;
import lombok.*;

@Data @NoArgsConstructor @AllArgsConstructor @Builder
public class CustomerDto {
    private Long id;
    @NotBlank private String firstName;
    @NotBlank private String lastName;
    @Email @NotBlank private String email;
    private String phone;
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/model/AccountDto.java", '''
package com.bank.frontend.model;

import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data @NoArgsConstructor @AllArgsConstructor @Builder
public class AccountDto {
    private Long id;
    private String accountNumber;
    private String accountType;
    private BigDecimal balance;
    private String status;
    private Long customerId;
    private LocalDateTime createdAt;
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/model/TransactionDto.java", '''
package com.bank.frontend.model;

import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data @NoArgsConstructor @AllArgsConstructor @Builder
public class TransactionDto {
    private Long id;
    private String referenceNumber;
    private String transactionType;
    private Long sourceAccountId;
    private Long targetAccountId;
    private BigDecimal amount;
    private String status;
    private String description;
    private LocalDateTime createdAt;
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/service/BankingApiService.java", '''
package com.bank.frontend.service;

import com.bank.frontend.model.*;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import java.math.BigDecimal;
import java.util.*;

@Service
@Slf4j
public class BankingApiService {

    private final WebClient coreWebClient;
    private final WebClient transactionWebClient;

    public BankingApiService(@Qualifier("coreWebClient") WebClient coreWebClient,
                             @Qualifier("transactionWebClient") WebClient transactionWebClient) {
        this.coreWebClient = coreWebClient;
        this.transactionWebClient = transactionWebClient;
    }

    public CustomerDto createCustomer(CustomerDto dto) {
        return coreWebClient.post().uri("/api/customers")
            .bodyValue(dto).retrieve()
            .bodyToMono(CustomerDto.class).block();
    }

    public List<CustomerDto> getAllCustomers() {
        return coreWebClient.get().uri("/api/customers").retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<CustomerDto>>() {}).block();
    }

    public CustomerDto getCustomer(Long id) {
        return coreWebClient.get().uri("/api/customers/{id}", id).retrieve()
            .bodyToMono(CustomerDto.class).block();
    }

    public AccountDto createAccount(Long customerId, String accountType) {
        Map<String, Object> request = Map.of("customerId", customerId, "accountType", accountType);
        return coreWebClient.post().uri("/api/accounts")
            .bodyValue(request).retrieve()
            .bodyToMono(AccountDto.class).block();
    }

    public List<AccountDto> getAccountsByCustomer(Long customerId) {
        return coreWebClient.get().uri("/api/accounts/customer/{id}", customerId).retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<AccountDto>>() {}).block();
    }

    public AccountDto getAccount(Long id) {
        return coreWebClient.get().uri("/api/accounts/{id}", id).retrieve()
            .bodyToMono(AccountDto.class).block();
    }

    public TransactionDto deposit(Long accountId, BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("accountId", accountId); req.put("amount", amount); req.put("description", description);
        return transactionWebClient.post().uri("/api/transactions/deposit")
            .bodyValue(req).retrieve().bodyToMono(TransactionDto.class).block();
    }

    public TransactionDto withdraw(Long accountId, BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("accountId", accountId); req.put("amount", amount); req.put("description", description);
        return transactionWebClient.post().uri("/api/transactions/withdraw")
            .bodyValue(req).retrieve().bodyToMono(TransactionDto.class).block();
    }

    public TransactionDto transfer(Long fromId, Long toId, BigDecimal amount, String description) {
        Map<String, Object> req = new HashMap<>();
        req.put("fromAccountId", fromId); req.put("toAccountId", toId);
        req.put("amount", amount); req.put("description", description);
        return transactionWebClient.post().uri("/api/transactions/transfer")
            .bodyValue(req).retrieve().bodyToMono(TransactionDto.class).block();
    }

    public List<TransactionDto> getTransactionsByAccount(Long accountId) {
        return transactionWebClient.get().uri("/api/transactions/account/{id}", accountId).retrieve()
            .bodyToMono(new ParameterizedTypeReference<List<TransactionDto>>() {}).block();
    }
}
''')

write_file(f"{BASE}/frontend-service/src/main/java/com/bank/frontend/controller/DashboardController.java", '''
package com.bank.frontend.controller;

import com.bank.frontend.model.*;
import com.bank.frontend.service.BankingApiService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.validation.BindingResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import java.math.BigDecimal;

@Controller
@RequiredArgsConstructor
@Slf4j
public class DashboardController {

    private final BankingApiService bankingApiService;

    @GetMapping("/")
    public String dashboard(Model model) {
        model.addAttribute("customers", bankingApiService.getAllCustomers());
        return "dashboard";
    }

    // ---- Customers ----
    @GetMapping("/customers/new")
    public String newCustomerForm(Model model) {
        model.addAttribute("customer", new CustomerDto());
        return "customer/form";
    }

    @PostMapping("/customers")
    public String createCustomer(@Valid @ModelAttribute("customer") CustomerDto dto,
                                 BindingResult result, RedirectAttributes redirectAttributes) {
        if (result.hasErrors()) return "customer/form";
        try {
            CustomerDto created = bankingApiService.createCustomer(dto);
            redirectAttributes.addFlashAttribute("success", "Customer created: " + created.getFirstName());
            return "redirect:/";
        } catch (Exception ex) {
            redirectAttributes.addFlashAttribute("error", "Failed: " + ex.getMessage());
            return "redirect:/customers/new";
        }
    }

    // ---- Accounts ----
    @GetMapping("/accounts/new")
    public String newAccountForm(Model model) {
        model.addAttribute("customers", bankingApiService.getAllCustomers());
        return "account/form";
    }

    @PostMapping("/accounts")
    public String createAccount(@RequestParam Long customerId, @RequestParam String accountType,
                                RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.createAccount(customerId, accountType);
            redirectAttributes.addFlashAttribute("success", "Account created successfully");
        } catch (Exception ex) {
            redirectAttributes.addFlashAttribute("error", "Failed: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @GetMapping("/accounts/{customerId}")
    public String viewAccounts(@PathVariable Long customerId, Model model) {
        model.addAttribute("accounts", bankingApiService.getAccountsByCustomer(customerId));
        model.addAttribute("customer", bankingApiService.getCustomer(customerId));
        return "account/list";
    }

    // ---- Transactions ----
    @GetMapping("/transactions/new")
    public String transactionForm(Model model) {
        model.addAttribute("customers", bankingApiService.getAllCustomers());
        return "transaction/form";
    }

    @PostMapping("/transactions/deposit")
    public String deposit(@RequestParam Long accountId, @RequestParam BigDecimal amount,
                          @RequestParam(required = false) String description,
                          RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.deposit(accountId, amount, description);
            redirectAttributes.addFlashAttribute("success", "Deposit successful");
        } catch (Exception ex) {
            redirectAttributes.addFlashAttribute("error", "Deposit failed: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @PostMapping("/transactions/transfer")
    public String transfer(@RequestParam Long fromAccountId, @RequestParam Long toAccountId,
                           @RequestParam BigDecimal amount,
                           @RequestParam(required = false) String description,
                           RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.transfer(fromAccountId, toAccountId, amount, description);
            redirectAttributes.addFlashAttribute("success", "Transfer successful");
        } catch (Exception ex) {
            redirectAttributes.addFlashAttribute("error", "Transfer failed: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @GetMapping("/transactions/{accountId}")
    public String viewTransactions(@PathVariable Long accountId, Model model) {
        model.addAttribute("transactions", bankingApiService.getTransactionsByAccount(accountId));
        model.addAttribute("account", bankingApiService.getAccount(accountId));
        return "transaction/list";
    }
}
''')

# Thymeleaf Templates
write_file(f"{BASE}/frontend-service/src/main/resources/templates/layout.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" lang="en">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Digital Banking Platform</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: "Segoe UI", sans-serif; background: #f0f2f5; color: #1a1a2e; }
        .navbar { background: linear-gradient(135deg, #1a1a2e, #16213e); color: white; padding: 1rem 2rem;
                  display: flex; justify-content: space-between; align-items: center; box-shadow: 0 2px 10px rgba(0,0,0,0.3); }
        .navbar h1 { font-size: 1.5rem; letter-spacing: 1px; }
        .nav-links a { color: #e2e8f0; text-decoration: none; margin-left: 1.5rem; font-size: 0.95rem; transition: color 0.2s; }
        .nav-links a:hover { color: #63b3ed; }
        .container { max-width: 1200px; margin: 2rem auto; padding: 0 1rem; }
        .card { background: white; border-radius: 12px; padding: 1.5rem; margin-bottom: 1.5rem;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .card-header { font-size: 1.1rem; font-weight: 600; color: #2d3748; margin-bottom: 1rem;
                       padding-bottom: 0.75rem; border-bottom: 2px solid #e2e8f0; }
        .btn { display: inline-block; padding: 0.6rem 1.4rem; border: none; border-radius: 8px;
               cursor: pointer; font-size: 0.9rem; font-weight: 500; text-decoration: none; transition: all 0.2s; }
        .btn-primary { background: #3182ce; color: white; }
        .btn-primary:hover { background: #2b6cb0; transform: translateY(-1px); }
        .btn-success { background: #38a169; color: white; }
        .btn-success:hover { background: #2f855a; }
        .btn-warning { background: #d69e2e; color: white; }
        .btn-danger  { background: #e53e3e; color: white; }
        .btn-sm { padding: 0.35rem 0.9rem; font-size: 0.82rem; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 0.75rem 1rem; text-align: left; border-bottom: 1px solid #e2e8f0; }
        th { background: #f7fafc; font-weight: 600; color: #4a5568; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.5px; }
        tr:hover td { background: #f7fafc; }
        .badge { display: inline-block; padding: 0.25rem 0.65rem; border-radius: 12px; font-size: 0.78rem; font-weight: 600; }
        .badge-active { background: #c6f6d5; color: #276749; }
        .badge-inactive { background: #fed7d7; color: #9b2c2c; }
        .badge-completed { background: #bee3f8; color: #2a69ac; }
        .badge-deposit { background: #c6f6d5; color: #276749; }
        .badge-withdrawal { background: #fed7d7; color: #9b2c2c; }
        .badge-transfer { background: #fefcbf; color: #7b6608; }
        .alert { padding: 0.9rem 1.2rem; border-radius: 8px; margin-bottom: 1rem; font-size: 0.9rem; }
        .alert-success { background: #c6f6d5; color: #276749; border-left: 4px solid #38a169; }
        .alert-error   { background: #fed7d7; color: #9b2c2c; border-left: 4px solid #e53e3e; }
        .form-group { margin-bottom: 1.2rem; }
        .form-group label { display: block; margin-bottom: 0.4rem; font-weight: 500; color: #4a5568; font-size: 0.9rem; }
        .form-group input, .form-group select { width: 100%; padding: 0.65rem 0.9rem; border: 1px solid #cbd5e0;
            border-radius: 8px; font-size: 0.9rem; transition: border-color 0.2s; }
        .form-group input:focus, .form-group select:focus { outline: none; border-color: #3182ce; box-shadow: 0 0 0 3px rgba(49,130,206,0.15); }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
        .stat-card { background: white; border-radius: 12px; padding: 1.2rem; text-align: center;
                     box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .stat-card .stat-value { font-size: 2rem; font-weight: 700; color: #3182ce; }
        .stat-card .stat-label { color: #718096; font-size: 0.85rem; margin-top: 0.3rem; }
        .action-buttons { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1rem; }
        footer { text-align: center; padding: 1.5rem; color: #718096; font-size: 0.82rem; margin-top: 2rem; }
    </style>
</head>
<body>
<nav class="navbar">
    <h1>&#127981; Digital Banking Platform</h1>
    <div class="nav-links">
        <a th:href="@{/}">Dashboard</a>
        <a th:href="@{/customers/new}">New Customer</a>
        <a th:href="@{/accounts/new}">New Account</a>
        <a th:href="@{/transactions/new}">Transactions</a>
    </div>
</nav>
<div class="container">
    <div th:if="${success}" class="alert alert-success" th:text="${success}"></div>
    <div th:if="${error}"   class="alert alert-error"   th:text="${error}"></div>
    <th:block th:replace="${content}" />
</div>
<footer>Digital Banking Platform &copy; 2024 | Cloud-Native AKS Deployment</footer>
</body>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/dashboard.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-value" th:text="${#lists.size(customers)}">0</div>
            <div class="stat-label">Total Customers</div>
        </div>
    </div>
    <div class="action-buttons">
        <a th:href="@{/customers/new}" class="btn btn-primary">+ New Customer</a>
        <a th:href="@{/accounts/new}"  class="btn btn-success">+ New Account</a>
        <a th:href="@{/transactions/new}" class="btn btn-warning">&#8652; Transfer Money</a>
    </div>
    <div class="card">
        <div class="card-header">Customers</div>
        <table>
            <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Actions</th></tr></thead>
            <tbody>
            <tr th:each="c : ${customers}">
                <td th:text="${c.id}"></td>
                <td th:text="${c.firstName + ' ' + c.lastName}"></td>
                <td th:text="${c.email}"></td>
                <td th:text="${c.phone}"></td>
                <td>
                    <a th:href="@{/accounts/{id}(id=${c.id})}" class="btn btn-primary btn-sm">Accounts</a>
                </td>
            </tr>
            <tr th:if="${#lists.isEmpty(customers)}">
                <td colspan="5" style="text-align:center;color:#718096;">No customers yet. Create one above.</td>
            </tr>
            </tbody>
        </table>
    </div>
</th:block>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/customer/form.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div class="card" style="max-width:560px;margin:0 auto;">
        <div class="card-header">Create New Customer</div>
        <form th:action="@{/customers}" th:object="${customer}" method="post">
            <div class="form-group">
                <label>First Name</label>
                <input type="text" th:field="*{firstName}" placeholder="John" required/>
            </div>
            <div class="form-group">
                <label>Last Name</label>
                <input type="text" th:field="*{lastName}" placeholder="Doe" required/>
            </div>
            <div class="form-group">
                <label>Email</label>
                <input type="email" th:field="*{email}" placeholder="john.doe@email.com" required/>
            </div>
            <div class="form-group">
                <label>Phone</label>
                <input type="text" th:field="*{phone}" placeholder="+1-555-0100"/>
            </div>
            <div style="display:flex;gap:1rem;">
                <button type="submit" class="btn btn-primary">Create Customer</button>
                <a th:href="@{/}" class="btn btn-warning">Cancel</a>
            </div>
        </form>
    </div>
</th:block>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/account/form.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div class="card" style="max-width:480px;margin:0 auto;">
        <div class="card-header">Create New Account</div>
        <form th:action="@{/accounts}" method="post">
            <div class="form-group">
                <label>Customer</label>
                <select name="customerId" required>
                    <option value="">-- Select Customer --</option>
                    <option th:each="c : ${customers}" th:value="${c.id}"
                            th:text="${c.firstName + ' ' + c.lastName + ' (' + c.email + ')'}"></option>
                </select>
            </div>
            <div class="form-group">
                <label>Account Type</label>
                <select name="accountType" required>
                    <option value="CHECKING">Checking</option>
                    <option value="SAVINGS">Savings</option>
                    <option value="LOAN">Loan</option>
                </select>
            </div>
            <div style="display:flex;gap:1rem;">
                <button type="submit" class="btn btn-success">Create Account</button>
                <a th:href="@{/}" class="btn btn-warning">Cancel</a>
            </div>
        </form>
    </div>
</th:block>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/account/list.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div class="card">
        <div class="card-header">
            Accounts for <span th:text="${customer.firstName + ' ' + customer.lastName}"></span>
        </div>
        <table>
            <thead><tr><th>Account #</th><th>Type</th><th>Balance</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
            <tr th:each="a : ${accounts}">
                <td th:text="${a.accountNumber}"></td>
                <td th:text="${a.accountType}"></td>
                <td th:text="${'$' + #numbers.formatDecimal(a.balance, 1, 2)}"></td>
                <td><span class="badge" th:classappend="${a.status == 'ACTIVE'} ? 'badge-active' : 'badge-inactive'"
                          th:text="${a.status}"></span></td>
                <td><a th:href="@{/transactions/{id}(id=${a.id})}" class="btn btn-primary btn-sm">History</a></td>
            </tr>
            </tbody>
        </table>
        <div style="margin-top:1rem;"><a th:href="@{/}" class="btn btn-warning">Back</a></div>
    </div>
</th:block>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/transaction/form.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.5rem;">
        <div class="card">
            <div class="card-header">&#8595; Deposit</div>
            <form th:action="@{/transactions/deposit}" method="post">
                <div class="form-group"><label>Account ID</label><input type="number" name="accountId" required/></div>
                <div class="form-group"><label>Amount ($)</label><input type="number" name="amount" step="0.01" min="0.01" required/></div>
                <div class="form-group"><label>Description</label><input type="text" name="description" placeholder="Optional"/></div>
                <button type="submit" class="btn btn-success">Deposit</button>
            </form>
        </div>
        <div class="card">
            <div class="card-header">&#8652; Transfer</div>
            <form th:action="@{/transactions/transfer}" method="post">
                <div class="form-group"><label>From Account ID</label><input type="number" name="fromAccountId" required/></div>
                <div class="form-group"><label>To Account ID</label><input type="number" name="toAccountId" required/></div>
                <div class="form-group"><label>Amount ($)</label><input type="number" name="amount" step="0.01" min="0.01" required/></div>
                <div class="form-group"><label>Description</label><input type="text" name="description" placeholder="Optional"/></div>
                <button type="submit" class="btn btn-primary">Transfer</button>
            </form>
        </div>
    </div>
    <div style="margin-top:1rem;"><a th:href="@{/}" class="btn btn-warning">Back to Dashboard</a></div>
</th:block>
</html>
''')

write_file(f"{BASE}/frontend-service/src/main/resources/templates/transaction/list.html", '''<!DOCTYPE html>
<html xmlns:th="http://www.thymeleaf.org" th:replace="~{layout :: html(content=~{::content})}">
<th:block th:fragment="content">
    <div class="card">
        <div class="card-header">
            Transaction History — Account <span th:text="${account.accountNumber}"></span>
        </div>
        <table>
            <thead><tr><th>Reference</th><th>Type</th><th>Amount</th><th>Status</th><th>Date</th></tr></thead>
            <tbody>
            <tr th:each="t : ${transactions}">
                <td th:text="${t.referenceNumber}"></td>
                <td><span class="badge"
                          th:classappend="${t.transactionType == 'DEPOSIT'} ? 'badge-deposit' : (${t.transactionType == 'WITHDRAWAL'} ? 'badge-withdrawal' : 'badge-transfer')"
                          th:text="${t.transactionType}"></span></td>
                <td th:text="${'$' + #numbers.formatDecimal(t.amount, 1, 2)}"></td>
                <td><span class="badge badge-completed" th:text="${t.status}"></span></td>
                <td th:text="${#temporals.format(t.createdAt, 'MMM dd, yyyy HH:mm')}"></td>
            </tr>
            <tr th:if="${#lists.isEmpty(transactions)}">
                <td colspan="5" style="text-align:center;color:#718096;">No transactions found.</td>
            </tr>
            </tbody>
        </table>
        <div style="margin-top:1rem;"><a th:href="@{/}" class="btn btn-warning">Back</a></div>
    </div>
</th:block>
</html>
''')

# ==============================================================
# DOCKERFILES
# ==============================================================

DOCKERFILE_TEMPLATE = '''# ---- Build Stage ----
FROM eclipse-temurin:17-jdk-alpine AS builder
WORKDIR /build
COPY pom.xml .
COPY src ./src

RUN apk add --no-cache maven && \\
    mvn dependency:go-offline -q && \\
    mvn clean package -DskipTests -q

# ---- Runtime Stage ----
FROM eclipse-temurin:17-jre-alpine
LABEL maintainer="platform-team@bank.com"
LABEL version="1.0.0"

# Security: non-root user
RUN addgroup -g 1001 -S appgroup && \\
    adduser  -u 1001 -S appuser -G appgroup

WORKDIR /app
COPY --from=builder /build/target/*.jar app.jar

# Set permissions
RUN chown -R appuser:appgroup /app

USER appuser

# JVM tuning for containers
ENV JAVA_OPTS="-XX:+UseContainerSupport -XX:MaxRAMPercentage=75.0 -XX:+UseG1GC -Djava.security.egd=file:/dev/./urandom"

EXPOSE {PORT}

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \\
    CMD wget -q --spider http://localhost:{PORT}/actuator/health || exit 1

ENTRYPOINT ["sh", "-c", "java $JAVA_OPTS -jar /app/app.jar"]
'''

write_file(f"{BASE}/frontend-service/Dockerfile",       DOCKERFILE_TEMPLATE.replace("{PORT}", "8080"))
write_file(f"{BASE}/banking-core-service/Dockerfile",   DOCKERFILE_TEMPLATE.replace("{PORT}", "8081"))
write_file(f"{BASE}/transaction-service/Dockerfile",    DOCKERFILE_TEMPLATE.replace("{PORT}", "8082"))

DOCKERIGNORE = '''.git
.gitignore
*.md
target/
.mvn/
*.iml
.idea/
'''
write_file(f"{BASE}/frontend-service/.dockerignore",     DOCKERIGNORE)
write_file(f"{BASE}/banking-core-service/.dockerignore", DOCKERIGNORE)
write_file(f"{BASE}/transaction-service/.dockerignore",  DOCKERIGNORE)

# ==============================================================
# PHASE 4 — KUBERNETES MANIFESTS
# ==============================================================

write_file(f"{BASE}/k8s/namespace.yaml", '''apiVersion: v1
kind: Namespace
metadata:
  name: banking
  labels:
    name: banking
    environment: production
    managed-by: kubectl
''')

write_file(f"{BASE}/k8s/frontend-deployment.yaml", '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend-service
  namespace: banking
  labels:
    app: frontend-service
    version: "1.0.0"
    tier: frontend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: frontend-service
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: frontend-service
        version: "1.0.0"
        tier: frontend
    spec:
      serviceAccountName: banking-service-account
      securityContext:
        runAsNonRoot: true
        runAsUser: 1001
        fsGroup: 1001
      containers:
        - name: frontend-service
          image: REPLACE_ACR_NAME.azurecr.io/frontend-service:REPLACE_BUILD_ID
          imagePullPolicy: Always
          ports:
            - containerPort: 8080
              protocol: TCP
          env:
            - name: BANKING_CORE_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: banking-config
                  key: BANKING_CORE_SERVICE_URL
            - name: TRANSACTION_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: banking-config
                  key: TRANSACTION_SERVICE_URL
            - name: SPRING_PROFILES_ACTIVE
              value: "production"
          resources:
            requests:
              cpu: "100m"
              memory: "256Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8080
            initialDelaySeconds: 60
            periodSeconds: 15
            timeoutSeconds: 5
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
            initialDelaySeconds: 30
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
      nodeSelector:
        nodepool-type: user
      tolerations:
        - key: "nodepool-type"
          operator: "Equal"
          value: "user"
          effect: "NoSchedule"
''')

write_file(f"{BASE}/k8s/banking-core-deployment.yaml", '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: banking-core-service
  namespace: banking
  labels:
    app: banking-core-service
    version: "1.0.0"
    tier: backend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: banking-core-service
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: banking-core-service
        version: "1.0.0"
        tier: backend
    spec:
      serviceAccountName: banking-service-account
      securityContext:
        runAsNonRoot: true
        runAsUser: 1001
        fsGroup: 1001
      containers:
        - name: banking-core-service
          image: REPLACE_ACR_NAME.azurecr.io/banking-core-service:REPLACE_BUILD_ID
          imagePullPolicy: Always
          ports:
            - containerPort: 8081
              protocol: TCP
          env:
            - name: DB_URL
              valueFrom:
                secretKeyRef:
                  name: banking-core-db-secret
                  key: connection-string
            - name: DB_USERNAME
              valueFrom:
                secretKeyRef:
                  name: banking-core-db-secret
                  key: username
            - name: DB_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: banking-core-db-secret
                  key: password
            - name: SPRING_PROFILES_ACTIVE
              value: "production"
          resources:
            requests:
              cpu: "200m"
              memory: "512Mi"
            limits:
              cpu: "1000m"
              memory: "1Gi"
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8081
            initialDelaySeconds: 90
            periodSeconds: 15
            timeoutSeconds: 5
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8081
            initialDelaySeconds: 45
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
      nodeSelector:
        nodepool-type: user
''')

write_file(f"{BASE}/k8s/transaction-deployment.yaml", '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: transaction-service
  namespace: banking
  labels:
    app: transaction-service
    version: "1.0.0"
    tier: backend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: transaction-service
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: transaction-service
        version: "1.0.0"
        tier: backend
    spec:
      serviceAccountName: banking-service-account
      securityContext:
        runAsNonRoot: true
        runAsUser: 1001
        fsGroup: 1001
      containers:
        - name: transaction-service
          image: REPLACE_ACR_NAME.azurecr.io/transaction-service:REPLACE_BUILD_ID
          imagePullPolicy: Always
          ports:
            - containerPort: 8082
              protocol: TCP
          env:
            - name: DB_URL
              valueFrom:
                secretKeyRef:
                  name: transaction-db-secret
                  key: connection-string
            - name: DB_USERNAME
              valueFrom:
                secretKeyRef:
                  name: transaction-db-secret
                  key: username
            - name: DB_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: transaction-db-secret
                  key: password
            - name: BANKING_CORE_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: banking-config
                  key: BANKING_CORE_SERVICE_URL
            - name: SPRING_PROFILES_ACTIVE
              value: "production"
          resources:
            requests:
              cpu: "200m"
              memory: "512Mi"
            limits:
              cpu: "1000m"
              memory: "1Gi"
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8082
            initialDelaySeconds: 90
            periodSeconds: 15
            timeoutSeconds: 5
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8082
            initialDelaySeconds: 45
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
      nodeSelector:
        nodepool-type: user
''')

write_file(f"{BASE}/k8s/services.yaml", '''---
apiVersion: v1
kind: Service
metadata:
  name: frontend-service
  namespace: banking
  labels:
    app: frontend-service
spec:
  type: ClusterIP
  selector:
    app: frontend-service
  ports:
    - protocol: TCP
      port: 8080
      targetPort: 8080
      name: http
---
apiVersion: v1
kind: Service
metadata:
  name: banking-core-service
  namespace: banking
  labels:
    app: banking-core-service
spec:
  type: ClusterIP
  selector:
    app: banking-core-service
  ports:
    - protocol: TCP
      port: 8081
      targetPort: 8081
      name: http
---
apiVersion: v1
kind: Service
metadata:
  name: transaction-service
  namespace: banking
  labels:
    app: transaction-service
spec:
  type: ClusterIP
  selector:
    app: transaction-service
  ports:
    - protocol: TCP
      port: 8082
      targetPort: 8082
      name: http
''')

write_file(f"{BASE}/k8s/configmap.yaml", '''apiVersion: v1
kind: ConfigMap
metadata:
  name: banking-config
  namespace: banking
  labels:
    app: banking-platform
data:
  BANKING_CORE_SERVICE_URL: "http://banking-core-service.banking.svc.cluster.local:8081"
  TRANSACTION_SERVICE_URL:  "http://transaction-service.banking.svc.cluster.local:8082"
  SPRING_PROFILES_ACTIVE:   "production"
  SERVER_TOMCAT_ACCESS_LOG_ENABLED: "true"
''')

write_file(f"{BASE}/k8s/secrets.yaml", '''# NOTE: In production, secrets are populated by Azure Key Vault CSI Driver
# These are placeholder templates — DO NOT store real credentials here
---
apiVersion: v1
kind: Secret
metadata:
  name: banking-core-db-secret
  namespace: banking
  labels:
    app: banking-core-service
type: Opaque
stringData:
  connection-string: "jdbc:postgresql://REPLACE_POSTGRES_HOST:5432/banking_core?sslmode=require"
  username: "REPLACE_DB_USERNAME"
  password: "REPLACE_DB_PASSWORD"
---
apiVersion: v1
kind: Secret
metadata:
  name: transaction-db-secret
  namespace: banking
  labels:
    app: transaction-service
type: Opaque
stringData:
  connection-string: "jdbc:postgresql://REPLACE_POSTGRES_HOST:5432/transaction_db?sslmode=require"
  username: "REPLACE_DB_USERNAME"
  password: "REPLACE_DB_PASSWORD"
''')

write_file(f"{BASE}/k8s/keyvault-secretprovider.yaml", '''# Azure Key Vault CSI Secret Provider Class
# Requires: azure-keyvault-secrets-provider addon on AKS
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: banking-keyvault-secrets
  namespace: banking
spec:
  provider: azure
  parameters:
    usePodIdentity: "false"
    useVMManagedIdentity: "true"
    userAssignedIdentityID: ""
    keyvaultName: "REPLACE_KEY_VAULT_NAME"
    tenantId:     "REPLACE_TENANT_ID"
    objects: |
      array:
        - |
          objectName: postgres-admin-password
          objectType: secret
          objectVersion: ""
        - |
          objectName: postgres-connection-banking-core
          objectType: secret
          objectVersion: ""
        - |
          objectName: postgres-connection-transaction
          objectType: secret
          objectVersion: ""
  secretObjects:
    - secretName: banking-core-db-secret
      type: Opaque
      data:
        - objectName: postgres-connection-banking-core
          key: connection-string
        - objectName: postgres-admin-password
          key: password
    - secretName: transaction-db-secret
      type: Opaque
      data:
        - objectName: postgres-connection-transaction
          key: connection-string
        - objectName: postgres-admin-password
          key: password
''')

write_file(f"{BASE}/k8s/serviceaccount.yaml", '''apiVersion: v1
kind: ServiceAccount
metadata:
  name: banking-service-account
  namespace: banking
  labels:
    app: banking-platform
  annotations:
    azure.workload.identity/client-id: "REPLACE_MANAGED_IDENTITY_CLIENT_ID"
''')

write_file(f"{BASE}/k8s/hpa.yaml", '''---
# HPA for Transaction Service (highest traffic — most aggressive scaling)
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: transaction-service-hpa
  namespace: banking
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: transaction-service
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 75
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
        - type: Pods
          value: 2
          periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Pods
          value: 1
          periodSeconds: 120
---
# HPA for Banking Core Service
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: banking-core-service-hpa
  namespace: banking
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: banking-core-service
  minReplicas: 2
  maxReplicas: 5
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
---
# HPA for Frontend Service
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: frontend-service-hpa
  namespace: banking
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: frontend-service
  minReplicas: 2
  maxReplicas: 5
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
''')

write_file(f"{BASE}/k8s/ingress.yaml", '''apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: banking-ingress
  namespace: banking
  annotations:
    kubernetes.io/ingress.class: azure/application-gateway
    appgw.ingress.kubernetes.io/backend-path-prefix: "/"
    appgw.ingress.kubernetes.io/ssl-redirect: "false"
    appgw.ingress.kubernetes.io/request-timeout: "30"
    appgw.ingress.kubernetes.io/waf-policy-for-path: "/subscriptions/REPLACE_SUB/resourceGroups/REPLACE_RG/providers/Microsoft.Network/applicationGatewayWebApplicationFirewallPolicies/REPLACE_WAF_POLICY"
  labels:
    app: banking-platform
spec:
  rules:
    - http:
        paths:
          - path: /api/core
            pathType: Prefix
            backend:
              service:
                name: banking-core-service
                port:
                  number: 8081
          - path: /api/tx
            pathType: Prefix
            backend:
              service:
                name: transaction-service
                port:
                  number: 8082
          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend-service
                port:
                  number: 8080
''')

# ==============================================================
# PHASE 5 — AZURE DEVOPS CI/CD PIPELINES
# ==============================================================

write_file(f"{BASE}/pipelines/ci-pipeline.yml", '''# ===================================================
# CI Pipeline — Build, Test, Dockerize, Push to ACR
# Trigger: Push to main branch
# ===================================================
trigger:
  branches:
    include:
      - main
  paths:
    exclude:
      - "*.md"
      - "docs/**"
      - "k8s/**"

pr:
  branches:
    include:
      - main

variables:
  - group: banking-app-variables       # Variable group in Azure DevOps Library
  - name: MAVEN_CACHE_FOLDER
    value: $(Pipeline.Workspace)/.m2/repository
  - name: MAVEN_OPTS
    value: -Dmaven.repo.local=$(MAVEN_CACHE_FOLDER)

pool:
  vmImage: ubuntu-latest

stages:

  # -------------------------------------------------------
  - stage: Build_And_Test
    displayName: "Build & Unit Test"
    jobs:

      - job: Build_Frontend
        displayName: "Frontend Service"
        steps:
          - task: Cache@2
            inputs:
              key: maven | $(Agent.OS) | frontend-service/pom.xml
              restoreKeys: maven | $(Agent.OS)
              path: $(MAVEN_CACHE_FOLDER)
            displayName: Cache Maven packages

          - task: Maven@4
            displayName: Build & Test Frontend
            inputs:
              mavenPomFile: frontend-service/pom.xml
              goals: clean verify
              options: $(MAVEN_OPTS)
              publishJUnitResults: true
              testResultsFiles: frontend-service/target/surefire-reports/TEST-*.xml
              javaHomeOption: JDKVersion
              jdkVersionOption: 1.17

          - task: PublishPipelineArtifact@1
            inputs:
              targetPath: frontend-service/target
              artifact: frontend-target
            displayName: Publish frontend artifact

      - job: Build_Core
        displayName: "Banking Core Service"
        steps:
          - task: Cache@2
            inputs:
              key: maven | $(Agent.OS) | banking-core-service/pom.xml
              restoreKeys: maven | $(Agent.OS)
              path: $(MAVEN_CACHE_FOLDER)

          - task: Maven@4
            displayName: Build & Test Core
            inputs:
              mavenPomFile: banking-core-service/pom.xml
              goals: clean verify
              options: $(MAVEN_OPTS)
              publishJUnitResults: true
              testResultsFiles: banking-core-service/target/surefire-reports/TEST-*.xml
              javaHomeOption: JDKVersion
              jdkVersionOption: 1.17

          - task: PublishPipelineArtifact@1
            inputs:
              targetPath: banking-core-service/target
              artifact: core-target

      - job: Build_Transaction
        displayName: "Transaction Service"
        steps:
          - task: Cache@2
            inputs:
              key: maven | $(Agent.OS) | transaction-service/pom.xml
              restoreKeys: maven | $(Agent.OS)
              path: $(MAVEN_CACHE_FOLDER)

          - task: Maven@4
            displayName: Build & Test Transaction
            inputs:
              mavenPomFile: transaction-service/pom.xml
              goals: clean verify
              options: $(MAVEN_OPTS)
              publishJUnitResults: true
              testResultsFiles: transaction-service/target/surefire-reports/TEST-*.xml
              javaHomeOption: JDKVersion
              jdkVersionOption: 1.17

          - task: PublishPipelineArtifact@1
            inputs:
              targetPath: transaction-service/target
              artifact: transaction-target

  # -------------------------------------------------------
  - stage: Docker_Build_Push
    displayName: "Build & Push Docker Images"
    dependsOn: Build_And_Test
    condition: succeeded()
    variables:
      IMAGE_TAG: $(Build.BuildId)
    jobs:

      - job: Docker_Images
        displayName: "Build Docker Images & Push to ACR"
        steps:

          - task: Docker@2
            displayName: Login to ACR
            inputs:
              command: login
              containerRegistry: $(ACR_SERVICE_CONNECTION)   # Service connection name

          - task: Docker@2
            displayName: Build & Push Frontend Image
            inputs:
              command: buildAndPush
              containerRegistry: $(ACR_SERVICE_CONNECTION)
              repository: frontend-service
              dockerfile: frontend-service/Dockerfile
              buildContext: frontend-service
              tags: |
                $(IMAGE_TAG)
                latest

          - task: Docker@2
            displayName: Build & Push Banking Core Image
            inputs:
              command: buildAndPush
              containerRegistry: $(ACR_SERVICE_CONNECTION)
              repository: banking-core-service
              dockerfile: banking-core-service/Dockerfile
              buildContext: banking-core-service
              tags: |
                $(IMAGE_TAG)
                latest

          - task: Docker@2
            displayName: Build & Push Transaction Image
            inputs:
              command: buildAndPush
              containerRegistry: $(ACR_SERVICE_CONNECTION)
              repository: transaction-service
              dockerfile: transaction-service/Dockerfile
              buildContext: transaction-service
              tags: |
                $(IMAGE_TAG)
                latest

          - task: Docker@2
            displayName: Logout of ACR
            inputs:
              command: logout
              containerRegistry: $(ACR_SERVICE_CONNECTION)

          - script: |
              echo "##vso[task.setvariable variable=IMAGE_TAG;isOutput=true]$(Build.BuildId)"
            name: setImageTag
            displayName: Export Image Tag

          - task: PublishPipelineArtifact@1
            inputs:
              targetPath: k8s
              artifact: k8s-manifests
            displayName: Publish K8s manifests
''')

write_file(f"{BASE}/pipelines/cd-pipeline.yml", '''# ===================================================
# CD Pipeline — Deploy to AKS
# Trigger: After CI pipeline succeeds on main
# ===================================================
trigger: none

resources:
  pipelines:
    - pipeline: ci-pipeline
      source: "Banking App CI"
      trigger:
        branches:
          include:
            - main

variables:
  - group: banking-app-variables
  - group: banking-app-secrets         # Separate secret variable group
  - name: K8S_NAMESPACE
    value: banking

pool:
  vmImage: ubuntu-latest

stages:

  # -------------------------------------------------------
  - stage: Deploy_To_AKS
    displayName: "Deploy to AKS"
    jobs:

      - deployment: Deploy_Banking_App
        displayName: "Deploy Banking Application"
        environment: production-aks   # Environments provide deployment history + approvals
        strategy:
          runOnce:
            deploy:
              steps:

                - download: ci-pipeline
                  artifact: k8s-manifests

                - task: KubectlInstaller@0
                  inputs:
                    kubectlVersion: latest

                - task: Kubernetes@1
                  displayName: Apply Namespace
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/namespace.yaml

                - task: Kubernetes@1
                  displayName: Apply ConfigMap
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/configmap.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Apply ServiceAccount
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/serviceaccount.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Apply Key Vault Secret Provider
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/keyvault-secretprovider.yaml
                    namespace: $(K8S_NAMESPACE)

                # Update image tags dynamically using sed
                - script: |
                    BUILD_ID=$(resources.pipeline.ci-pipeline.runID)
                    ACR_NAME=$(ACR_LOGIN_SERVER)
                    echo "Deploying build: $BUILD_ID from ACR: $ACR_NAME"

                    for manifest in frontend-deployment banking-core-deployment transaction-deployment; do
                      sed -i "s|REPLACE_ACR_NAME.azurecr.io|${ACR_NAME}|g" \
                        $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/${manifest}.yaml
                      sed -i "s|REPLACE_BUILD_ID|${BUILD_ID}|g" \
                        $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/${manifest}.yaml
                      echo "Updated: ${manifest}.yaml"
                    done
                  displayName: Update Image Tags in Manifests

                - task: Kubernetes@1
                  displayName: Deploy Frontend Service
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/frontend-deployment.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Deploy Banking Core Service
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/banking-core-deployment.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Deploy Transaction Service
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/transaction-deployment.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Apply Services & Ingress
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: apply
                    arguments: >
                      -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/services.yaml
                      -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/ingress.yaml
                      -f $(Pipeline.Workspace)/ci-pipeline/k8s-manifests/hpa.yaml
                    namespace: $(K8S_NAMESPACE)

                - task: Kubernetes@1
                  displayName: Verify Rollout - Frontend
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: rollout
                    arguments: status deployment/frontend-service -n $(K8S_NAMESPACE) --timeout=5m

                - task: Kubernetes@1
                  displayName: Verify Rollout - Core
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: rollout
                    arguments: status deployment/banking-core-service -n $(K8S_NAMESPACE) --timeout=5m

                - task: Kubernetes@1
                  displayName: Verify Rollout - Transaction
                  inputs:
                    connectionType: Kubernetes Service Connection
                    kubernetesServiceEndpoint: $(AKS_SERVICE_CONNECTION)
                    command: rollout
                    arguments: status deployment/transaction-service -n $(K8S_NAMESPACE) --timeout=5m

                - script: |
                    echo "=== Deployment Summary ==="
                    echo "Build ID: $(resources.pipeline.ci-pipeline.runID)"
                    echo "Namespace: $(K8S_NAMESPACE)"
                    echo "Services deployed: frontend-service, banking-core-service, transaction-service"
                  displayName: Deployment Summary
''')

write_file(f"{BASE}/pipelines/variable-groups.md", '''# Azure DevOps Variable Groups Setup

## Group 1: banking-app-variables (non-secret)

Create in Azure DevOps → Pipelines → Library → Variable groups

| Variable Name        | Value (example)                         | Secret? |
|----------------------|-----------------------------------------|---------|
| ACR_LOGIN_SERVER     | acrbanking<suffix>.azurecr.io           | No      |
| AKS_CLUSTER_NAME     | aks-banking-prod                        | No      |
| AKS_RESOURCE_GROUP   | rg-banking-prod                         | No      |
| K8S_NAMESPACE        | banking                                 | No      |

## Group 2: banking-app-secrets (sensitive)

| Variable Name             | Value                    | Secret? |
|---------------------------|--------------------------|---------|
| ACR_SERVICE_CONNECTION    | acr-banking-prod         | Yes     |
| AKS_SERVICE_CONNECTION    | aks-banking-prod         | Yes     |

## Required Azure DevOps Service Connections

1. **ACR Docker Registry Service Connection**
   - Type: Docker Registry
   - Name: acr-banking-prod
   - Registry: <ACR_LOGIN_SERVER>
   - Auth: Service Principal or Managed Identity

2. **AKS Kubernetes Service Connection**
   - Type: Kubernetes
   - Name: aks-banking-prod
   - Auth: Azure Subscription + AKS Cluster

3. **Azure Resource Manager Connection** (for Terraform pipeline)
   - Type: Azure Resource Manager
   - Scope: Subscription
   - Auth: Service Principal
''')

# ==============================================================
# README
# ==============================================================

write_file(f"{BASE}/README.md", '''# Digital Banking Platform — AKS Cloud-Native Application

## Architecture Overview

A production-grade, cloud-native digital banking application built on Azure Kubernetes Service (AKS)
with three Java microservices, full IaC (Terraform), Kubernetes manifests, and Azure DevOps CI/CD pipelines.

### Microservices
| Service              | Port | Description                             |
|----------------------|------|-----------------------------------------|
| frontend-service     | 8080 | Spring Boot MVC + Thymeleaf UI          |
| banking-core-service | 8081 | Customer & Account management REST API  |
| transaction-service  | 8082 | Deposit, withdraw, transfer REST API    |

---

## Project Structure

```
banking-app/
├── docs/                         # Architecture documentation
├── terraform/                    # Infrastructure as Code
│   ├── modules/
│   │   ├── vnet/                 # Virtual Network
│   │   ├── aks/                  # AKS Cluster
│   │   ├── acr/                  # Container Registry
│   │   ├── postgres/             # PostgreSQL Flexible Server
│   │   ├── keyvault/             # Key Vault
│   │   ├── log-analytics/        # Log Analytics Workspace
│   │   └── app-gateway/          # Application Gateway (WAF)
│   ├── providers.tf
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── frontend-service/             # Spring Boot MVC frontend
├── banking-core-service/         # Banking core REST API
├── transaction-service/          # Transaction REST API
├── k8s/                          # Kubernetes manifests
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   ├── serviceaccount.yaml
│   ├── keyvault-secretprovider.yaml
│   ├── frontend-deployment.yaml
│   ├── banking-core-deployment.yaml
│   ├── transaction-deployment.yaml
│   ├── services.yaml
│   ├── ingress.yaml
│   └── hpa.yaml
└── pipelines/
    ├── ci-pipeline.yml
    └── cd-pipeline.yml
```

---

## Step 1 — Bootstrap Terraform Backend

```bash
# Create storage for Terraform state
az group create --name rg-banking-tfstate --location eastus
az storage account create --name stbankingtfstate --resource-group rg-banking-tfstate \\
  --sku Standard_LRS --kind StorageV2
az storage container create --name tfstate --account-name stbankingtfstate
```

## Step 2 — Deploy Infrastructure

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your subscription ID and settings

terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
```

## Step 3 — Configure kubectl

```bash
az aks get-credentials \\
  --resource-group rg-banking-prod \\
  --name aks-banking-prod \\
  --overwrite-existing
```

## Step 4 — Update K8s Manifests

Before applying, replace placeholder values:
```bash
# Set your actual values
ACR_NAME="acrbanking<suffix>.azurecr.io"
POSTGRES_HOST="psql-banking-prod.postgres.database.azure.com"
DB_USERNAME="bankingadmin"
DB_PASSWORD="<from-key-vault>"
KEY_VAULT_NAME="kv-banking-prod-<suffix>"
TENANT_ID="<your-tenant-id>"

# Update secrets.yaml with real values (use Key Vault CSI in production)
# Update keyvault-secretprovider.yaml with KEY_VAULT_NAME and TENANT_ID
# Update ingress.yaml with your subscription/resource group details
```

## Step 5 — Apply Kubernetes Manifests

```bash
cd k8s
kubectl apply -f namespace.yaml
kubectl apply -f serviceaccount.yaml
kubectl apply -f configmap.yaml
kubectl apply -f keyvault-secretprovider.yaml
kubectl apply -f secrets.yaml          # Or use Key Vault CSI
kubectl apply -f banking-core-deployment.yaml
kubectl apply -f transaction-deployment.yaml
kubectl apply -f frontend-deployment.yaml
kubectl apply -f services.yaml
kubectl apply -f ingress.yaml
kubectl apply -f hpa.yaml
```

## Step 6 — Verify Deployment

```bash
kubectl get all -n banking
kubectl get ingress -n banking
kubectl get hpa -n banking
kubectl logs -f deployment/frontend-service -n banking
```

## Step 7 — Access the Application

```bash
# Get Application Gateway public IP
kubectl get ingress banking-ingress -n banking -o jsonpath=\'{.status.loadBalancer.ingress[0].ip}\'
# Or from Terraform output:
terraform output app_gateway_public_ip
```
Open browser: `http://<APP_GATEWAY_PUBLIC_IP>/`

---

## Azure DevOps CI/CD Setup

1. Import both pipeline YAML files into Azure DevOps
2. Create variable groups per `pipelines/variable-groups.md`
3. Create service connections (ACR Docker + AKS Kubernetes)
4. Run CI pipeline first — triggers automatically on push to `main`
5. CD pipeline triggers automatically after CI succeeds

---

## Security

- All secrets in **Azure Key Vault** (zero secrets in code or YAML)
- AKS uses **system-assigned managed identity**
- Containers run as **non-root** (UID 1001)
- App Gateway **WAF v2** with OWASP 3.2 rules
- Network Security Groups restrict inter-subnet traffic
- PostgreSQL accessible only via **private endpoint** from AKS subnet

## Scaling

- **HPA** on all three services (Transaction: 2-10 pods, others: 2-5 pods)
- **Cluster Autoscaler** on AKS user node pool (2-10 nodes)
- Scale trigger: 60-70% CPU utilization

## Monitoring

- **Azure Log Analytics** — centralized logs from all containers
- **Container Insights** — pod/node metrics dashboards
- **Spring Boot Actuator** — `/actuator/health`, `/actuator/prometheus`

---

*Generated for Azure cloud deployment — enterprise production standards.*
''')

print("\\n=== All files generated successfully! ===")
print(f"\\nProject root: {BASE}")
print("Run: python3 generate.py")
