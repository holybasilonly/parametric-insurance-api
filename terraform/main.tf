terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "parametric-insurance"
      Component   = "api"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# ── VPC ──────────────────────────────────────────────────────────────────────
module "vpc" {
  source      = "./modules/vpc"
  environment = var.environment
  aws_region  = var.aws_region
}

# ── Cognito ──────────────────────────────────────────────────────────────────
module "cognito" {
  source      = "./modules/cognito"
  environment = var.environment
  app_name    = "parametric-insurance"
}

# ── Secrets Manager ──────────────────────────────────────────────────────────
module "secrets" {
  source         = "./modules/secrets"
  environment    = var.environment
  kms_key_arn    = module.secrets.kms_key_arn
  db_password    = var.db_password
  redis_password = var.redis_password
  blockchain_rpc = var.blockchain_rpc_url
  signer_key     = var.signer_private_key
}

# ── Aurora PostgreSQL ─────────────────────────────────────────────────────────
module "rds" {
  source         = "./modules/rds"
  environment    = var.environment
  vpc_id         = module.vpc.vpc_id
  subnet_ids     = module.vpc.private_subnet_ids
  lambda_sg_id   = module.lambda_security_group.id
  db_secret_arn  = module.secrets.db_secret_arn
  min_acu        = var.rds_min_acu
  max_acu        = var.rds_max_acu
  multi_az       = var.rds_multi_az
}

# ── ElastiCache Redis ─────────────────────────────────────────────────────────
module "elasticache" {
  source       = "./modules/elasticache"
  environment  = var.environment
  vpc_id       = module.vpc.vpc_id
  subnet_ids   = module.vpc.private_subnet_ids
  lambda_sg_id = module.lambda_security_group.id
}

# ── Lambda Security Group ─────────────────────────────────────────────────────
module "lambda_security_group" {
  source      = "./modules/lambda_sg"
  environment = var.environment
  vpc_id      = module.vpc.vpc_id
}

# ── S3 Buckets ────────────────────────────────────────────────────────────────
module "s3" {
  source      = "./modules/s3"
  environment = var.environment
}

# ── SQS Queues ────────────────────────────────────────────────────────────────
module "sqs" {
  source      = "./modules/sqs"
  environment = var.environment
}

# ── SNS Topics ────────────────────────────────────────────────────────────────
module "sns" {
  source      = "./modules/sns"
  environment = var.environment
}

# ── Lambda Functions ──────────────────────────────────────────────────────────
locals {
  common_env = {
    DB_SECRET_ARN              = module.secrets.db_secret_arn
    REDIS_SECRET_ARN           = module.secrets.redis_secret_arn
    BLOCKCHAIN_SECRET_ARN      = module.secrets.blockchain_secret_arn
    CONTRACT_ADDRESSES_SECRET_ARN = module.secrets.contract_addresses_secret_arn
    COGNITO_USER_POOL_ID       = module.cognito.user_pool_id
    COGNITO_CLIENT_ID          = module.cognito.client_id
    BLOCKCHAIN_OPS_QUEUE_URL   = module.sqs.blockchain_ops_queue_url
    KYC_BUCKET_NAME            = module.s3.kyc_bucket_name
    AWS_REGION                 = var.aws_region
    ENVIRONMENT                = var.environment
    FROM_EMAIL                 = var.from_email
    USDC_TOKEN_ADDRESS         = var.usdc_token_address
  }
}

module "lambda_policy" {
  source           = "./modules/lambda"
  function_name    = "parametric-insurance-policy-${var.environment}"
  handler          = "src/handlers/policy/handler.lambda_handler"
  source_dir       = "${path.root}/../"
  environment_vars = local.common_env
  vpc_id           = module.vpc.vpc_id
  subnet_ids       = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  sqs_arns_to_send = [module.sqs.blockchain_ops_queue_arn]
  s3_write_arns    = ["${module.s3.docs_bucket_arn}/policies/*"]
  secret_arns      = [module.secrets.db_secret_arn, module.secrets.redis_secret_arn]
}

module "lambda_payment" {
  source           = "./modules/lambda"
  function_name    = "parametric-insurance-payment-${var.environment}"
  handler          = "src/handlers/payment/handler.lambda_handler"
  source_dir       = "${path.root}/../"
  environment_vars = local.common_env
  vpc_id           = module.vpc.vpc_id
  subnet_ids       = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  sqs_arns_to_send = [module.sqs.blockchain_ops_queue_arn]
  secret_arns      = [module.secrets.db_secret_arn, module.secrets.redis_secret_arn]
}

module "lambda_user" {
  source           = "./modules/lambda"
  function_name    = "parametric-insurance-user-${var.environment}"
  handler          = "src/handlers/user/handler.lambda_handler"
  source_dir       = "${path.root}/../"
  environment_vars = local.common_env
  vpc_id           = module.vpc.vpc_id
  subnet_ids       = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  s3_write_arns    = ["${module.s3.kyc_bucket_arn}/*"]
  secret_arns      = [module.secrets.db_secret_arn]
}

module "lambda_claims" {
  source           = "./modules/lambda"
  function_name    = "parametric-insurance-claims-${var.environment}"
  handler          = "src/handlers/claims/handler.lambda_handler"
  source_dir       = "${path.root}/../"
  environment_vars = local.common_env
  vpc_id           = module.vpc.vpc_id
  subnet_ids       = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  secret_arns      = [module.secrets.db_secret_arn, module.secrets.redis_secret_arn]
}

module "lambda_notification" {
  source             = "./modules/lambda"
  function_name      = "parametric-insurance-notification-${var.environment}"
  handler            = "src/handlers/notification/handler.lambda_handler"
  source_dir         = "${path.root}/../"
  environment_vars   = local.common_env
  vpc_id             = module.vpc.vpc_id
  subnet_ids         = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  sqs_trigger_arn    = module.sqs.notification_queue_arn
  secret_arns        = [module.secrets.db_secret_arn]
}

module "lambda_blockchain" {
  source             = "./modules/lambda"
  function_name      = "parametric-insurance-blockchain-${var.environment}"
  handler            = "src/handlers/blockchain/handler.lambda_handler"
  source_dir         = "${path.root}/../"
  memory_size        = 512
  timeout            = 60
  environment_vars   = local.common_env
  vpc_id             = module.vpc.vpc_id
  subnet_ids         = module.vpc.private_subnet_ids
  security_group_ids = [module.lambda_security_group.id]
  sqs_trigger_arn    = module.sqs.blockchain_ops_queue_arn
  secret_arns        = [module.secrets.blockchain_secret_arn, module.secrets.contract_addresses_secret_arn]
}

# ── API Gateway ───────────────────────────────────────────────────────────────
module "api_gateway" {
  source               = "./modules/api_gateway"
  environment          = var.environment
  cognito_user_pool_arn = module.cognito.user_pool_arn
  lambda_arns = {
    policy       = module.lambda_policy.function_arn
    payment      = module.lambda_payment.function_arn
    user         = module.lambda_user.function_arn
    claims       = module.lambda_claims.function_arn
    notification = module.lambda_notification.function_arn
  }
}

# ── WAF ───────────────────────────────────────────────────────────────────────
module "waf_api" {
  source      = "./modules/waf"
  environment = var.environment
  scope       = "REGIONAL"
  resource_arn = module.api_gateway.stage_arn
}
