"""
web3.py client factory.
RPC URL and signer private key are read from Secrets Manager.
"""
import json
import os
import boto3
from functools import lru_cache
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware


_secrets_client = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "us-east-1"))


@lru_cache(maxsize=1)
def _get_blockchain_secrets() -> dict:
    secret_arn = os.environ["BLOCKCHAIN_SECRET_ARN"]
    response = _secrets_client.get_secret_value(SecretId=secret_arn)
    return json.loads(response["SecretString"])


@lru_cache(maxsize=1)
def _get_contract_addresses() -> dict:
    secret_arn = os.environ["CONTRACT_ADDRESSES_SECRET_ARN"]
    response = _secrets_client.get_secret_value(SecretId=secret_arn)
    return json.loads(response["SecretString"])


@lru_cache(maxsize=1)
def get_web3() -> Web3:
    secrets = _get_blockchain_secrets()
    w3 = Web3(Web3.HTTPProvider(secrets["rpc_url"], request_kwargs={"timeout": 30}))
    # Required for PoA networks (Sepolia, etc.)
    w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
    if not w3.is_connected():
        raise RuntimeError("Failed to connect to Ethereum node")
    return w3


def get_signer_account():
    """Returns a LocalAccount from the stored private key."""
    secrets = _get_blockchain_secrets()
    w3 = get_web3()
    return w3.eth.account.from_key(secrets["signer_private_key"])


def get_contract(contract_name: str, abi: list):
    """
    Instantiate a contract by name using stored addresses.
    contract_name: one of 'policyRegistry' | 'premiumVault' | 'claimsProcessor' | 'oracleConsumer'
    """
    addresses = _get_contract_addresses()
    address = addresses[contract_name]
    w3 = get_web3()
    return w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)


def submit_transaction(contract_fn, gas_limit: int = 300_000) -> str:
    """
    Sign and submit a contract function call transaction.
    Returns the transaction hash (hex string).
    """
    w3 = get_web3()
    account = get_signer_account()
    nonce = w3.eth.get_transaction_count(account.address, "pending")

    tx = contract_fn.build_transaction({
        "from":     account.address,
        "nonce":    nonce,
        "gas":      gas_limit,
        "gasPrice": w3.eth.gas_price,
        "chainId":  w3.eth.chain_id,
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=account.key)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    return tx_hash.hex()
