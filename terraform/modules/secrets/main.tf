resource "aws_kms_key" "main" {
  description             = "KMS key for parametric-insurance secrets (${var.environment})"
  deletion_window_in_days = 14
  enable_key_rotation     = true
}

resource "aws_kms_alias" "main" {
  name          = "alias/parametric-insurance-${var.environment}"
  target_key_id = aws_kms_key.main.key_id
}

resource "aws_secretsmanager_secret" "db" {
  name       = "parametric-insurance/db/${var.environment}"
  kms_key_id = aws_kms_key.main.arn
}

resource "aws_secretsmanager_secret_version" "db" {
  secret_id = aws_secretsmanager_secret.db.id
  secret_string = jsonencode({
    username = "dbadmin"
    password = var.db_password
    host     = ""   # filled after RDS is created
    port     = 5432
    dbname   = "parametric_insurance"
  })
}

resource "aws_secretsmanager_secret" "redis" {
  name       = "parametric-insurance/redis/${var.environment}"
  kms_key_id = aws_kms_key.main.arn
}

resource "aws_secretsmanager_secret_version" "redis" {
  secret_id = aws_secretsmanager_secret.redis.id
  secret_string = jsonencode({
    host     = ""   # filled after ElastiCache is created
    port     = 6379
    password = var.redis_password
  })
}

resource "aws_secretsmanager_secret" "blockchain" {
  name       = "parametric-insurance/blockchain/${var.environment}"
  kms_key_id = aws_kms_key.main.arn
}

resource "aws_secretsmanager_secret_version" "blockchain" {
  secret_id = aws_secretsmanager_secret.blockchain.id
  secret_string = jsonencode({
    rpc_url            = var.blockchain_rpc
    signer_private_key = var.signer_key
  })
}

resource "aws_secretsmanager_secret" "contract_addresses" {
  name        = "parametric-insurance/contracts/${var.environment}"
  kms_key_id  = aws_kms_key.main.arn
  description = "Deployed Ethereum contract addresses — populated by Hardhat deploy script"
}
