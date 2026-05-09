output "api_gateway_url" {
  description = "Base URL for the REST API"
  value       = module.api_gateway.invoke_url
}

output "vpc_id" {
  description = "VPC ID — referenced by indexer and oracle repos via remote state"
  value       = module.vpc.vpc_id
}

output "private_subnet_ids" {
  description = "Private subnet IDs — referenced by indexer and oracle repos"
  value       = module.vpc.private_subnet_ids
}

output "lambda_security_group_id" {
  description = "Lambda security group ID — referenced by indexer and oracle repos"
  value       = module.lambda_security_group.id
}

output "rds_endpoint" {
  description = "Aurora cluster endpoint"
  value       = module.rds.cluster_endpoint
  sensitive   = true
}

output "db_secret_arn" {
  description = "Secrets Manager ARN for DB credentials — referenced by indexer repo"
  value       = module.secrets.db_secret_arn
}

output "cognito_user_pool_id" {
  value = module.cognito.user_pool_id
}

output "cognito_client_id" {
  value = module.cognito.client_id
}
