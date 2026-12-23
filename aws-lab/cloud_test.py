"""Run isolated integration tests and collect CloudWatch evidence from a deployed lab."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import secrets
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import uuid

from aws_session import lab_session, stack_outputs


def http(method, url, headers=None, body=None):
    request = Request(url, method=method, headers=headers or {},
                      data=json.dumps(body).encode() if body is not None else None)
    try:
        with urlopen(request, timeout=30) as result:
            return result.status, result.headers, result.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def create_test_user(client, pool, app_client, username):
    client.admin_create_user(UserPoolId=pool, Username=username, MessageAction="SUPPRESS")
    password = "Aa1!" + secrets.token_urlsafe(24)
    client.admin_set_user_password(UserPoolId=pool, Username=username, Password=password, Permanent=True)
    result = client.initiate_auth(
        ClientId=app_client, AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": username, "PASSWORD": password},
    )
    attributes = client.admin_get_user(UserPoolId=pool, Username=username)["UserAttributes"]
    return result["AuthenticationResult"], next(item["Value"] for item in attributes if item["Name"] == "sub")


def log_records(logs, group, start_ms):
    for page in logs.get_paginator("filter_log_events").paginate(logGroupName=group, startTime=start_ms):
        for event in page["events"]:
            message = event["message"]
            if "{" in message:
                try:
                    yield json.loads(message[message.index("{"):])
                except ValueError:
                    continue


def metric_sum(cloudwatch, namespace, metric, dimension, start, end):
    points = cloudwatch.get_metric_statistics(
        Namespace=namespace, MetricName=metric, Dimensions=[dimension],
        StartTime=start, EndTime=end, Period=60, Statistics=["Sum"],
    )["Datapoints"]
    return int(sum(point["Sum"] for point in points)) if points else None


def collect_telemetry(session, outputs, start, expected, api_requests):
    logs = session.client("logs")
    cloudwatch = session.client("cloudwatch")
    api_dimension = {"Name": "ApiId", "Value": outputs["ApiId"]}
    function_dimension = {"Name": "FunctionName", "Value": outputs["FunctionName"]}
    start_ms = int(start.timestamp() * 1000)
    metric_start = start.replace(second=0, microsecond=0)
    deadline = time.monotonic() + 300
    while True:
        api_logs = {item.get("requestId") for item in log_records(logs, outputs["ApiLogGroup"], start_ms)}
        function_logs = {item.get("requestId") for item in log_records(logs, outputs["FunctionLogGroup"], start_ms)
                         if item.get("event") == "cart_request"}
        end = datetime.now(timezone.utc) + timedelta(minutes=1)
        metrics = {
            "api_request_count": metric_sum(cloudwatch, "AWS/ApiGateway", "Count", api_dimension, metric_start, end),
            "api_4xx": metric_sum(cloudwatch, "AWS/ApiGateway", "4xx", api_dimension, metric_start, end),
            "api_5xx": metric_sum(cloudwatch, "AWS/ApiGateway", "5xx", api_dimension, metric_start, end),
            "lambda_invocations": metric_sum(cloudwatch, "AWS/Lambda", "Invocations", function_dimension, metric_start, end),
            "lambda_errors": metric_sum(cloudwatch, "AWS/Lambda", "Errors", function_dimension, metric_start, end),
            "lambda_throttles": metric_sum(cloudwatch, "AWS/Lambda", "Throttles", function_dimension, metric_start, end),
        }
        matched = expected & api_logs & function_logs
        telemetry = {"expected_lambda_requests": len(expected), "matched_request_ids": len(matched),
                     "expected_api_requests": len(api_requests), "matched_api_request_ids": len(api_requests & api_logs),
                     "metrics": metrics}
        if (matched == expected and api_requests <= api_logs
                and (metrics["lambda_invocations"] or 0) >= len(expected)
                and (metrics["api_request_count"] or 0) >= len(api_requests)
                and metrics["lambda_errors"] == 0
                and metrics["api_5xx"] == 0):
            return telemetry
        if time.monotonic() >= deadline:
            return telemetry
        time.sleep(15)


def run_tests(session, outputs, region):
    start = datetime.now(timezone.utc)
    results = []
    expected_lambda = set()
    api_requests = set()
    s3 = session.client("s3")
    bucket = outputs["FrontendBucket"]
    pool = outputs["UserPoolId"]
    auth = session.client("cognito-idp")
    table = session.resource("dynamodb").Table(outputs["TableName"])
    users = []
    identities = []

    def check(label, condition, detail=None):
        require(condition, f"FAILED: {label}")
        results.append({"check": label, "result": "passed", "detail": detail})
        print(f"PASS {label}", flush=True)

    def call(label, method="GET", path="/cart", token=None, body=None, expected=200,
             invokes=True, validate=lambda payload: True):
        headers = {}
        if token:
            headers["Authorization"] = "Bearer " + token
        if body is not None:
            headers["Content-Type"] = "application/json"
        status, response_headers, data = http(method, outputs["ApiUrl"] + path, headers, body)
        request_id = response_headers.get("apigw-requestid") or response_headers.get("x-amzn-requestid")
        require(request_id, "API Gateway did not return an identifiable request")
        api_requests.add(request_id)
        if invokes:
            expected_lambda.add(request_id)
        payload = json.loads(data)
        check(label, status == expected and validate(payload), status)
        return payload

    try:
        config = s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
        check("S3 blocks public access", all(config.values()))
        expected_assets = ["index.html", "app.js", "style.css", "config.json",
                           "images/teclado-mecanico.jpg", "images/cadeira-gamer.jpg", "images/headset.jpg"]
        check("Seven frontend assets in private S3",
              all(s3.head_object(Bucket=bucket, Key=key)["ContentLength"] > 0 for key in expected_assets), 7)
        status, _, _ = http("GET", f"https://{bucket}.s3.{region}.amazonaws.com/index.html")
        check("Anonymous direct S3 access denied", status == 403, status)
        mode = "cloudfront" if "DistributionId" in outputs else "local"
        if mode == "cloudfront":
            status, _, body = http("GET", outputs["SiteUrl"])
            check("CloudFront serves frontend over HTTPS", status == 200 and b"Serverless shopping cart" in body, status)
            status, _, body = http("GET", outputs["SiteUrl"] + "config.json")
            check("CloudFront serves the deployed configuration",
                  status == 200 and json.loads(body)["apiUrl"] == outputs["ApiUrl"], status)
        parsed = urlsplit(outputs["SiteUrl"])
        origin = f"{parsed.scheme}://{parsed.netloc}"
        status, headers, _ = http("OPTIONS", outputs["ApiUrl"] + "/cart/keyboard", {
            "Origin": origin, "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "authorization,content-type",
        })
        check("Browser CORS preflight", status in (200, 204) and headers.get("Access-Control-Allow-Origin") == origin, status)
        call("Unauthenticated request rejected", expected=401, invokes=False)
        call("Invalid token rejected", token="invalid", expected=401, invokes=False)

        for _ in range(2):
            username = "lab-" + uuid.uuid4().hex[:12]
            users.append(username)
            credentials, user_id = create_test_user(auth, pool, outputs["ClientId"], username)
            identities.append(user_id)
            if len(identities) == 1:
                user_a = credentials
            else:
                user_b = credentials
        check("Two Cognito users authenticated", identities[0] != identities[1])
        a, b = user_a["AccessToken"], user_b["AccessToken"]
        call("ID token rejected by Lambda", token=user_a["IdToken"], expected=403)
        call("New cart is empty", token=a, validate=lambda p: p["items"] == [] and p["totalCents"] == 0)
        call("Add two keyboards at server-side price", "PUT", "/cart/keyboard", a,
             {"quantity": 2, "priceCents": 1}, validate=lambda p: p["totalCents"] == 130000)
        call("Read persisted cart", token=a, validate=lambda p: p["items"][0]["quantity"] == 2)
        row = table.get_item(Key={"userId": identities[0], "productId": "keyboard"}, ConsistentRead=True)["Item"]
        check("DynamoDB stores user-scoped quantity", row["quantity"] == 2)
        call("Invalid quantity rejected", "PUT", "/cart/keyboard", a, {"quantity": 0}, 400)
        call("Unknown product rejected", "PUT", "/cart/missing", a, {"quantity": 1}, 404)
        call("Second user sees an empty cart", token=b, validate=lambda p: p["items"] == [])
        call("Second user stores an independent cart", "PUT", "/cart/chair", b, {"quantity": 1},
             validate=lambda p: p["totalCents"] == 50000)
        call("First cart unchanged by second user and invalid writes", token=a,
             validate=lambda p: p["totalCents"] == 130000)
        call("Update quantity", "PUT", "/cart/keyboard", a, {"quantity": 1},
             validate=lambda p: p["totalCents"] == 65000)
        call("Remove item", "DELETE", "/cart/keyboard", a, validate=lambda p: p["items"] == [])
        call("Other user's cart remains intact", token=b, validate=lambda p: p["totalCents"] == 50000)
        call("Remove second user's item", "DELETE", "/cart/chair", b, validate=lambda p: p["items"] == [])
    finally:
        for user_id in identities:
            for product_id in ("keyboard", "chair", "headset"):
                table.delete_item(Key={"userId": user_id, "productId": product_id})
        for username in users:
            auth.admin_delete_user(UserPoolId=pool, Username=username)
    check("Temporary test users and cart data removed", len(users) == 2)
    print("Waiting for CloudWatch logs and metrics…", flush=True)
    telemetry = collect_telemetry(session, outputs, start, expected_lambda, api_requests)
    return {"date_utc": start.isoformat(), "region": region, "frontend_mode": mode,
            "checks": results, "cloudwatch": telemetry}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack-name", required=True)
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--profile")
    parser.add_argument("--output", default="test-evidence.json")
    args = parser.parse_args()
    session = lab_session(args.region, args.profile)
    outputs = stack_outputs(session, args.stack_name)
    evidence = run_tests(session, outputs, args.region)
    Path(args.output).write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    cw = evidence["cloudwatch"]
    require(cw["matched_request_ids"] == cw["expected_lambda_requests"], "CloudWatch Lambda correlation incomplete")
    require(cw["matched_api_request_ids"] == cw["expected_api_requests"], "CloudWatch API correlation incomplete")
    require((cw["metrics"]["lambda_invocations"] or 0) >= cw["expected_lambda_requests"]
            and (cw["metrics"]["api_request_count"] or 0) >= cw["expected_api_requests"],
            "CloudWatch invocation or request metrics incomplete")
    require(cw["metrics"]["lambda_errors"] == 0 and cw["metrics"]["api_5xx"] == 0,
            "Expected zero Lambda errors and API 5xx")


if __name__ == "__main__":
    main()
