# Backend (FastAPI + psycopg3)

Banking transfer REST API running on CockroachDB.

## Setup
1. Python 3.11, then from the `backend` folder:
   ```
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. In the project root create `.env` (see `.env.example`):
   ```
   DATABASE_URL=postgresql://root@localhost:26257/bank?sslmode=disable
   ```
3. Make sure CockroachDB is running and the tables from `database/schema.sql` exist in the `bank` database.

## Run
```
uvicorn main:app --reload
```
Swagger docs: http://127.0.0.1:8000/docs

## Endpoints
| Method | Path | Description |
|---|---|---|
| GET | `/health` | DB health check |
| POST | `/accounts` | Create account |
| GET | `/accounts/{id}` | View account |
| GET | `/accounts/{id}/balance` | View balance |
| POST | `/transfers` | Transfer money (optional `Idempotency-Key` header) |
| GET | `/transfers/{id}` | View transfer |

## Transfer notes
- Debit, credit and the transfer record run in one transaction.
- Both accounts are locked in a fixed order (smaller id first).
- Same `Idempotency-Key` + same body returns the saved result; same key + different body returns `409`.
- Errors: `400` insufficient funds / same account, `404` account not found, `422` invalid input.
- Retry and idempotency logic live in `services/retry.py` and `services/idempotency.py`.