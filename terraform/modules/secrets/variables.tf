variable "environment"    { type = string }
variable "kms_key_arn"    { type = string; default = "" }
variable "db_password"    { type = string; sensitive = true }
variable "redis_password" { type = string; sensitive = true; default = "" }
variable "blockchain_rpc" { type = string; sensitive = true }
variable "signer_key"     { type = string; sensitive = true }
