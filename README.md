**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Serverless Shopping Cart on AWS

This lab extends the original HTML/CSS shopping cart with a personal cart stored in Amazon DynamoDB and an authenticated API. The AWS SAM template defines a private Amazon S3 origin, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB and Amazon CloudWatch.

- Sign in through Cognito and manage quantities or remove products in a responsive browser interface.
- Persist each user's cart in DynamoDB. Lambda calculates prices and totals on the server in integer cents.
- Inspect API and Lambda logs and run repeatable integration tests with two isolated test users.

[Architecture, deployment, testing and cleanup guide](aws-lab/README.md)

## AWS test results

On 2026-12-22 (UTC), the AWS SAM template passed validation and the integration runner passed all 22 checks in `us-east-2`.

| Observed result | Value |
|---|---:|
| Frontend files uploaded to private S3 | 7 |
| Anonymous S3 request | HTTP 403 |
| Authenticated Cognito test users | 2 |
| API Gateway requests | 16 |
| API Gateway 4xx (intentional rejection tests) | 5 |
| API Gateway 5xx | 0 |
| Lambda invocations | 13 |
| Lambda errors / throttles | 0 / 0 |
| API Gateway ↔ Lambda request IDs matched | 13/13 |
| API request IDs matched with API logs | 15/15 |

The tests confirmed DynamoDB persistence, isolation between users, input validation and server-side price calculation. The CloudFront distribution creation returned HTTP 403 because AWS requires account verification. The six remaining services were deployed and tested using the local frontend mode, including the private S3 origin. CloudFront delivery and browser-based OAuth sign-in remain pending.

[Sanitized integration evidence](aws-lab/evidence/2026-12-22.json) · [Lab guide](aws-lab/README.md)

## Original project

The original [HTML cart](shopping-cart.html), [stylesheet](style.css) and product images are preserved. The new frontend in `aws-lab/frontend/` uses the same three products and their original images. The lab simulates a shopping cart without payments or actual orders.
