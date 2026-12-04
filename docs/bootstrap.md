# Bootstrap

One-time setup. **Every step here changes GitHub or AWS: review before running.**

## Prerequisites

- AWS credentials allowed to create CloudFormation stacks, S3 buckets and IAM roles.
- The GitHub OIDC provider `token.actions.githubusercontent.com` already exists in the account.
- GitHub CLI signed in with access to create repositories.

## 1. Create the repository

```bash
gh repo create <owner>/secure-static-platform --public --source . --remote origin
```

Use your GitHub `noreply` address before the first commit, so no personal email is published:

```bash
git config user.email "<id>+<login>@users.noreply.github.com"
```

Do not push yet if you want environments configured first. Pushing is safe either way: AWS jobs are skipped
until `DEPLOY_ENABLED` is `true`.

## 2. Look up the numeric IDs

```bash
gh api repos/<owner>/secure-static-platform --jq '{repo_id: .id, owner_id: .owner.id}'
gh api repos/<owner>/secure-static-platform/actions/oidc/customization/sub
```

The second command shows how the subject claim is formatted. The template expects the immutable format,
`repo:OWNER@OWNER_ID/REPO@REPO_ID:...`. If the repository reports a different format, fix the template first.

## 3. Review, then deploy the stack

Parameter names are listed in [parameters.example.json](../infra/bootstrap/parameters.example.json).

```bash
aws cloudformation deploy \
  --region ap-south-2 \
  --stack-name secure-static-platform-bootstrap \
  --template-file infra/bootstrap/bootstrap.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --no-execute-changeset \
  --parameter-overrides \
    GitHubOwner=<owner> GitHubOwnerId=<owner id> \
    GitHubRepo=secure-static-platform GitHubRepoId=<repo id>
```

`--no-execute-changeset` only prepares a change set. Read it, then run the same command without that flag.

## 4. Create the environments

```bash
REPO=<owner>/secure-static-platform
REVIEWER_ID=$(gh api user --jq .id)

for env in infra production; do
  gh api --method PUT "repos/$REPO/environments/$env" --input - <<JSON
{"reviewers":[{"type":"User","id":$REVIEWER_ID}],
 "deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}
JSON
  gh api --method POST "repos/$REPO/environments/$env/deployment-branch-policies" -f name=main
done
```

## 5. Store configuration without printing it

```bash
out() {
  aws cloudformation describe-stacks --region ap-south-2 \
    --stack-name secure-static-platform-bootstrap \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

out PlanRoleArn   | gh secret set AWS_PLAN_ROLE_ARN   --repo "$REPO"
out ApplyRoleArn  | gh secret set AWS_APPLY_ROLE_ARN  --repo "$REPO" --env infra
out DeployRoleArn | gh secret set AWS_DEPLOY_ROLE_ARN --repo "$REPO" --env production
gh variable set TF_STATE_BUCKET --repo "$REPO" --body "$(out StateBucketName)"
```

| Name | Kind | Set when |
|---|---|---|
| `AWS_PLAN_ROLE_ARN` | repository secret | after bootstrap |
| `AWS_APPLY_ROLE_ARN` | secret of `infra` | after bootstrap |
| `AWS_DEPLOY_ROLE_ARN` | secret of `production` | after bootstrap |
| `TF_STATE_BUCKET` | repository variable | after bootstrap |
| `DEPLOY_ENABLED` | repository variable, `true` | when you are ready to deploy |
| `SITE_URL`, `SITE_BUCKET`, `DISTRIBUTION_ID` | repository variables | after the first apply |
| `DOMAIN_NAMES` | repository variable, JSON list; optional | before the first apply with a custom domain |
| `SHOWCASE_DOMAIN` | repository variable, one of those names; optional | to open that hostname on the projects page |

## 6. Protect `main`

Require pull requests and the `Terraform`, `Security scans` and `Website and repository tests` checks.

Continue with [deployment](deployment.md).
