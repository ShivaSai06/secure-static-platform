# Pipeline cannot assume a role

**Last exercised:** not as an incident. `tests/test_bootstrap.py` checks the trust conditions on every pull
request. No role assumption has failed on this repository so far.

## Symptom

The `configure-aws-credentials` step fails with
`Not authorized to perform sts:AssumeRoleWithWebIdentity`. AWS gives no detail, by design.

## 1. Which job and which role?

| Workflow job | Role | Trusted subject ends with |
|---|---|---|
| plan (pull request) | plan | `:pull_request` |
| plan, verify (on `main`, no environment) | plan | `:ref:refs/heads/main` |
| apply, destroy | apply | `:environment:infra` |
| deploy | deploy | `:environment:production` |

A job that should be in an environment but is not gets a different subject and is refused. That is the intent.

## 2. Check the subject format

The roles expect the immutable format, `repo:OWNER@OWNER_ID/REPO@REPO_ID:...`.

```bash
gh api repos/ShivaSai06/secure-static-platform/actions/oidc/customization/sub
gh api repos/ShivaSai06/secure-static-platform --jq '{repo_id: .id, owner_id: .owner.id}'
```

The IDs must match the `GitHubOwnerId` and `GitHubRepoId` parameters of the bootstrap stack. A repository that was
deleted and re-created has a new ID, and the old trust correctly refuses it.

## 3. Check the role ARN secret

The ARN is stored as a secret (`AWS_PLAN_ROLE_ARN` for the repository, `AWS_APPLY_ROLE_ARN` in `infra`,
`AWS_DEPLOY_ROLE_ARN` in `production`). Compare with the stack outputs without printing them into a shared log:

```bash
aws cloudformation describe-stacks --region ap-south-2 --stack-name secure-static-platform-bootstrap \
  --query 'Stacks[0].Outputs[].OutputKey'
```

## 4. Check the shared provider still exists

```bash
aws iam list-open-id-connect-providers
```

If it is gone, **do not** create a new one from this repository: it is shared with other projects. Ask whoever
manages the account.

## Never

Widen the subject to a wildcard, or switch to access keys, to make a run pass.
