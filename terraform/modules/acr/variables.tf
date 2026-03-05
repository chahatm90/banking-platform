variable "name" {
  type = string
}
variable "resource_group_name" {
  type = string
}
variable "location" {
  type = string
}
variable "sku" {
  type    = string
  default = "Basic"
}
variable "geo_replication_locations" {
  type    = list(string)
  default = []
}
variable "tags" {
  type    = map(string)
  default = {}
}
