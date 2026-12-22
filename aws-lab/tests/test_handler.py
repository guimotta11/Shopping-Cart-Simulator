import json
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from handler import handle


class MemoryTable:
    def __init__(self):
        self.rows = {}

    def query(self, **kwargs):
        user_id = kwargs["KeyConditionExpression"].get_expression()["values"][1]
        return {"Items": [row for key, row in self.rows.items() if key[0] == user_id]}

    def put_item(self, Item):
        self.rows[(Item["userId"], Item["productId"])] = Item

    def delete_item(self, Key):
        self.rows.pop((Key["userId"], Key["productId"]), None)


def event(route, user="alice", product=None, body=None, token="access"):
    return {
        "routeKey": route,
        "requestContext": {"requestId": "test", "authorizer": {"jwt": {"claims": {"sub": user, "token_use": token}}}},
        "pathParameters": {"productId": product},
        "body": json.dumps(body),
    }


class CartTests(unittest.TestCase):
    def setUp(self):
        self.table = MemoryTable()

    def call(self, route, **kwargs):
        result = handle(event(route, **kwargs), self.table)
        return result["statusCode"], json.loads(result["body"])

    def test_persistence_and_isolation(self):
        status, body = self.call("PUT /cart/{productId}", product="keyboard", body={"quantity": 2, "priceCents": 1})
        self.assertEqual((status, body["totalCents"]), (200, 130000))
        self.assertEqual(self.call("GET /cart")[1]["items"][0]["quantity"], 2)
        self.assertEqual(self.call("GET /cart", user="bob")[1]["items"], [])
        self.assertEqual(self.call("PUT /cart/{productId}", product="keyboard", body={"quantity": 1})[1]["totalCents"], 65000)
        self.assertEqual(self.call("DELETE /cart/{productId}", product="keyboard")[1]["totalCents"], 0)
        self.assertEqual(self.call("DELETE /cart/{productId}", product="keyboard")[0], 200)

    def test_validation(self):
        for value in (0, 100, True, "2", 1.5, None):
            with self.subTest(value=value):
                self.assertEqual(self.call("PUT /cart/{productId}", product="chair", body={"quantity": value})[0], 400)
        self.assertEqual(self.call("PUT /cart/{productId}", product="missing", body={"quantity": 1})[0], 404)
        self.assertEqual(self.call("GET /cart", token="id")[0], 403)
        self.assertEqual(self.call("GET /cart", user=None)[0], 403)
        self.assertEqual(self.table.rows, {})


if __name__ == "__main__":
    unittest.main()
