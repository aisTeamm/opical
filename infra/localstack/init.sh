#!/bin/bash
# LocalStack 준비 완료 시 실행: 녹음 버킷 + 분석 큐(+DLQ) 생성
set -e
awslocal s3 mb s3://opical-audio-local
awslocal s3api put-bucket-cors --bucket opical-audio-local --cors-configuration '{
  "CORSRules": [{"AllowedOrigins": ["http://localhost:5173"], "AllowedMethods": ["PUT", "GET"],
                 "AllowedHeaders": ["*"], "MaxAgeSeconds": 3000}]}'
awslocal sqs create-queue --queue-name opical-analysis-dlq-local
DLQ_ARN=$(awslocal sqs get-queue-attributes --queue-url \
  http://sqs.ap-northeast-2.localhost.localstack.cloud:4566/000000000000/opical-analysis-dlq-local \
  --attribute-names QueueArn --query Attributes.QueueArn --output text)
awslocal sqs create-queue --queue-name opical-analysis-local --attributes "{
  \"VisibilityTimeout\": \"480\",
  \"RedrivePolicy\": \"{\\\"deadLetterTargetArn\\\":\\\"${DLQ_ARN}\\\",\\\"maxReceiveCount\\\":\\\"3\\\"}\"}"
echo "localstack init done"
