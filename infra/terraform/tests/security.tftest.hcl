# Offline security tests. The AWS provider is mocked, so these need no
# credentials and create nothing.

mock_provider "aws" {
  mock_resource "aws_s3_bucket" {
    defaults = {
      id                          = "example-site-bucket"
      arn                         = "arn:aws:s3:::example-site-bucket"
      bucket_regional_domain_name = "example-site-bucket.s3.ap-south-2.amazonaws.com"
    }
  }

  mock_resource "aws_cloudfront_function" {
    defaults = { arn = "arn:aws:cloudfront::111111111111:function/example" }
  }

  mock_resource "aws_cloudfront_distribution" {
    defaults = {
      id          = "EXAMPLEDIST"
      arn         = "arn:aws:cloudfront::111111111111:distribution/EXAMPLEDIST"
      domain_name = "example.cloudfront.net"
    }
  }
}

mock_provider "aws" {
  alias = "us_east_1"

  mock_resource "aws_acm_certificate" {
    defaults = {
      arn = "arn:aws:acm:us-east-1:111111111111:certificate/example"
    }
  }

  mock_resource "aws_acm_certificate_validation" {
    defaults = {
      certificate_arn = "arn:aws:acm:us-east-1:111111111111:certificate/example"
    }
  }
}

run "bucket_is_private" {
  assert {
    condition = alltrue([
      aws_s3_bucket_public_access_block.site.block_public_acls,
      aws_s3_bucket_public_access_block.site.block_public_policy,
      aws_s3_bucket_public_access_block.site.ignore_public_acls,
      aws_s3_bucket_public_access_block.site.restrict_public_buckets,
    ])
    error_message = "All four S3 Block Public Access settings must be on."
  }

  assert {
    condition     = aws_s3_bucket_ownership_controls.site.rule[0].object_ownership == "BucketOwnerEnforced"
    error_message = "ACLs must be disabled."
  }

  assert {
    condition     = aws_s3_bucket.site.force_destroy == false
    error_message = "force_destroy must stay off."
  }
}

run "bucket_is_versioned_and_encrypted" {
  assert {
    condition     = aws_s3_bucket_versioning.site.versioning_configuration[0].status == "Enabled"
    error_message = "Versioning must be enabled."
  }

  assert {
    condition     = one(aws_s3_bucket_server_side_encryption_configuration.site.rule).apply_server_side_encryption_by_default[0].sse_algorithm == "AES256"
    error_message = "Default encryption must be SSE-S3."
  }
}

run "only_this_distribution_can_read_the_bucket" {
  assert {
    condition = length([
      for s in jsondecode(aws_s3_bucket_policy.site.policy).Statement : s if s.Effect == "Allow"
    ]) == 1
    error_message = "There must be exactly one Allow statement."
  }

  assert {
    condition = alltrue([
      for s in jsondecode(aws_s3_bucket_policy.site.policy).Statement :
      s.Principal.Service == "cloudfront.amazonaws.com" &&
      s.Action == "s3:GetObject" &&
      s.Condition.StringEquals["AWS:SourceArn"] == aws_cloudfront_distribution.site.arn
      if s.Effect == "Allow"
    ])
    error_message = "Only CloudFront may read objects, and only for this distribution."
  }

  assert {
    condition = anytrue([
      for s in jsondecode(aws_s3_bucket_policy.site.policy).Statement :
      s.Effect == "Deny" && try(s.Condition.Bool["aws:SecureTransport"], "") == "false"
    ])
    error_message = "Requests without TLS must be denied."
  }
}

run "origin_access_control_signs_every_request" {
  assert {
    condition = (
      aws_cloudfront_origin_access_control.site.origin_access_control_origin_type == "s3" &&
      aws_cloudfront_origin_access_control.site.signing_behavior == "always" &&
      aws_cloudfront_origin_access_control.site.signing_protocol == "sigv4"
    )
    error_message = "OAC must always sign S3 requests with SigV4."
  }

  assert {
    condition     = one(aws_cloudfront_distribution.site.origin).origin_access_control_id == aws_cloudfront_origin_access_control.site.id
    error_message = "The origin must use the origin access control."
  }
}

