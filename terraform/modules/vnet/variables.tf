variable "name" {
  type = string
}
variable "location" {
  type = string
}
variable "resource_group_name" {
  type = string
}
variable "address_space" {
  type = list(string)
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
variable "tags" {
  type    = map(string)
  default = {}
}
