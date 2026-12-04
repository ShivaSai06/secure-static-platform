# Terraform state and locks

**Not exercised.** No lock has been left behind and no state has needed recovery. These steps follow the
Terraform and S3 documentation and this repository's settings; read each output before acting.

State lives in the bootstrap stack's bucket (`TF_STATE_BUCKET`), key `secure-static-platform/terraform.tfstate`, with an S3
lock file (`use_lockfile = true`) and versioning (noncurrent versions kept for 90 days).

## `Error acquiring the state lock`

1. **Make sure nothing is running.** All workflows that change AWS share the concurrency group
   `platform-change`, so a waiting or running one holds the lock legitimately:

   ```bash
   gh run list --limit 10
   ```

   A run waiting for approval keeps the group, not the lock. Approve or cancel it.
2. Read the lock ID from the error message. It also shows who took it and when.
3. Only if no run is active, from a checkout with credentials for the state bucket:

   ```bash
   cd infra/terraform
   terraform init -backend-config="bucket=<state bucket>" -backend-config="region=ap-south-2"
   terraform force-unlock <lock id>
   ```

Never delete the lock file while a run might be writing state.

## Damaged or wrong state

1. Stop: cancel queued runs, and do not apply.
2. List the versions of the state object:

   ```bash
   aws s3api list-object-versions --bucket <state bucket> --prefix <state key> \
     --query 'Versions[].{id:VersionId,at:LastModified,latest:IsLatest}'
   ```

3. Download the version from before the damage, keep a copy of the current one, and upload the good one as the
   new latest version.
4. Run a plan with the read-only role and read it in full. Expect `No changes` if the infrastructure is intact.

## Drift (state is fine, AWS changed)

Run `terraform-plan.yml`. If the plan shows changes nobody made in code, find out who made them before applying:
apply would put the code's version back.
