variable "project" {
  description = "Project name used as a prefix."
  type        = string
  default     = "infrakit-demo"
}

variable "region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "offline_plan" {
  description = "Skip AWS credential and account checks so plan works without credentials (CI, demos)."
  type        = bool
  default     = false
}

variable "ami_id" {
  description = "AMI for the web VM."
  type        = string
  default     = "ami-0123456789abcdef0"
}

variable "vpc_id" {
  description = "Existing VPC id."
  type        = string
  default     = "vpc-0123456789abcdef0"
}

variable "public_subnet_id" {
  description = "Public subnet for the VM."
  type        = string
  default     = "subnet-0123456789abcdef0"
}

variable "private_subnet_ids" {
  description = "Private subnets for the database (two AZs)."
  type        = list(string)
  default     = ["subnet-0123456789abcdef1", "subnet-0123456789abcdef2"]
}

variable "zone_id" {
  description = "Route 53 hosted zone id."
  type        = string
  default     = "Z0123456789ABCDEFGHIJ"
}

variable "domain" {
  description = "Domain managed by the hosted zone."
  type        = string
  default     = "example.com"
}
