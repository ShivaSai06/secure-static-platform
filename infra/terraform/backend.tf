# Partial configuration. The bucket and region come from the bootstrap stack
# and are supplied at init time, so no account-specific value is committed:
#
#   terraform init \
#     -backend-config="bucket=<StateBucketName output>" \
#     -backend-config="region=ap-south-2"
#
# Local validation does not need the backend: terraform init -backend=false
terraform {
  backend "s3" {
    key          = "secure-static-platform/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
