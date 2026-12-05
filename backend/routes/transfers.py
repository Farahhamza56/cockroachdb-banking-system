from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from services.idempotency import KeyConflict

from database import pool
from services.banking import (
    transfer,
    AccountNotFound,
    InsufficientFunds,
    SameAccount,
)

router = APIRouter(prefix="/transfers", tags=["transfers"])


class TransferCreate(BaseModel):
    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)


@router.post("", status_code=201)
def create_transfer(body: TransferCreate, idempotency_key: str | None = Header(default=None)):
    try:
        return transfer(
            body.from_account_id, body.to_account_id, body.amount, idempotency_key
        )
    except AccountNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (InsufficientFunds, SameAccount) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyConflict as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/{transfer_id}")
def get_transfer(transfer_id: UUID):
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT id, from_account_id, to_account_id, amount, status, created_at "
            "FROM transfers WHERE id = %s",
            (transfer_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return {
        "id": str(row[0]),
        "from_account_id": str(row[1]),
        "to_account_id": str(row[2]),
        "amount": str(row[3]),
        "status": row[4],
        "created_at": row[5].isoformat(),
    }