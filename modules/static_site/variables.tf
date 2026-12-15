variable "bucket_name" {
  description = "Globally unique name of the S3 bucket that holds the site files."
  type        = string
}

variable "default_root_object" {
  description = "Object served at the root URL."
  type        = string
  default     = "index.html"
}

variable "price_class" {
  description = "CloudFront price class."
  type        = string
  default     = "PriceClass_100"
}

variable "aliases" {
  description = "Custom domain names (requires acm_certificate_arn)."
  type        = list(string)
  default     = []
}

variable "acm_certificate_arn" {
  description = "ACM certificate (us-east-1) for custom aliases. Null uses the default CloudFront certificate."
  type        = string
  default     = null
}

variable "tags" {
  description = "Tags applied to all resources."
  type        = map(string)
  default     = {}
}
