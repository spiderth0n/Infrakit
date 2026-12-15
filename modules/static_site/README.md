# static_site

Private S3 bucket fronted by a CloudFront CDN (origin access control, HTTPS redirect, SPA-style 404 fallback).

| Input | Default | Meaning |
| --- | --- | --- |
| bucket_name | required | Globally unique bucket name |
| default_root_object | index.html | Root document |
| price_class | PriceClass_100 | CDN price class |
| aliases / acm_certificate_arn | none | Optional custom domain |
