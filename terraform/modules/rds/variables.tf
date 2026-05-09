variable "environment"   { type = string }
variable "vpc_id"        { type = string }
variable "subnet_ids"    { type = list(string) }
variable "lambda_sg_id"  { type = string }
variable "db_secret_arn" { type = string }
variable "min_acu"       { type = number; default = 0.5 }
variable "max_acu"       { type = number; default = 4 }
variable "multi_az"      { type = bool; default = false }
