terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }
}

# For CI and demos, offline_plan = true skips every AWS API call so `plan` needs no credentials.
provider "aws" {
  region                      = var.region
  skip_credentials_validation = var.offline_plan
  skip_requesting_account_id  = var.offline_plan
  skip_metadata_api_check     = var.offline_plan
  skip_region_validation      = var.offline_plan
  access_key                  = var.offline_plan ? "offline" : null
  secret_key                  = var.offline_plan ? "offline" : null
}

locals {
  tags = {
    Project   = var.project
    ManagedBy = "infrakit"
  }
}

module "site" {
  source      = "../../modules/static_site"
  bucket_name = "${var.project}-site-${var.region}"
  tags        = local.tags
}

module "web" {
  source    = "../../modules/vm_web"
  name      = "${var.project}-web"
  ami_id    = var.ami_id
  vpc_id    = var.vpc_id
  subnet_id = var.public_subnet_id
  tags      = local.tags
}

module "database" {
  source     = "../../modules/postgres"
  name       = "${var.project}-db"
  vpc_id     = var.vpc_id
  subnet_ids = var.private_subnet_ids
  tags       = local.tags
}

module "dns" {
  source  = "../../modules/dns"
  zone_id = var.zone_id
  domain  = var.domain

  records = {
    api = { type = "A", ttl = 300, values = [module.web.public_ip] }
  }

  alias_records = {
    www = {
      dns_name = module.site.cloudfront_domain_name
      zone_id  = module.site.cloudfront_zone_id
    }
  }
}
