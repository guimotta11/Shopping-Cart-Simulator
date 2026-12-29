**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# AWS serverless shopping cart lab

```mermaid
flowchart LR
    Browser["Browser"] --> CF["CloudFront"]
    CF -->|OAC| S3["Private S3"]
    Browser -->|OAuth 2.0 + PKCE| Cognito["Cognito"]
    Browser -->|Access token| API["API Gateway"]
    API --> Lambda["Lambda (Python)"]
    Lambda --> DB["DynamoDB"]
    API --> Logs["CloudWatch"]
    Lambda --> Logs
```

CloudFront delivers the responsive website from a private S3 bucket through origin access control (OAC). The Cognito public client uses the OAuth authorization code flow with PKCE, with administrator-created users and 15-minute access tokens. API Gateway validates the JWT, and Lambda accepts access tokens and uses the authenticated subject as the cart's partition key. All cart writes address a specific product, and the server calculates totals in integer cents. The Lambda role is restricted to the cart table and its log group. API and function logs expire after seven days. [CloudFront OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) · [JWT authorizers](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

| Method | Route | Operation |
|---|---|---|
| GET | `/cart` | Read catalog, current items and total |
| PUT | `/cart/{productId}` | Set a quantity from 1 to 99 |
| DELETE | `/cart/{productId}` | Remove an item |

The catalog contains `keyboard`, `chair` and `headset`. The three routes require a valid Cognito access token. Duplicate PUT or DELETE requests for the same product are idempotent. The service uses strongly consistent reads after writes.

## Prerequisites

- AWS CLI v2, AWS SAM CLI and Python 3.10+ with boto3. Run `python -m pip install boto3`.
- AWS lab account with permission to deploy the resources, including IAM roles, CloudFront, Cognito, S3, API Gateway, Lambda, DynamoDB and CloudWatch.
- An authenticated AWS CLI session. Use the same Region and profile in all commands. Add `--profile PROFILE_NAME` to SAM, AWS CLI and Python runner commands if needed.

The examples run from `aws-lab/` in `us-east-2`. Use a lowercase stack name for the Cognito domain.

## Validate and deploy

```sh
python -m unittest discover -s tests -v
sam validate --lint --region us-east-2
sam deploy --guided --stack-name shopping-cart-lab --region us-east-2 --capabilities CAPABILITY_IAM
python publish_frontend.py --stack-name shopping-cart-lab --region us-east-2
aws cloudformation describe-stacks --stack-name shopping-cart-lab --region us-east-2 --query "Stacks[0].Outputs" --output table
```

The deployment defaults to `FrontendMode=cloudfront`. The publish script stages the frontend and original images under `.site/`, uploads them to the private S3 bucket, creates a public configuration file containing public endpoint and app-client identifiers, and invalidates the CloudFront cache. It reads credentials through the AWS CLI without printing or storing them.

If AWS refuses CloudFront provisioning because the account requires verification, contact AWS Support. The optional local mode still creates the private bucket, Cognito, API Gateway, Lambda, DynamoDB and CloudWatch and registers `http://localhost:8000/` as the callback URL. Deploy this mode under a separate stack name.

```sh
sam deploy --guided --stack-name shopping-cart-local-lab --region us-east-2 --capabilities CAPABILITY_IAM --parameter-overrides FrontendMode=local
python publish_frontend.py --stack-name shopping-cart-local-lab --region us-east-2
python -m http.server 8000 --bind 127.0.0.1 --directory .site
```

## Test the deployed lab

```sh
python cloud_test.py --stack-name shopping-cart-lab --region us-east-2
```

Use the local stack name when testing local mode. The runner verifies S3 public access blocks, deployed files, anonymous access denial, CloudFront delivery when enabled, CORS, rejected unauthenticated requests, Cognito authentication, access-token enforcement, user isolation, persistence, server-side prices, input validation and item removal. It creates two random test users with generated passwords and deletes their data and accounts afterwards. It waits for API Gateway and Lambda log correlation and metrics and writes a sanitized `test-evidence.json`.

For a manual browser test, create a demo user in the Cognito user pool using the AWS Console with a temporary password. Sign in at the `SiteUrl` stack output, complete the password-change challenge, add a product, refresh to verify persistence, remove the product and sign out. Delete the demo user and its cart items when finished.

## AWS validation

On December 29, 2026 (UTC), the full deployment in `us-east-2` passed all **24 automated integration checks** in `FrontendMode=cloudfront`. A separate browser test verified sign-in and cart persistence across sessions.

| Service | Observed result |
|---|---|
| CloudFront and private S3 | CloudFront served the site and `config.json` over HTTPS (HTTP 200). S3 held seven files and denied anonymous access (HTTP 403). |
| Cognito and API Gateway | Two test users signed in and kept independent carts. Missing and invalid tokens returned HTTP 401. Lambda rejected an ID token with HTTP 403. |
| DynamoDB | A consistent read confirmed two keyboards for the signed-in user. After removal, the user's cart contained no items. |
| CloudWatch | Across both tests, API Gateway logged 25 requests, including three CORS preflights, five expected 4xx responses and zero 5xx responses. All 20 Lambda invocations matched API request IDs, with zero errors and zero throttles. |

In the browser, I signed in with Cognito using the OAuth 2.0 authorization code flow with PKCE (S256) and changed the temporary password. Two mechanical keyboards totaled **R$ 1,300.00**. The quantity and total persisted after a reload and after signing out and back in. Removing the keyboards and reloading restored the empty cart and a zero total.

The automated run matched all 15 tracked API request IDs and all 13 Lambda request IDs in CloudWatch. The combined totals above include the browser test. After validation, I removed the test users and cart data. CloudFormation confirmed deletion of the stack and all 18 resources, including the distribution and private S3 bucket. I also verified deletion of the deployment bucket.

[PR #1](https://github.com/guimotta11/Shopping-Cart-Simulator/pull/1) · [Automated checks](evidence/shopping-cart-cloudfront-evidence.json) · [Browser and CloudWatch results](evidence/shopping-cart-pr1-validation.json) · [Repository README](../README.md)

The December 22 run passed 22 checks with the local frontend while AWS account verification was pending. [Local-mode evidence](evidence/2026-12-22.json)

## Remove resources

Obtain the `FrontendBucket` output from the stack. Stop the local HTTP server if used. Empty the deployed bucket before deleting the stack:

```sh
aws s3 rm s3://FRONTEND_BUCKET --recursive --region us-east-2
sam delete --stack-name shopping-cart-lab --region us-east-2
```

Replace `FRONTEND_BUCKET` with the exact stack output and use the deployed stack name. Wait for CloudFormation deletion to complete. Remove any dedicated packaging bucket created for this lab after all lab stacks are deleted. CloudFront, if present, can take several minutes to delete. The stack contains no retained resources by design.
