"""
Blockchain Interaction Service Lambda handler.
Triggered by SQS (blockchain-ops-queue).
Signs and submits transactions to Ethereum via web3.py.
"""
import json
import logging
from .service import BlockchainService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_service = BlockchainService()


def lambda_handler(event: dict, context) -> dict:
    """
    Processes SQS records. Each record contains one blockchain operation.
    Failures are caught per-record; the record is allowed to fail naturally
    and land in the DLQ after maxReceiveCount retries.
    """
    results = []
    for record in event.get("Records", []):
        message_id = record.get("messageId", "unknown")
        try:
            body = json.loads(record["body"])
            operation = body.get("operation")
            logger.info("Processing blockchain op: %s (messageId=%s)", operation, message_id)

            tx_hash = _service.dispatch(operation, body)
            logger.info("Transaction submitted: %s (op=%s)", tx_hash, operation)
            results.append({"messageId": message_id, "txHash": tx_hash, "status": "submitted"})

        except Exception as exc:
            logger.exception("Failed to process messageId=%s: %s", message_id, exc)
            # Re-raise to mark the record as failed → SQS retry → DLQ
            raise

    return {"processed": len(results), "results": results}
