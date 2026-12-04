# 0001. Private S3 bucket behind CloudFront

Status: Accepted. Recorded 4 December 2026.

## Context

A small static site must be served over HTTPS on a custom name, with security headers, and with no way to read
or change the content except through the intended path.

## Decision

The bucket is private: all four Block Public Access settings on, object ACLs disabled, SSE-S3, versioning. The only
`Allow` in its policy is `s3:GetObject` for CloudFront, restricted by `AWS:SourceArn` to this one distribution.
Requests without TLS are denied. CloudFront is the only public entry point; it redirects HTTP to HTTPS and attaches
one response headers policy.

## Consequences

- One path to the content, and HTTPS, headers and caching are configured in one place.
- Reading a bucket object directly returns 403; `verify_deployment.py` checks this on every publish
  (`direct-s3-denied`).
- A missing key returns S3 `403` (CloudFront has no list permission). CloudFront maps it to `404.html` with
  status 404, so an origin access fault also looks like "every page is 404": see
  [the runbook](../runbooks/cloudfront-s3-access.md).
- More resources than S3 website hosting: distribution, OAC, headers policy, certificate.

## Rejected

- **S3 static website hosting.** Very simple, but the bucket must be public and the website endpoint has no HTTPS
  on a custom name.
- **Amplify Hosting or similar.** Least work; hides the parts this project exists to show.
