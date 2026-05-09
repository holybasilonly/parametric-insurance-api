output "docs_bucket_name" { value = aws_s3_bucket.docs.id }
output "docs_bucket_arn"  { value = aws_s3_bucket.docs.arn }
output "kyc_bucket_name"  { value = aws_s3_bucket.kyc.id }
output "kyc_bucket_arn"   { value = aws_s3_bucket.kyc.arn }
