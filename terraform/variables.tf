variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Must be dev, staging, or prod"
  }
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "redis_password" {
  type      = string
  sensitive = true
  default   = ""
}

variable "blockchain_rpc_url" {
  type      = string
  sensitive = true
}

variable "signer_private_key" {
  type      = string
  sensitive = true
}

variable "usdc_token_address" {
  type        = string
  description = "USDC ERC-20 token contract address on the target network"
}

variable "from_email" {
  type    = string
  default = "noreply@parametricinsurance.example.com"
}

variable "rds_min_acu" {
  type    = number
  default = 0.5
}

variable "rds_max_acu" {
  type    = number
  default = 4
}

variable "rds_multi_az" {
  type    = bool
  default = false
}
