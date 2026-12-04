# Interview questions and answers

**Why not S3 static website hosting?**
The website endpoint serves only HTTP and needs public objects. CloudFront gives HTTPS, caching and response
headers while the bucket stays private.

**What is Origin Access Control?**
A CloudFront setting that signs origin requests with SigV4. S3 then authorises the CloudFront service principal
through the bucket policy. It replaces Origin Access Identity and also supports SSE-KMS and all regions.

**Why does the bucket policy have an `AWS:SourceArn` condition?**
`cloudfront.amazonaws.com` acts for every AWS customer. Without the condition, someone else's distribution could
read the bucket. This is the confused deputy problem.

**Why does a missing page return 403 from S3?**
Without `s3:ListBucket`, S3 will not reveal whether a key exists. CloudFront maps the 403 to a 404 page.

**How does OIDC replace access keys?**
GitHub signs a token describing the repository and run. STS validates it against the registered provider and the
role's trust policy and returns temporary credentials. There is nothing long-lived to leak or rotate.

**What stops another repository assuming your role?**
The trust policy requires an exact audience and subject. The subject includes the owner and repository numeric
IDs, so recreating a repository with the same name does not match.

**Why does a job's environment matter to IAM?**
When a job uses an environment, the subject ends in `environment:<name>`. Only that job can assume the role, and
GitHub holds it until a reviewer approves.

**Why three roles?**
Least privilege per stage. A compromised pull request run gets read access only; publishing content cannot change
infrastructure.

**Can your apply role escalate its privileges?**
It has no IAM permissions. It can still change the site bucket policy and CloudFront resources, and a few
CloudFront actions cannot be resource-scoped; those are documented.

**Why remote state, and how is it locked?**
Pipelines run on throwaway runners, so state must persist and be shared. `use_lockfile` writes a `.tflock` object
using an S3 conditional write, so only one run can hold it.

**Why CloudFormation for bootstrap and Terraform for the rest?**
Terraform needs the state bucket before it can start. CloudFormation keeps its own state, and it keeps role
creation out of the pipeline.

**How do you test infrastructure without deploying?**
`terraform test` with a mocked provider asserts the security properties of the configuration. Tests parse the
CloudFormation template and workflows. These cannot prove AWS will accept the apply or that permissions suffice.

**Invalidation or versioned file names?**
Invalidation is simple and fine for a small site. Fingerprinted names allow long cache lifetimes and instant
rollback, but need a build step.

**How would you roll back?**
Re-run the deploy workflow with an earlier commit from `main`, verify, then revert on `main`.

**Where would this fall short in production?**
No custom domain or modern TLS policy, no WAF, logging or alarms, one region, one environment and self-approval.

**What happens if S3 goes down in the region?**
Cached objects continue to be served until they expire; misses fail. An origin group with a replicated bucket
would address it, at extra cost.
