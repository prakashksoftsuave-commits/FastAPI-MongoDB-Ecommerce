from pydantic import BaseModel
from typing import Optional, Dict

# --- Users ---
class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: Optional[str] = "user"

class UserLogin(BaseModel):
    email: str
    password: str

# --- Categories ---
class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CategoryRead(CategoryCreate):
    id: str

# --- Products ---
class ProductCreate(BaseModel):
    name: str
    price: float
    description: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = None   # this will be converted to ObjectId when storing
    stock: Optional[int] = 0

class ProductRead(ProductCreate):
    id: str

# --- Cart ---
class CartUpdate(BaseModel):
    product_id: str
    qty: int

# --- Wishlist ---
class WishlistItem(BaseModel):
    product_id: str
