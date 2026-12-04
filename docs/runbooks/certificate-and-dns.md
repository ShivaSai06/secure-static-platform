# Certificate or DNS problem

**Last exercised:** partly. The first apply with custom names (4 December 2026) requested the certificate and
completed DNS validation through DNS-only CNAMEs at Cloudflare. The certificate was checked live on 4 December: issued by Amazon for `static.ju25.uk`, valid to
20 June 2027, and a TLS 1.1 connection was refused. A renewal has not happened yet.

## Symptoms and causes

| Symptom | Likely cause |
|---|---|
| Name does not resolve | The CNAME at Cloudflare is missing or points elsewhere |
| Browser shows a certificate name mismatch | The name is not in `DOMAIN_NAMES`, so it is not on the certificate or the distribution |
| Cloudflare error page instead of the site | The record is **proxied** (orange cloud); it must be DNS only |
| Apply waits at certificate validation | Validation records missing or proxied; apply waits up to 50 minutes |
| Certificate expired | Validation records were deleted, so ACM could not renew |

## 1. Look at DNS

```bash
dig +short static.ju25.uk CNAME
dig +short projects.ju25.uk CNAME
```

Both should return the distribution's `*.cloudfront.net` name (the `distribution_domain_name` Terraform output).

## 2. Look at the certificate

```bash
echo | openssl s_client -connect static.ju25.uk:443 -servername static.ju25.uk 2>/dev/null \
  | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName
aws acm list-certificates --region us-east-1 \
  --query 'CertificateSummaryList[].{name:DomainName,status:Status,renewal:RenewalEligibility}'
```

## 3. Fix

- Missing or wrong record: **add** the CNAME as DNS only. Do not edit or delete other records in the zone.
- Validation records: get them from ACM, add them as DNS-only CNAMEs and **keep them**, so renewal works:

  ```bash
  aws acm describe-certificate --region us-east-1 --certificate-arn <arn> \
    --query 'Certificate.DomainValidationOptions[].ResourceRecord'
  ```

- New hostname: add it to `DOMAIN_NAMES`, run Terraform apply. A new certificate is created before the old one is removed
  (`create_before_destroy`), so add its validation record when the apply asks, then the hostname's CNAME.

## Confirm

```bash
curl -sI https://static.ju25.uk/ | head -1
curl -sI http://static.ju25.uk/ | grep -i '^location'      # https://...
```
