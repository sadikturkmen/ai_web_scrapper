from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Product(BaseModel):
    name: str = Field(..., description="The name or title of the product")
    price: Optional[Decimal] = Field(None, description="Price of the product")
    currency: Optional[str] = Field(
        None, description="Currency code (e.g., USD, TRY)"
    )
    stock_status: Optional[str] = Field(
        None, description="Stock availability status"
    )
    url: HttpUrl = Field(..., description="URL of the product page")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Sample Product",
                "price": 199.99,
                "currency": "TRY",
                "stock_status": "In Stock",
                "url": "https://example.com/product/123",
            }
        }
    )
