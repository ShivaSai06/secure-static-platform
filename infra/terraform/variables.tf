variable "project_name" {
  description = "Prefix for resource names and the Project tag. Must match ProjectName in the bootstrap stack, because IAM permissions are scoped to it."
  type        = string
  default     = "secure-static-platform"

  validation {
    # bucket_prefix is limited to 37 characters and "-site-" uses 6.
    condition     = can(regex("^[a-z][a-z0-9-]{1,29}[a-z0-9]$", var.project_name))
    error_message = "project_name must be 3-31 characters: lowercase letters, digits and hyphens, starting with a letter and not ending with a hyphen."
  }
}

variable "aws_region" {
  description = "Region for the S3 origin bucket."
  type        = string
  default     = "ap-south-2"

  validation {
    condition     = can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.aws_region))
    error_message = "aws_region must look like a region code, for example ap-south-2."
  }
}

variable "price_class" {
  description = "CloudFront edge locations to use. PriceClass_200 includes India; PriceClass_100 does not."
  type        = string
  default     = "PriceClass_200"

  validation {
    condition     = contains(["PriceClass_100", "PriceClass_200", "PriceClass_All"], var.price_class)
    error_message = "price_class must be PriceClass_100, PriceClass_200 or PriceClass_All."
  }
}

variable "noncurrent_version_expiration_days" {
  description = "Days to keep old versions of site objects."
  type        = number
  default     = 30

  validation {
    condition     = var.noncurrent_version_expiration_days >= 1 && floor(var.noncurrent_version_expiration_days) == var.noncurrent_version_expiration_days
    error_message = "noncurrent_version_expiration_days must be a whole number of at least 1."
  }
}

variable "domain_names" {
  description = "Custom hostnames for the site; the first is the main address. Leave empty to use the cloudfront.net name."
  type        = list(string)
  default     = []

  validation {
    condition = alltrue([
      for name in var.domain_names : can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,}$", name))
    ])
    error_message = "domain_names must be plain lowercase hostnames, for example static.example.com."
  }
}

variable "showcase_domain" {
  description = "One of domain_names that should open on the projects showcase page. Empty for none."
  type        = string
  default     = ""

  validation {
    condition     = var.showcase_domain == "" || contains(var.domain_names, var.showcase_domain)
    error_message = "showcase_domain must be empty or one of domain_names."
  }
}
