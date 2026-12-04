# Deliberately no ARNs: they contain the account ID and pipeline logs are public.

output "site_url" {
  description = "Public HTTPS address of the site."
  value       = "https://${aws_cloudfront_distribution.site.domain_name}"
}

output "distribution_id" {
  description = "CloudFront distribution ID, used for cache invalidation."
  value       = aws_cloudfront_distribution.site.id
}

output "site_bucket_name" {
  description = "Private origin bucket that receives the website files."
  value       = aws_s3_bucket.site.id
}