run "viewers_get_https_and_security_headers" {
  assert {
    condition     = aws_cloudfront_distribution.site.default_cache_behavior[0].viewer_protocol_policy == "redirect-to-https"
    error_message = "HTTP must redirect to HTTPS."
  }

  assert {
    condition     = toset(aws_cloudfront_distribution.site.default_cache_behavior[0].allowed_methods) == toset(["GET", "HEAD"])
    error_message = "A static site only needs GET and HEAD."
  }

  assert {
    condition     = aws_cloudfront_distribution.site.default_cache_behavior[0].response_headers_policy_id == aws_cloudfront_response_headers_policy.site.id
    error_message = "The response headers policy must be attached."
  }

  assert {
    condition     = aws_cloudfront_response_headers_policy.site.security_headers_config[0].strict_transport_security[0].access_control_max_age_sec >= 31536000
    error_message = "HSTS must last at least one year."
  }

  assert {
    condition     = strcontains(aws_cloudfront_response_headers_policy.site.security_headers_config[0].content_security_policy[0].content_security_policy, "default-src 'none'")
    error_message = "CSP must deny by default."
  }

  assert {
    condition     = !strcontains(aws_cloudfront_response_headers_policy.site.security_headers_config[0].content_security_policy[0].content_security_policy, "unsafe-")
    error_message = "CSP must not allow unsafe sources."
  }
}

run "missing_pages_return_the_custom_404" {
  assert {
    condition = toset([
      for r in aws_cloudfront_distribution.site.custom_error_response :
      "${r.error_code}:${r.response_code}:${r.response_page_path}"
    ]) == toset(["403:404:/404.html", "404:404:/404.html"])
    error_message = "403 and 404 from the origin must both show /404.html with status 404."
  }
}

run "rejects_an_invalid_project_name" {
  command = plan

  variables {
    project_name = "Not_A_Valid_Name"
  }

  expect_failures = [var.project_name]
}

run "rejects_an_unknown_price_class" {
  command = plan

  variables {
    price_class = "PriceClass_999"
  }

  expect_failures = [var.price_class]
}

run "without_a_domain_the_default_certificate_is_used" {
  assert {
    condition     = length(aws_acm_certificate.site) == 0 && length(aws_cloudfront_distribution.site.aliases) == 0
    error_message = "No certificate or alias may be created unless a domain is configured."
  }

  assert {
    condition     = aws_cloudfront_distribution.site.viewer_certificate[0].cloudfront_default_certificate
    error_message = "The default CloudFront certificate must be used."
  }
}

run "custom_domains_get_a_dns_validated_certificate_and_modern_tls" {
  variables {
    domain_names = ["static.example.com", "projects.example.com"]
  }

  assert {
    condition = (
      aws_acm_certificate.site[0].domain_name == "static.example.com" &&
      toset(aws_acm_certificate.site[0].subject_alternative_names) == toset(["projects.example.com"]) &&
      aws_acm_certificate.site[0].validation_method == "DNS"
    )
    error_message = "One DNS-validated certificate must cover every configured name."
  }

  assert {
    condition     = toset(aws_cloudfront_distribution.site.aliases) == toset(["static.example.com", "projects.example.com"])
    error_message = "Every configured name must be an alias of the distribution."
  }

  assert {
    condition = (
      aws_cloudfront_distribution.site.viewer_certificate[0].minimum_protocol_version == "TLSv1.2_2021" &&
      aws_cloudfront_distribution.site.viewer_certificate[0].ssl_support_method == "sni-only" &&
      aws_cloudfront_distribution.site.viewer_certificate[0].acm_certificate_arn == aws_acm_certificate_validation.site[0].certificate_arn
    )
    error_message = "A custom domain must require TLS 1.2 and use the validated certificate."
  }

  assert {
    condition     = output.site_url == "https://static.example.com"
    error_message = "The site address must be the first custom domain."
  }
}

run "rejects_a_domain_that_is_not_a_hostname" {
  command = plan

  variables {
    domain_names = ["https://static.example.com/"]
  }

  expect_failures = [var.domain_names]
}

run "no_function_without_a_showcase_hostname" {
  assert {
    condition     = length(aws_cloudfront_function.showcase) == 0 && length(aws_cloudfront_distribution.site.default_cache_behavior[0].function_association) == 0
    error_message = "The routing function must be opt-in."
  }
}

run "a_showcase_hostname_gets_the_routing_function" {
  variables {
    domain_names    = ["static.example.com", "projects.example.com"]
    showcase_domain = "projects.example.com"
  }

  assert {
    condition = (
      length(aws_cloudfront_function.showcase) == 1 &&
      one(aws_cloudfront_distribution.site.default_cache_behavior[0].function_association).event_type == "viewer-request" &&
      strcontains(aws_cloudfront_function.showcase[0].code, "projects.example.com")
    )
    error_message = "The function must run on viewer requests and know the showcase hostname."
  }
}

run "rejects_a_showcase_hostname_that_is_not_an_alias" {
  command = plan

  variables {
    domain_names    = ["static.example.com"]
    showcase_domain = "projects.example.com"
  }

  expect_failures = [var.showcase_domain]
}
