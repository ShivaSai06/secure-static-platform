# 0007. One distribution for two hostnames, routed by a CloudFront Function

Status: Accepted. 4 December 2026, when the projects page was added.

## Context

A portfolio page was needed at `projects.ju25.uk`, next to the existing site at `static.ju25.uk`. A second
bucket, distribution and certificate would double the resources for one extra page.

## Decision

The same distribution and certificate serve both names. A CloudFront Function (`functions/showcase.js`) runs on
viewer requests and rewrites only two paths:

- `/` on the showcase hostname → `/projects/index.html`;
- `/projects` on any hostname → `/projects/index.html`.

Everything else passes through unchanged, so case studies are plain files such as
`/projects/secure-edge.html`. The function exists only when `SHOWCASE_DOMAIN` names one of `DOMAIN_NAMES`.

## Consequences

- One bucket, one deployment, one invalidation for both names.
- The function runs on every request. It is priced per million invocations, so the cost is negligible here, but it
  is code on the request path, so its routing is tested (`tests/test_showcase.py`).
- Both hostnames share one content policy, so the projects page's two exceptions (images from `github.com`,
  requests to `https://app.ju25.uk`) also apply on `static.ju25.uk`.
- The portfolio redesign added pages without any infrastructure change, because only these two paths are routed.

## Rejected

- **A second distribution and bucket.** Clean separation, double the resources.
- **Lambda@Edge.** More capable, slower to deploy and more expensive for a path rewrite.
