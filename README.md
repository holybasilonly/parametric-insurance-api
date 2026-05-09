# parametric-insurance-api

Central REST API for the parametric insurance platform. Six Python 3.12 Lambda functions behind API Gateway.

## Structure

```
src/
  handlers/
    policy/       POST/GET/PATCH/DELETE /policies
    payment/      POST/GET /payments
    user/         POST/GET/PATCH /users, POST /users/kyc
    claims/       GET /claims, GET /claims/{id}
    notification/ GET/POST /notifications/preferences + SQS consumer
    blockchain/   SQS consumer → signs + submits Ethereum transactions
  shared/
    db.py         SQLAlchemy Aurora connection
    models.py     ORM models
    auth.py       Cognito JWT verification
    cache.py      Redis client
    blockchain.py web3.py factory
    response.py   API Gateway response helpers
migrations/       Alembic DB migrations
terraform/        AWS infrastructure
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
```

## Run migrations

```bash
alembic upgrade head
```

## Terraform

```bash
cd terraform
terraform init
terraform plan  -var-file environments/dev.tfvars
terraform apply -var-file environments/dev.tfvars
```

Sensitive variables (supply as env vars):
```bash
export TF_VAR_db_password="..."
export TF_VAR_blockchain_rpc_url="https://eth-sepolia.g.alchemy.com/v2/..."
export TF_VAR_signer_private_key="0x..."
```

## Infrastructure owned by this repo

- VPC + subnets + NAT Gateway (outputs referenced by indexer + oracle repos)
- API Gateway + Cognito authorizer
- 6× Lambda functions
- Aurora PostgreSQL Serverless v2
- ElastiCache Redis
- S3 (docs + KYC buckets)
- SQS (blockchain-ops, indexer-sync, notification queues)
- SNS (claim-events, policy-events topics)
- WAF Web ACL
- Secrets Manager + KMS
