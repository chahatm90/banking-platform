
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

  ssl_policy {
    policy_type = "Predefined"
    policy_name = "AppGwSslPolicy20220101"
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
