# Known limitations and future work

## Security

- Without a custom domain, the default CloudFront certificate cannot enforce a minimum above TLSv1. With one,
  TLS 1.2 is required.
- DNS records are added by hand at an external provider; Terraform does not manage them.
- No WAF, rate limiting, access logs or threat detection.
- Some IAM permissions cannot be narrowed; see [security](security.md).
- A single maintainer approves their own deployments.

## Reliability and operations

- One origin bucket in one region, no failover.
- No monitoring, alarms or uptime checks. The metrics on the projects page are a dated snapshot.
- Real 403 problems look like 404 to visitors.
- One environment: there is no staging copy.
- The plan reviewed before approval is recalculated at apply time.

## Not yet verified

- The destroy workflow has not been run, so the apply role's delete permissions are untested.
- The architecture SVG was drawn by hand to match the Mermaid source. `scripts/render_diagram.sh` can generate it
  from the source instead, but has not been run.
- Assets are not fingerprinted, so they use a short cache lifetime.

## Possible next steps

CloudFront logging, an uptime check with an alarm, a preview
environment per pull request, and fingerprinted assets.
