from contextlib import asynccontextmanager
from fastapi import FastAPI
from database import open_pool, close_pool, pool
from routes import accounts, transfers


@asynccontextmanager
async def lifespan(app: FastAPI):
    open_pool()
    yield
    close_pool()


app = FastAPI(title="Banking API", lifespan=lifespan)
app.include_router(accounts.router)
app.include_router(transfers.router)


@app.get("/health")
def health():
    with pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}