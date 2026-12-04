# 0005. S3 lock files for Terraform state, no DynamoDB

Status: Accepted. Recorded 4 December 2026.

## Context

Two concurrent `terraform apply` runs on one state can corrupt it. The usual answer was a DynamoDB lock table.
Since Terraform 1.10 the S3 backend can lock with a lock file in the bucket itself.

## Decision

`use_lockfile = true` in `infra/terraform/backend.tf`, no DynamoDB table. The state bucket keeps noncurrent
versions, so a damaged state can be recovered. Workflows that change AWS share one concurrency group, so they
queue rather than compete.

## Consequences

- One fewer resource to create, secure and pay for.
- Every Terraform used against this state must be 1.10 or later; the workflows pin 1.16.
- An interrupted run can leave a lock file behind: see [the runbook](../runbooks/terraform-state.md).

## Rejected

- **DynamoDB lock table.** Works with any Terraform version, but deprecated in favour of S3 locking.
- **No locking.** The concurrency group alone does not protect against a run from a workstation.
