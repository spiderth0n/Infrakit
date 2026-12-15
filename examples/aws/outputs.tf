output "site_url" {
  description = "CDN URL of the static site."
  value       = "https://${module.site.cloudfront_domain_name}"
}

output "web_public_ip" {
  description = "Public IP of the web VM."
  value       = module.web.public_ip
}

output "database_endpoint" {
  description = "Postgres endpoint."
  value       = module.database.endpoint
}

output "dns_names" {
  description = "Managed DNS names."
  value       = module.dns.fqdns
}
