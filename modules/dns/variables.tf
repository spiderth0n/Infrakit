variable "zone_id" {
  description = "Route 53 hosted zone id."
  type        = string
}

variable "domain" {
  description = "Zone apex, for example example.com."
  type        = string
}

variable "records" {
  description = "Map of record name ('@' for apex) to type, ttl and values."
  type = map(object({
    type   = string
    ttl    = number
    values = list(string)
  }))
  default = {}
}

variable "alias_records" {
  description = "Map of record name to alias target (dns_name and zone_id)."
  type = map(object({
    dns_name = string
    zone_id  = string
  }))
  default = {}
}
