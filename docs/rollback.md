# Rollback

## Website

Publish an earlier commit that is already on `main`:

```bash
git log --oneline -- site
gh workflow run deploy-site.yml -f ref=<commit>
```

Approve `production`. Verification confirms that `version.json` shows that commit. Then revert the bad change on
`main`, otherwise the next site merge publishes it again.

If GitHub is unavailable, S3 versioning keeps previous object versions for 30 days.

## Infrastructure

Revert the commit in a pull request and let the apply workflow run it. Read the plan: reverting can **replace**
a resource, and replacing the distribution changes the site's address.

## Terraform state

The state bucket keeps old versions for 90 days. Restore only if state is damaged: stop all runs, download the
version you need, and compare with `terraform plan` before changing anything else.

## Bootstrap stack

Change `bootstrap.yaml` and run `aws cloudformation deploy` again with `--no-execute-changeset` first.
CloudFormation rolls back a failed update by itself. The state bucket is marked `Retain`.
