# 0003. GitHub OIDC, no stored access keys

Status: Accepted. Recorded 4 December 2026.

## Context

GitHub Actions must plan and apply Terraform and publish the site. Long-lived AWS access keys in repository
secrets can leak through logs, forks or a compromised action, and they do not expire.

## Decision

GitHub's OIDC provider issues a short-lived token per job; AWS STS exchanges it for credentials that last about an
hour. Each role's trust policy pins:

- the audience `sts.amazonaws.com`;
- the exact subject with `StringEquals`, in the immutable format that includes numeric IDs:
  `repo:OWNER@OWNER_ID/REPO@REPO_ID:environment:NAME` (or `:pull_request`, `:ref:refs/heads/main` for the plan role).

The account's OIDC provider is shared with other projects and is only **referenced**, never created or changed.

## Consequences

- No AWS secret exists that could leak. Role ARNs are stored as secrets only to keep the account ID out of logs.
- A deleted and re-created repository with the same name cannot reuse the trust, because the IDs differ.
- The conditions must be exact. A typo or a job without its `environment` fails closed with the vague error
  `Not authorized to perform sts:AssumeRoleWithWebIdentity`: see [the runbook](../runbooks/oidc-failures.md).
- If whatever owns the shared provider deletes it, these pipelines stop authenticating.

## Rejected

- **IAM user access keys in secrets.** Long-lived and leakable.
- **Wildcard subjects such as `repo:OWNER/REPO:*`.** Any branch or workflow could assume the apply role.
