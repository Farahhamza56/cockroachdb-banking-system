from decimal import Decimal
from uuid import UUID

from database import pool

from services.retry import run_with_retry
from services.idempotency import make_hash, check_key, save_response


class AccountNotFound(Exception):
    pass


class InsufficientFunds(Exception):
    pass


class SameAccount(Exception):
    pass


def execute_transfer(conn, from_id: UUID, to_id: UUID, amount: Decimal) -> dict:
    """Runs inside a transaction that the caller opened."""
    if from_id == to_id:
        raise SameAccount("Cannot transfer to the same account")

    # lock both accounts, always in the same order (smaller id first)
    rows = conn.execute(
        "SELECT id, balance FROM accounts WHERE id IN (%s, %s) ORDER BY id FOR UPDATE",
        (from_id, to_id),
    ).fetchall()
    balances = {r[0]: r[1] for r in rows}

    if from_id not in balances or to_id not in balances:
        raise AccountNotFound("One or both accounts do not exist")
    if balances[from_id] < amount:
        raise InsufficientFunds("Insufficient funds")

    conn.execute(
        "UPDATE accounts SET balance = balance - %s WHERE id = %s", (amount, from_id)
    )
    conn.execute(
        "UPDATE accounts SET balance = balance + %s WHERE id = %s", (amount, to_id)
    )
    row = conn.execute(
        "INSERT INTO transfers (from_account_id, to_account_id, amount) "
        "VALUES (%s, %s, %s) RETURNING id, status, created_at",
        (from_id, to_id, amount),
    ).fetchone()

    return {
        "id": str(row[0]),
        "from_account_id": str(from_id),
        "to_account_id": str(to_id),
        "amount": str(amount),
        "status": row[1],
        "created_at": row[2].isoformat(),
    }


def transfer(from_id: UUID, to_id: UUID, amount: Decimal, idempotency_key: str | None = None) -> dict:
    request_hash = make_hash(
        {"from": str(from_id), "to": str(to_id), "amount": f"{amount:.2f}"}
    )

    def attempt():
        with pool.connection() as conn:
            with conn.transaction():
                if idempotency_key:
                    saved = check_key(conn, idempotency_key, request_hash)
                    if saved is not None:
                        return saved
                result = execute_transfer(conn, from_id, to_id, amount)
                if idempotency_key:
                    save_response(conn, idempotency_key, request_hash, result)
                return result

    return run_with_retry(attempt)