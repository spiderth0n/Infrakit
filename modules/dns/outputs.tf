output "fqdns" {
  description = "Fully qualified names of all managed records."
  value = concat(
    [for r in aws_route53_record.records : r.fqdn],
    [for r in aws_route53_record.aliases : r.fqdn],
  )
}
