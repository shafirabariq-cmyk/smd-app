"""The web API: reads the requests, calls storage and reports, answers in JSON."""

import datetime
from collections.abc import Iterator
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ledger import db, reports, storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Creates the tables when the server starts."""
    db.create_tables()
    yield


app = FastAPI(title="ledger", lifespan=lifespan)
# The origins of the web pages that may call this API from a browser.
CORS_ORIGINS = ["http://localhost:5500", "http://127.0.0.1:5500"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the request ends."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewTransaction(BaseModel):
    """The body the client sends to record a transaction."""

    date: datetime.date
    account: str
    description: str
    category: str
    amount: Decimal


class TransactionOut(NewTransaction):
    """A stored transaction, with the id the database gave it."""

    id: int


class AccountOut(BaseModel):
    name: str
    balance: Decimal


@app.get("/api/accounts")
def list_accounts(session: SessionDep) -> list[AccountOut]:
    totals = reports.balances(storage.load_transactions(session))
    return [AccountOut(name=name, balance=total) for name, total in totals.items()]


@app.get("/api/transactions")
def list_transactions(
    session: SessionDep, account: str | None = None, category: str | None = None
) -> list[TransactionOut]:
    return storage.load_transactions(session, account=account, category=category)


@app.get("/api/transactions/{transaction_id}")
def get_transaction(session: SessionDep, transaction_id: int) -> TransactionOut:
    transaction = storage.get_transaction(session, transaction_id)
    if transaction is None:
        raise HTTPException(
            status_code=404, detail=f"there is no transaction {transaction_id}"
        )
    return transaction


@app.post("/api/transactions", status_code=201)
def create_transaction(session: SessionDep, new: NewTransaction) -> TransactionOut:
    try:
        return storage.add_transaction(
            session,
            new.account,
            new.amount,
            new.category,
            new.description,
            new.date,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None


@app.delete("/api/transactions/{transaction_id}", status_code=204)
def delete_transaction(session: SessionDep, transaction_id: int) -> None:
    if not storage.delete_transaction(session, transaction_id):
        raise HTTPException(
            status_code=404, detail=f"there is no transaction {transaction_id}"
        )


@app.get("/api/reports/spending")
def spending(session: SessionDep) -> dict[str, Decimal]:
    return reports.spending_by_category(storage.load_transactions(session))


@app.get("/api/reports/months")
def months(session: SessionDep) -> dict[str, Decimal]:
    return reports.net_by_month(storage.load_transactions(session))
