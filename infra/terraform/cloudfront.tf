locals {
  # Shared with scripts/verify_deployment.py so the expected and the deployed
  # headers cannot drift apart.
  security_headers = jsondecode(file("${path.module}/security_headers.json"))

  origin_id = "s3-site"
}

data "aws_cloudfront_cache_policy" "optimized" {
  name = "Managed-CachingOptimized"
}

resource "aws_cloudfront_origin_access_control" "site" {
  name                              = "${var.project_name}-oac"
  description                       = "SigV4-signed access from CloudFront to the private site bucket"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_response_headers_policy" "site" {
  #checkov:skip=CKV_AWS_259:HSTS is set for one year; preload is for domains you own, not cloudfront.net
  name    = "${var.project_name}-security-headers"
  comment = "Security headers for ${var.project_name}"

  security_headers_config {
    strict_transport_security {
      access_control_max_age_sec = local.security_headers.strict_transport_security_max_age
      include_subdomains         = true
      preload                    = false
      override                   = true
    }

    content_security_policy {
      content_security_policy = local.security_headers.content_security_policy
      override                = true
    }

    content_type_options {
      override = true
    }

    frame_options {
      frame_option = local.security_headers.frame_options
      override     = true
    }

    referrer_policy {
      referrer_policy = local.security_headers.referrer_policy
      override        = true
    }
  }

  custom_headers_config {
    items {
      header   = "Permissions-Policy"
      value    = local.security_headers.permissions_policy
      override = true
    }
  }

  remove_headers_config {
    items {
      header = "Server"
    }
  }
}

# Sends the showcase hostname to the projects page; every other request passes through.
resource "aws_cloudfront_function" "showcase" {
  count = var.showcase_domain == "" ? 0 : 1

  name    = "${var.project_name}-showcase"
  comment = "Home page of the showcase hostname"
  runtime = "cloudfront-js-2.0"
  publish = true
  code = templatefile("${path.module}/functions/showcase.js", {
    showcase_domain = var.showcase_domain
  })
}

resource "aws_cloudfront_distribution" "site" {
  #checkov:skip=CKV_AWS_68:WAF has a monthly charge; documented limitation
  #checkov:skip=CKV2_AWS_47:Depends on WAF, which is not used
  #checkov:skip=CKV_AWS_86:Access logging adds a bucket and cost; documented limitation
  #checkov:skip=CKV_AWS_174:TLS 1.2 is required with a custom domain; the default certificate cannot enforce it
  #checkov:skip=CKV2_AWS_42:The custom domain is optional; without one the default certificate is used
  #checkov:skip=CKV_AWS_310:Origin failover needs a second bucket; not justified for this site
  #checkov:skip=CKV_AWS_374:The site is meant to be reachable from every country

  enabled             = true
  comment             = var.project_name
  default_root_object = "index.html"
  price_class         = var.price_class
  http_version        = "http2and3"
  is_ipv6_enabled     = true
  aliases             = var.domain_names

  origin {
    domain_name              = aws_s3_bucket.site.bucket_regional_domain_name
    origin_id                = local.origin_id
    origin_access_control_id = aws_cloudfront_origin_access_control.site.id
  }

  default_cache_behavior {
    target_origin_id           = local.origin_id
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = data.aws_cloudfront_cache_policy.optimized.id
    response_headers_policy_id = aws_cloudfront_response_headers_policy.site.id

    dynamic "function_association" {
      for_each = aws_cloudfront_function.showcase

      content {
        event_type   = "viewer-request"
        function_arn = function_association.value.arn
      }
    }
  }

  # S3 answers 403 for a missing key because CloudFront cannot list the bucket,
  # so both codes become the same 404 page.
  custom_error_response {
    error_code            = 403
    response_code         = 404
    response_page_path    = "/404.html"
    error_caching_min_ttl = 60
  }

  custom_error_response {
    error_code            = 404
    response_code         = 404
    response_page_path    = "/404.html"
    error_caching_min_ttl = 60
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = !local.has_domain
    acm_certificate_arn            = local.has_domain ? aws_acm_certificate_validation.site[0].certificate_arn : null
    ssl_support_method             = local.has_domain ? "sni-only" : null
    minimum_protocol_version       = local.has_domain ? "TLSv1.2_2021" : "TLSv1"
  }
}
