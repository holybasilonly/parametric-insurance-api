resource "aws_sqs_queue" "blockchain_ops_dlq" {
  name                      = "parametric-insurance-blockchain-ops-dlq-${var.environment}"
  message_retention_seconds = 1209600  # 14 days
}

resource "aws_sqs_queue" "blockchain_ops" {
  name                       = "parametric-insurance-blockchain-ops-${var.environment}"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 86400
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.blockchain_ops_dlq.arn
    maxReceiveCount     = 3
  })
}

resource "aws_sqs_queue" "indexer_sync_dlq" {
  name                      = "parametric-insurance-indexer-sync-dlq-${var.environment}"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "indexer_sync" {
  name                       = "parametric-insurance-indexer-sync-${var.environment}"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 86400
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.indexer_sync_dlq.arn
    maxReceiveCount     = 3
  })
}

resource "aws_sqs_queue" "notification" {
  name                       = "parametric-insurance-notification-${var.environment}"
  visibility_timeout_seconds = 60
  message_retention_seconds  = 3600
}

resource "aws_cloudwatch_metric_alarm" "blockchain_dlq_alarm" {
  alarm_name          = "parametric-insurance-blockchain-dlq-nonempty-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = 60
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "Blockchain ops DLQ has messages — investigate failed transactions"
  dimensions          = { QueueName = aws_sqs_queue.blockchain_ops_dlq.name }
}
