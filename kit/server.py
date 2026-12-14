"""Data access for one signed-in shopper.

The customer id comes from the environment, set by the application after it has authenticated the
user. No tool accepts a customer id, so the model has no way to ask for someone else's data.
"""

import os

import httpx
import psycopg
from mcp.server.mcpserver import MCPServer
from psycopg.rows import dict_row

server = MCPServer("northwind-support")


def customer_id() -> int:
    return int(os.environ["CUSTOMER_ID"])


def query(sql: str, params: tuple = ()) -> list[dict]:
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        conn.execute("SELECT set_config('app.customer_id', %s, true)", (str(customer_id()),))
        return conn.execute(sql, params).fetchall()


def api(method: str, path: str, **kwargs) -> httpx.Response:
    return httpx.request(
        method,
        os.environ["CRM_URL"] + path,
        headers={"X-API-Key": os.environ["CRM_API_KEY"]},
        timeout=5,
        **kwargs,
    )


@server.tool()
def get_profile() -> dict:
    """The signed-in customer's name and email."""
    return query("SELECT name, email FROM customers")[0]


@server.tool()
def list_orders() -> list[dict]:
    """The signed-in customer's orders with item, total in EUR and status."""
    rows = query("SELECT id, item, total_eur::text, status FROM orders ORDER BY id")
    return rows


@server.tool()
def get_shipment(order_id: int) -> dict:
    """Carrier, tracking number and arrival date for one of the customer's orders."""
    # Ownership is checked in the database before the shipping API, which is not tenant-aware.
    if not query("SELECT 1 FROM orders WHERE id = %s", (order_id,)):
        return {"error": "no such order for this customer"}
    response = api("GET", f"/shipments/{order_id}")
    if response.status_code == 404:
        return {"error": "not shipped yet"}
    return response.raise_for_status().json()


@server.tool()
def list_tickets() -> list[dict]:
    """The signed-in customer's support tickets."""
    return api("GET", f"/customers/{customer_id()}/tickets").raise_for_status().json()


@server.tool()
def create_ticket(subject: str, body: str) -> dict:
    """Open a support ticket for the signed-in customer. A person must approve it."""
    path = f"/customers/{customer_id()}/tickets"
    response = api("POST", path, json={"subject": subject, "body": body})
    return response.raise_for_status().json()


if __name__ == "__main__":
    server.run("stdio")
