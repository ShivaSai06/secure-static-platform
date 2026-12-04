# Cost

These are **estimates from list prices**, not a bill. Deployed on 4 December 2026; no bill has been measured yet. Prices change; check the AWS
pricing pages for your region and plan.

| Item | Price used (ap-south-2) | Expected for this site |
|---|---|---|
| S3 storage | about USD 0.025 per GB-month | well under 1 MB: below one cent |
| S3 PUT and LIST | USD 0.005 per 1,000 | a few hundred deploy requests: below one cent |
| S3 GET | USD 0.004 per 10,000 | only cache misses: below one cent |
| State bucket | same storage prices | below one cent |
| CloudFront (pay-as-you-go) | an always-free monthly allowance of 1 TB and 10 million requests applies | zero at demonstration traffic |
| CloudFront invalidations | first 1,000 paths a month free; each deploy uses one | zero |
| IAM, CloudFormation for these resources | no charge | zero |
| ACM public certificate | no charge | zero |
| DNS at Cloudflare (existing zone) | no added charge | zero |
| GitHub Actions standard runners, public repository | no charge | zero |

Expected total: **under USD 0.10 a month**.

## What keeps charging

Stored objects and their old versions in both buckets, plus requests and any traffic beyond free allowances.
An attacker or crawler generating heavy traffic would increase the bill; there is no WAF or rate limit.

## How cost is limited

No always-running compute, NAT gateway, load balancer, WAF, KMS key, logging bucket or monitoring service. Old
site versions expire after 30 days and old state versions after 90.

## Watching it

Set an AWS Budget with an email alert for the account, and check the bill after the first week.

Stop all charges with [cleanup](cleanup.md).
