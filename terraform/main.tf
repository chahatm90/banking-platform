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

resource "random_string" "acr_suffix" {
  length  = 4
  special = false
  upper   = false
}

resource "random_string" "kv_suffix" {
  length  = 4
  special = false
  upper   = false
}

resource "random_password" "postgres_password" {
  length           = 24
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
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
  postgres_subnet_cidr    = var.postgres_subnet_cidr
  tags                    = local.common_tags
  depends_on              = [azurerm_resource_group.main]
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
  aks_subnet_id       = module.vnet.postgres_subnet_id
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
