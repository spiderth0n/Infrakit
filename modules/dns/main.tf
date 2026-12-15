terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }
}

# Plain records, e.g. { www = { type = "CNAME", ttl = 300, values = ["example.com"] } }
resource "aws_route53_record" "records" {
  for_each = var.records

  zone_id = var.zone_id
  name    = each.key == "@" ? var.domain : "${each.key}.${var.domain}"
  type    = each.value.type
  ttl     = each.value.ttl
  records = each.value.values
}

# Alias records (CloudFront, load balancers), keyed by record name.
resource "aws_route53_record" "aliases" {
  for_each = var.alias_records

  zone_id = var.zone_id
  name    = each.key == "@" ? var.domain : "${each.key}.${var.domain}"
  type    = "A"

  alias {
    name                   = each.value.dns_name
    zone_id                = each.value.zone_id
    evaluate_target_health = false
  }
}
