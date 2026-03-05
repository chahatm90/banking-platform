variable "name" {
  type = string
}
variable "location" {
  type = string
}
variable "resource_group_name" {
  type = string
}
variable "app_gateway_subnet_id" {
  type = string
}
variable "sku_name" {
  type    = string
  default = "WAF_v2"
}
variable "sku_tier" {
  type    = string
  default = "WAF_v2"
}
variable "capacity" {
  type    = number
  default = 1
}
variable "log_analytics_workspace_id" {
  type = string
}
variable "tags" {
  type    = map(string)
  default = {}
}
