variable "function_name"      { type = string }
variable "handler"             { type = string }
variable "source_dir"          { type = string }
variable "runtime"             { type = string; default = "python3.12" }
variable "memory_size"         { type = number; default = 512 }
variable "timeout"             { type = number; default = 30 }
variable "environment_vars"    { type = map(string); default = {} }
variable "vpc_id"              { type = string }
variable "subnet_ids"          { type = list(string) }
variable "security_group_ids"  { type = list(string) }
variable "sqs_trigger_arn"     { type = string; default = "" }
variable "sqs_arns_to_send"    { type = list(string); default = [] }
variable "s3_write_arns"       { type = list(string); default = [] }
variable "secret_arns"         { type = list(string); default = [] }
variable "log_retention_days"  { type = number; default = 14 }
