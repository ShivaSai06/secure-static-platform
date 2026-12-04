# Optional custom domain. With domain_names empty, nothing here is created and
# the site is served on its cloudfront.net address.
#
# DNS is hosted outside AWS, so the validation records are added there by hand.
# They stay in place, which lets ACM renew the certificate without help.

locals {
  has_domain = length(var.domain_names) > 0
}

# CloudFront only accepts certificates from us-east-1.
resource "aws_acm_certificate" "site" {
  provider = aws.us_east_1
  count    = local.has_domain ? 1 : 0

  domain_name               = var.domain_names[0]
  subject_alternative_names = slice(var.domain_names, 1, length(var.domain_names))
  validation_method         = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}

# Waits until ACM has seen the DNS records and issued the certificate.
resource "aws_acm_certificate_validation" "site" {
  provider = aws.us_east_1
  count    = local.has_domain ? 1 : 0

  certificate_arn = aws_acm_certificate.site[0].arn

  timeouts {
    create = "50m"
  }
}
