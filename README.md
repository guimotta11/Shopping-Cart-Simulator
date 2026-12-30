**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Serverless Shopping Cart on AWS

[![AWS lab validation](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Shopping-Cart-Simulator/actions/workflows/aws-lab.yml)

This lab extends the original HTML/CSS shopping cart with a personal cart stored in Amazon DynamoDB and an authenticated API. The AWS SAM template defines a private Amazon S3 origin, Amazon CloudFront, Amazon Cognito, API Gateway, AWS Lambda, DynamoDB and Amazon CloudWatch.

- Sign in through Cognito and manage quantities or remove products in a responsive browser interface.
- Persist each user's cart in DynamoDB. Lambda calculates prices and totals on the server in integer cents.
- Inspect API and Lambda logs and run repeatable integration tests with two isolated test users.

[Architecture, deployment, testing and cleanup guide](aws-lab/README.md)

## AWS test results

On December 29, 2026 (UTC), the full deployment in `us-east-2` passed all **24 automated integration checks** in `FrontendMode=cloudfront`. A separate browser test verified sign-in and cart persistence across sessions.

| Service | Observed result |
|---|---|
| CloudFront and private S3 | CloudFront served the site and `config.json` over HTTPS (HTTP 200). S3 held seven files and denied anonymous access (HTTP 403). |
| Cognito and API Gateway | Two test users signed in and kept independent carts. Missing and invalid tokens returned HTTP 401. Lambda rejected an ID token with HTTP 403. |
| DynamoDB | A consistent read confirmed two keyboards for the signed-in user. After removal, the user's cart contained no items. |
| CloudWatch | Across both tests, API Gateway logged 25 requests, including three CORS preflights, five expected 4xx responses and zero 5xx responses. All 20 Lambda invocations matched API request IDs, with zero errors and zero throttles. |

In the browser, I signed in with Cognito using the OAuth 2.0 authorization code flow with PKCE (S256) and changed the temporary password. Two mechanical keyboards totaled **R$ 1,300.00**. The quantity and total persisted after a reload and after signing out and back in. Removing the keyboards and reloading restored the empty cart and a zero total.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Automated checks](aws-lab/evidence/shopping-cart-cloudfront-evidence.json) · [Browser and CloudWatch results](aws-lab/evidence/shopping-cart-pr1-validation.json) · [Lab guide](aws-lab/README.md)

The December 22 run passed 22 checks with the local frontend while AWS account verification was pending. [Local-mode evidence](aws-lab/evidence/2026-12-22.json)

## Original project

The original [HTML cart](shopping-cart.html), [stylesheet](style.css) and product images are preserved. The new frontend in `aws-lab/frontend/` uses the same three products and their original images. The lab simulates a shopping cart without payments or actual orders.
