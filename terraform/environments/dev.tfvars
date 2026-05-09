environment        = "dev"
aws_region         = "us-east-1"
rds_min_acu        = 0.5
rds_max_acu        = 2
rds_multi_az       = false
usdc_token_address = "0xYourSepoliaUSDCAddress"
from_email         = "noreply@parametricinsurance.example.com"
# Sensitive vars: pass via TF_VAR_db_password, TF_VAR_blockchain_rpc_url, TF_VAR_signer_private_key
