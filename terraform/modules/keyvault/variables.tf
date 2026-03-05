variable "name" {
  type = string
}
variable "location" {
  type = string
}
variable "resource_group_name" {
  type = string
}
variable "sku_name" {
  type    = string
  default = "standard"
}
variable "soft_delete_retention_days" {
  type    = number
  default = 7
}
variable "aks_identity_principal_id" {
  type = string
}
variable "tags" {
  type    = map(string)
  default = {}
}
