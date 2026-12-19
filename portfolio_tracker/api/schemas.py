from decimal import Decimal

from pydantic import BaseModel, Field

# Length and decimal limits match the database columns.


class NewPortfolio(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    strategy: str = Field(min_length=1, max_length=255)


class NewAsset(BaseModel):
    ticker: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=100)


class Deposit(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2)


class TradeOrder(BaseModel):
    ticker: str = Field(min_length=1, max_length=10)
    quantity: Decimal = Field(gt=0, decimal_places=4)
