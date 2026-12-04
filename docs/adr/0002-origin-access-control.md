# 0002. Origin Access Control, not Origin Access Identity

Status: Accepted. Recorded 4 December 2026.

## Context

CloudFront needs an identity that the private bucket can trust. AWS offers two: the legacy Origin Access
Identity (OAI) and Origin Access Control (OAC).

## Decision

One OAC with signing behaviour `always` and protocol `sigv4`. CloudFront signs every origin request with SigV4;
the bucket policy names the service principal `cloudfront.amazonaws.com` and pins `AWS:SourceArn` to this
distribution.

## Consequences

- The recommended mechanism, supported for SSE-KMS, all S3 operations and all regions, including those opened
  after December 2022 such as `ap-south-2`.
- The `AWS:SourceArn` condition prevents the confused-deputy problem: without it, any distribution in any
  account could be pointed at the bucket.
- `verify_aws_config.py` checks `origin-uses-oac` and `oac-signs-sigv4` against the live configuration.
- An OAC cannot be tagged, so the apply role's permission to update OACs cannot be limited to this project's
  (see [security](../security.md)).

## Rejected

- **Origin Access Identity.** Legacy, and AWS recommends migrating away from it.
- **A public bucket with a secret header (`Referer`).** Security by obscurity; the bucket would still be public.
