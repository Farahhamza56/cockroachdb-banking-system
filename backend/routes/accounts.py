from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import pool

router = APIRouter(prefix="/accounts", tags=["accounts"])


class AccountCreate(BaseModel):
    owner_name: str = Field(min_length=1)
    initial_balance: Decimal = Field(default=Decimal("0"), ge=0)


def _to_dict(row):
    return {
        "id": str(row[0]),
        "owner_name": row[1],
        "balance": str(row[2]),
        "created_at": row[3].isoformat(),
    }


@router.post("", status_code=201)
def create_account(body: AccountCreate):
    with pool.connection() as conn:
        row = conn.execute(
            "INSERT INTO accounts (owner_name, balance) VALUES (%s, %s) "
            "RETURNING id, owner_name, balance, created_at",
            (body.owner_name, body.initial_balance),
        ).fetchone()
    return _to_dict(row)


@router.get("/{account_id}")
def get_account(account_id: UUID):
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT id, owner_name, balance, created_at FROM accounts WHERE id = %s",
            (account_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return _to_dict(row)


@router.get("/{account_id}/balance")
def get_balance(account_id: UUID):
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT balance FROM accounts WHERE id = %s", (account_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"account_id": str(account_id), "balance": str(row[0])}