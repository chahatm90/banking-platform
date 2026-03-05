output "vnet_id" {
  value = azurerm_virtual_network.main.id
}
output "vnet_name" {
  value = azurerm_virtual_network.main.name
}
output "aks_subnet_id" {
  value = azurerm_subnet.aks.id
}
output "app_gateway_subnet_id" {
  value = azurerm_subnet.app_gateway.id
}
output "postgres_subnet_id" {
  value = azurerm_subnet.postgres.id
}
