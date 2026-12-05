"""SQLite ledger: products, Claude API spend, and on-chain payments received."""
from __future__ import annotations

import sqlite3
import time
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    base_price TEXT NOT NULL,
    pay_amount TEXT UNIQUE,          -- exact USDT amount buyers send (identifies the product)
    status TEXT NOT NULL,            -- pending_approval | approved | rejected
    qa_score INTEGER,
    path TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS api_costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    usd TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    tx_id TEXT PRIMARY KEY,
    sender TEXT NOT NULL,
    amount TEXT NOT NULL,
    product_id INTEGER REFERENCES products(id),
    delivered INTEGER NOT NULL DEFAULT 0,
    received_at_ms INTEGER NOT NULL
);
"""


class Ledger:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # ---- products -------------------------------------------------------
    def add_product(self, slug: str, title: str, base_price: Decimal, qa_score: int, path: str) -> int:
        cur = self.db.execute(
            "INSERT INTO products (slug, title, base_price, status, qa_score, path, created_at) "
            "VALUES (?, ?, ?, 'pending_approval', ?, ?, ?)",
            (slug, title, str(base_price), qa_score, path, int(time.time())),
        )
        pid = cur.lastrowid
        # Unique amount = base price + id/1000 USDT, so each payment maps to exactly one product.
        pay = (Decimal(base_price) + Decimal(pid % 1000) / 1000).quantize(Decimal("0.001"), ROUND_DOWN)
        self.db.execute("UPDATE products SET pay_amount=? WHERE id=?", (str(pay), pid))
        self.db.commit()
        return pid

    def set_status(self, product_id: int, status: str) -> None:
        if status not in ("approved", "rejected", "pending_approval"):
            raise ValueError(status)
        if self.db.execute("UPDATE products SET status=? WHERE id=?", (status, product_id)).rowcount == 0:
            raise KeyError(f"no product {product_id}")
        self.db.commit()

    def product(self, product_id: int) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()

    def products(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM products ORDER BY id").fetchall()

    def existing_titles(self) -> list[str]:
        return [r["title"] for r in self.db.execute("SELECT title FROM products")]

    # ---- costs ----------------------------------------------------------
    def add_cost(self, role: str, input_tokens: int, output_tokens: int, usd: float) -> None:
        self.db.execute(
            "INSERT INTO api_costs (role, input_tokens, output_tokens, usd, created_at) VALUES (?,?,?,?,?)",
            (role, input_tokens, output_tokens, f"{usd:.6f}", int(time.time())),
        )
        self.db.commit()

    def total_cost(self) -> Decimal:
        return sum((Decimal(r["usd"]) for r in self.db.execute("SELECT usd FROM api_costs")), Decimal(0))

    # ---- payments -------------------------------------------------------
    def record_payment(
        self, tx_id: str, sender: str, amount: Decimal, ts_ms: int
    ) -> tuple[bool, sqlite3.Row | None]:
        """Store a payment once. Returns (is_new, matched approved product or None)."""
        if self.db.execute("SELECT 1 FROM payments WHERE tx_id=?", (tx_id,)).fetchone():
            return False, None
        amount = Decimal(amount).quantize(Decimal("0.001"), ROUND_DOWN)
        prod = self.db.execute(
            "SELECT * FROM products WHERE pay_amount=? AND status='approved'", (str(amount),)
        ).fetchone()
        self.db.execute(
            "INSERT INTO payments (tx_id, sender, amount, product_id, received_at_ms) VALUES (?,?,?,?,?)",
            (tx_id, sender, str(amount), prod["id"] if prod else None, ts_ms),
        )
        self.db.commit()
        return True, prod

    def payments(self) -> list[sqlite3.Row]:
        return self.db.execute(
            "SELECT p.*, pr.title FROM payments p LEFT JOIN products pr ON pr.id=p.product_id "
            "ORDER BY received_at_ms"
        ).fetchall()

    def mark_delivered(self, tx_id: str) -> None:
        if self.db.execute("UPDATE payments SET delivered=1 WHERE tx_id=?", (tx_id,)).rowcount == 0:
            raise KeyError(tx_id)
        self.db.commit()

    def last_payment_ms(self) -> int:
        row = self.db.execute("SELECT MAX(received_at_ms) AS m FROM payments").fetchone()
        return int(row["m"] or 0)

    def total_revenue(self) -> Decimal:
        return sum((Decimal(r["amount"]) for r in self.db.execute("SELECT amount FROM payments")), Decimal(0))
