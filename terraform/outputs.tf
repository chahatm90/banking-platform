output "resource_group_name" {
  value = azurerm_resource_group.main.name
}
output "aks_cluster_name" {
  value = module.aks.cluster_name
}
output "acr_login_server" {
  value = module.acr.login_server
}
output "key_vault_uri" {
  value = module.keyvault.key_vault_uri
}
output "postgres_fqdn" {
  value     = module.postgres.fqdn
  sensitive = true
}
output "app_gateway_public_ip" {
  value = module.app_gateway.public_ip_address
}
output "log_analytics_workspace_id" {
  value = module.log_analytics.workspace_id
}
