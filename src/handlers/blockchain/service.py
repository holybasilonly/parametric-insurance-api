"""
Blockchain transaction dispatch service.
Builds and submits transactions for each supported operation type.
"""
import json
import os
import boto3
import logging
from pathlib import Path
from shared.blockchain import get_web3, get_contract, submit_transaction

logger = logging.getLogger(__name__)

_sqs = boto3.client("sqs", region_name=os.environ.get("AWS_REGION", "us-east-1"))

_ABI_DIR = Path(__file__).parent / "abi"


def _load_abi(name: str) -> list:
    path = _ABI_DIR / f"{name}.json"
    with open(path) as f:
        return json.load(f)["abi"]


class BlockchainService:

    def dispatch(self, operation: str, payload: dict) -> str:
        """Route an operation to the appropriate transaction builder."""
        handlers = {
            "createPolicy":   self._create_policy,
            "depositPremium": self._deposit_premium,
            "cancelPolicy":   self._cancel_policy,
        }
        handler = handlers.get(operation)
        if not handler:
            raise ValueError(f"Unknown blockchain operation: {operation}")
        return handler(payload)

    def _create_policy(self, payload: dict) -> str:
        from web3 import Web3
        registry = get_contract("policyRegistry", _load_abi("PolicyRegistry"))

        # Encode trigger params: (operator_uint8, threshold_int256)
        trigger = payload["triggerParams"]
        op_map  = {"GTE": 0, "LTE": 1, "GT": 2, "LT": 3, "EQ": 4}
        encoded_trigger = Web3.solidity_keccak(
            ["uint8", "int256"],
            [op_map[trigger["operator"]], int(float(trigger["threshold"]) * 1_000_000)]
        )

        product_type_hash = Web3.keccak(text=payload["productType"])
        policy_id_hash    = Web3.keccak(text=payload["policyId"])

        fn = registry.functions.createPolicy(
            policy_id_hash,
            Web3.to_checksum_address(payload["holderAddress"]),
            product_type_hash,
            encoded_trigger,
            int(float(payload["premiumAmount"]) * 10**6),
            int(float(payload["payoutAmount"]) * 10**6),
            os.environ["USDC_TOKEN_ADDRESS"],
            int(payload["startDate"]),
            int(payload["endDate"]),
        )
        return submit_transaction(fn)

    def _deposit_premium(self, payload: dict) -> str:
        from web3 import Web3
        vault = get_contract("premiumVault", _load_abi("PremiumVault"))
        fn = vault.functions.depositPremium(
            Web3.keccak(text=payload["policyId"]),
            Web3.to_checksum_address(payload["holderAddress"]),
            int(float(payload["amount"]) * 10**6),
            Web3.to_checksum_address(os.environ["USDC_TOKEN_ADDRESS"]),
        )
        return submit_transaction(fn)

    def _cancel_policy(self, payload: dict) -> str:
        from web3 import Web3
        registry = get_contract("policyRegistry", _load_abi("PolicyRegistry"))
        fn = registry.functions.cancelPolicy(Web3.keccak(text=payload["policyId"]))
        return submit_transaction(fn)
