"""Query plan inspection utilities (SQLite EXPLAIN QUERY PLAN & PostgreSQL EXPLAIN ANALYZE)."""
from django.db import connection


def get_query_plan(sql: str, params: tuple = ()) -> dict:
    """
    Execute EXPLAIN QUERY PLAN on SQLite (or EXPLAIN ANALYZE on PostgreSQL)
    and return the raw SQL plus plan rows.
    """
    vendor = connection.vendor
    plan_rows = []

    with connection.cursor() as cursor:
        if vendor == "sqlite":
            cursor.execute(f"EXPLAIN QUERY PLAN {sql}", params)
            columns = [col[0] for col in cursor.description] if cursor.description else []
            for row in cursor.fetchall():
                plan_rows.append(dict(zip(columns, row)) if columns else {"detail": str(row)})
        elif vendor == "postgresql":
            cursor.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {sql}", params)
            for row in cursor.fetchall():
                plan_rows.append({"QUERY PLAN": row[0]})
        else:
            cursor.execute(f"EXPLAIN {sql}", params)
            for row in cursor.fetchall():
                plan_rows.append({"plan": str(row)})

    return {
        "vendor": vendor,
        "sql": sql,
        "params": list(params),
        "plan": plan_rows,
    }


def get_sample_index_plans() -> list[dict]:
    """Run EXPLAIN QUERY PLAN on key indexed queries to verify index usage."""
    queries = [
        {
            "label": "Product lookup by indexed SKU",
            "sql": "SELECT id, name, price FROM inventory_product WHERE sku = %s",
            "params": ("SKU-000100",),
        },
        {
            "label": "Product filter by composite index (category_id, is_active)",
            "sql": "SELECT id, sku, name FROM inventory_product WHERE category_id = %s AND is_active = %s",
            "params": (1, 1),
        },
        {
            "label": "Order filter by composite index (status, created_at)",
            "sql": "SELECT id, order_number, total_amount FROM orders_order WHERE status = %s ORDER BY created_at DESC LIMIT 25",
            "params": ("delivered",),
        },
        {
            "label": "Customer lookup by indexed email",
            "sql": "SELECT id, first_name, last_name FROM customers_customer WHERE email = %s",
            "params": ("customer1@example.com",),
        },
    ]

    results = []
    for item in queries:
        plan = get_query_plan(item["sql"], item["params"])
        plan["label"] = item["label"]
        results.append(plan)
    return results
