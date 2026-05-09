variable "environment"          { type = string }
variable "cognito_user_pool_arn" { type = string }
variable "lambda_arns"           { type = map(string) }
