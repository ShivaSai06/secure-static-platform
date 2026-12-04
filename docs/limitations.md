# Known limitations and future work

## Security

- The default CloudFront certificate fixes the minimum protocol at TLSv1. A modern minimum needs a custom
  domain and an ACM certificate in `us-east-1`.
- No WAF, rate limiting, access logs or threat detection.
- Some IAM permissions cannot be narrowed; see [security](security.md).
- A single maintainer approves their own deployments.

## Reliability and operations

- One origin bucket in one region, no failover.
- No monitoring, alarms or uptime checks.
- Real 403 problems look like 404 to visitors.
- One environment: there is no staging copy.
- The plan reviewed before approval is recalculated at apply time.

## Not yet verified

- Nothing has been deployed, so IAM sufficiency, CloudFront creation and every post-deployment check are untested.
- The architecture SVG was drawn by hand to match the Mermaid source. `scripts/render_diagram.sh` can generate it
  from the source instead, but has not been run.
- Assets are not fingerprinted, so they use a short cache lifetime.

## Possible next steps

Custom domain with a stricter TLS policy, CloudFront logging, an uptime check with an alarm, a preview
environment per pull request, and fingerprinted assets.
