output "kms_key_arn"                  { value = aws_kms_key.main.arn }
output "db_secret_arn"                { value = aws_secretsmanager_secret.db.arn }
output "redis_secret_arn"             { value = aws_secretsmanager_secret.redis.arn }
output "blockchain_secret_arn"        { value = aws_secretsmanager_secret.blockchain.arn }
output "contract_addresses_secret_arn" { value = aws_secretsmanager_secret.contract_addresses.arn }
