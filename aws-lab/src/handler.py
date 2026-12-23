"""User-scoped shopping cart API. Prices are stored in integer cents."""

import json
import logging
import os

import boto3
from boto3.dynamodb.conditions import Key

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

CATALOG = {
    "keyboard": {"name": "Mechanical keyboard", "priceCents": 65000},
    "chair": {"name": "Gaming chair", "priceCents": 50000},
    "headset": {"name": "Headset", "priceCents": 35000},
}


def cart_snapshot(table, user_id):
    rows = table.query(
        KeyConditionExpression=Key("userId").eq(user_id),
        ConsistentRead=True,
    )["Items"]
    items = []
    for row in rows:
        product_id = row["productId"]
        quantity = int(row["quantity"])
        product = CATALOG[product_id]
        items.append({
            "productId": product_id,
            "name": product["name"],
            "quantity": quantity,
            "unitPriceCents": product["priceCents"],
            "totalCents": quantity * product["priceCents"],
        })
    return {
        "catalog": [
            {"productId": product_id, **product}
            for product_id, product in CATALOG.items()
        ],
        "items": items,
        "totalCents": sum(item["totalCents"] for item in items),
        "currency": "BRL",
    }


def response(status, body, request_id, route):
    logger.info(json.dumps({
        "event": "cart_request",
        "requestId": request_id,
        "route": route,
        "status": status,
    }))
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(body),
    }


def handle(event, table):
    context = event.get("requestContext", {})
    claims = context.get("authorizer", {}).get("jwt", {}).get("claims", {})
    route = event.get("routeKey", "")
    request_id = context.get("requestId", "")
    user_id = claims.get("sub")
    if not user_id or claims.get("token_use") != "access":
        return response(403, {"error": "Access token required"}, request_id, route)

    if route == "GET /cart":
        return response(200, cart_snapshot(table, user_id), request_id, route)

    product_id = (event.get("pathParameters") or {}).get("productId")
    if product_id not in CATALOG:
        return response(404, {"error": "Unknown product"}, request_id, route)
    key = {"userId": user_id, "productId": product_id}
    if route == "PUT /cart/{productId}":
        try:
            payload = json.loads(event.get("body") or "")
            quantity = payload.get("quantity") if isinstance(payload, dict) else None
            if type(quantity) is not int or not 1 <= quantity <= 99:
                raise ValueError("Invalid quantity")
        except (ValueError, TypeError):
            return response(400, {"error": "Quantity must be an integer from 1 to 99"}, request_id, route)
        table.put_item(Item={**key, "quantity": quantity})
    elif route == "DELETE /cart/{productId}":
        table.delete_item(Key=key)
    else:
        return response(404, {"error": "Unknown route"}, request_id, route)
    return response(200, cart_snapshot(table, user_id), request_id, route)


def lambda_handler(event, context):
    table = boto3.resource("dynamodb").Table(os.environ["CART_TABLE"])
    return handle(event, table)
