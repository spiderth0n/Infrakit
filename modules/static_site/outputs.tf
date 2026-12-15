output "bucket_name" {
  description = "Name of the content bucket."
  value       = aws_s3_bucket.site.bucket
}

output "cloudfront_domain_name" {
  description = "Domain name of the CDN distribution."
  value       = aws_cloudfront_distribution.site.domain_name
}

output "cloudfront_zone_id" {
  description = "Route 53 hosted zone id of CloudFront, for alias records."
  value       = aws_cloudfront_distribution.site.hosted_zone_id
}
