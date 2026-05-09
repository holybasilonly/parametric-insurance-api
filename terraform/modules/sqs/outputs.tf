output "blockchain_ops_queue_url"  { value = aws_sqs_queue.blockchain_ops.url }
output "blockchain_ops_queue_arn"  { value = aws_sqs_queue.blockchain_ops.arn }
output "indexer_sync_queue_url"    { value = aws_sqs_queue.indexer_sync.url }
output "indexer_sync_queue_arn"    { value = aws_sqs_queue.indexer_sync.arn }
output "notification_queue_url"    { value = aws_sqs_queue.notification.url }
output "notification_queue_arn"    { value = aws_sqs_queue.notification.arn }
