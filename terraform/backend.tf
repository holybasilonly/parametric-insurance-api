terraform {
  backend "s3" {
    bucket         = "parametric-insurance-tfstate"
    key            = "api/${var.environment}/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "parametric-insurance-tflock"
    encrypt        = true
  }
}
