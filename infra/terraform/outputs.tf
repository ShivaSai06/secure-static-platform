# Deliberately no ARNs: they contain the account ID and pipeline logs are public.

output "site_url" {
  description = "Public HTTPS address of the site."
  value       = "https://${local.has_domain ? var.domain_names[0] : aws_cloudfront_distribution.site.domain_name}"
}

output "distribution_domain_name" {
  description = "CloudFront hostname: the target for custom domain CNAME records."
  value       = aws_cloudfront_distribution.site.domain_name
}

output "distribution_id" {
  description = "CloudFront distribution ID, used for cache invalidation."
  value       = aws_cloudfront_distribution.site.id
}

output "site_bucket_name" {
  description = "Private origin bucket that receives the website files."
  value       = aws_s3_bucket.site.id
}
