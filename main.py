from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, Form
from fastapi.staticfiles import StaticFiles
import os, uuid, shutil
from bson import ObjectId

# DB + CRUD modules
from database import create_indexes, products_collection
from database import users_collection
import crud
import categories as cat_crud
import cart_db as cart_crud
import wishlist as wishlist_crud
import orders

from schemas import UserCreate, UserLogin, ProductCreate, CategoryCreate, CartUpdate, WishlistItem
from utils import hash_password
from auth import authenticate_user, create_token, get_current_user, admin_required

app = FastAPI(title="FastAPI + MongoDB Ecommerce")

# Images folder & static serving
if not os.path.exists("images"):
    os.makedirs("images")
app.mount("/images", StaticFiles(directory="images"), name="images")

# Create indexes on startup
@app.on_event("startup")
async def startup_event():
    await create_indexes()

# ----------------- USER -----------------
@app.post("/signup")
async def signup(user: UserCreate):
    exists = await users_collection.find_one({"email": user.email})
    if exists:
        raise HTTPException(status_code=400, detail="User already exists")
    hashed = hash_password(user.password)
    new_user = {"name": user.name, "email": user.email, "password": hashed, "role": user.role or "user"}
    await users_collection.insert_one(new_user)
    return {"message": "User created successfully"}

@app.post("/login")
async def login(data: UserLogin):
    user = await authenticate_user(data.email, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token({"email": user["email"]})
    return {"access_token": token, "token_type": "bearer"}

# ----------------- CATEGORIES -----------------
@app.post("/categories/", dependencies=[Depends(admin_required)])
async def create_category_api(data: CategoryCreate):
    return await cat_crud.create_category(data.dict())

@app.get("/categories/")
async def list_categories_api():
    return await cat_crud.list_categories()

# ----------------- PRODUCTS -----------------
@app.post("/products/")
async def create_product_api(
    name: str = Form(...),
    price: float = Form(...),
    description: str = Form(None),
    image: UploadFile = File(None),
    category: str = Form(None),
    stock: int = Form(0),
    user=Depends(admin_required)
):
    # Validate fields via Pydantic
    try:
        product_data = ProductCreate(name=name, price=price, description=description, image_url=None, category=category, stock=stock)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Image handling
    image_url = None
    if image:
        ext = image.filename.split(".")[-1].lower()
        if ext not in ["jpg", "jpeg", "png", "webp"]:
            raise HTTPException(status_code=400, detail="Invalid image format")
        filename = f"{uuid.uuid4()}.{ext}"
        path = f"images/{filename}"
        with open(path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        image_url = f"http://localhost:8000/images/{filename}"

    db_data = product_data.dict()
    db_data["image_url"] = image_url
    # Convert category string to ObjectId if provided
    if db_data.get("category"):
        try:
            db_data["category"] = ObjectId(db_data["category"])
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid category id")

    # Ensure stock is int
    db_data["stock"] = int(db_data.get("stock", 0))

    # Insert
    result = await products_collection.insert_one(db_data)
    item = await products_collection.find_one({"_id": result.inserted_id})
    item["id"] = str(item["_id"]); del item["_id"]
    # convert category back to string in response if exists
    if item.get("category"):
        item["category"] = str(item["category"])
    return item

# GET all products (simple)
@app.get("/products/")
async def list_products_api():
    products = await crud.list_products()
    # convert ObjectId category to string
    for p in products:
        if p.get("category"):
            p["category"] = str(p["category"])
    return products

# GET product by id
@app.get("/products/{product_id}")
async def get_product_api(product_id: str):
    item = await crud.get_product(product_id)
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    if item.get("category"):
        item["category"] = str(item["category"])
    return item

# Search / filter
@app.get("/products/search")
async def search_products(q: str = None, category: str = None, limit: int = 50, skip: int = 0):
    products = await crud.list_products_filtered(category=category, q=q, limit=limit, skip=skip)
    for p in products:
        if p.get("category"):
            p["category"] = str(p["category"])
    return products

# Update product (PATCH)
@app.patch("/products/{product_id}")
async def update_product_api(
    product_id: str,
    name: str = Form(None),
    price: float = Form(None),
    description: str = Form(None),
    image: UploadFile = File(None),
    category: str = Form(None),
    stock: int = Form(None),
    user=Depends(admin_required)
):
    update_data = {}
    if name is not None:
        update_data["name"] = name
    if price is not None:
        update_data["price"] = price
    if description is not None:
        update_data["description"] = description
    if stock is not None:
        update_data["stock"] = int(stock)
    if category is not None:
        try:
            update_data["category"] = ObjectId(category)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid category id")

    if image:
        ext = image.filename.split(".")[-1].lower()
        if ext not in ["jpg", "jpeg", "png", "webp"]:
            raise HTTPException(status_code=400, detail="Invalid image format")
        filename = f"{uuid.uuid4()}.{ext}"
        path = f"images/{filename}"
        with open(path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        update_data["image_url"] = f"http://localhost:8000/images/{filename}"

    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields provided for update.")

    updated = await crud.update_product(product_id, update_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Product not found")
    if updated.get("category"):
        updated["category"] = str(updated["category"])
    return updated

# Delete product
@app.delete("/products/{product_id}")
async def delete_product_api(product_id: str, user=Depends(admin_required)):
    deleted = await crud.delete_product(product_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully", "product_id": product_id}

# ----------------- CART (MongoDB-backed) -----------------
@app.post("/cart/add")
async def add_to_cart_db(item: CartUpdate, user=Depends(get_current_user)):
    # check product existence
    product = await crud.get_product(item.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    stock = int(product.get("stock", 0))
    user_cart = await cart_crud.get_cart_for_user(str(user["id"]))
    current_qty = int(user_cart.get("items", {}).get(item.product_id, 0))
    if current_qty + item.qty > stock:
        raise HTTPException(status_code=400, detail="Not enough stock")
    items = await cart_crud.add_item(str(user["id"]), item.product_id, item.qty)
    return {"items": items}

@app.post("/cart/remove")
async def remove_from_cart_db(item: CartUpdate, user=Depends(get_current_user)):
    items = await cart_crud.remove_item(str(user["id"]), item.product_id, item.qty)
    return {"items": items}

@app.get("/cart/")
async def get_cart_db(user=Depends(get_current_user)):
    cart_doc = await cart_crud.get_cart_for_user(str(user["id"]))
    return cart_doc

# ----------------- WISHLIST -----------------
@app.post("/wishlist/add")
async def add_to_wishlist_api(item: WishlistItem, user=Depends(get_current_user)):
    items = await wishlist_crud.add_to_wishlist(str(user["id"]), item.product_id)
    return {"items": items}

@app.post("/wishlist/remove")
async def remove_from_wishlist_api(item: WishlistItem, user=Depends(get_current_user)):
    items = await wishlist_crud.remove_from_wishlist(str(user["id"]), item.product_id)
    return {"items": items}

@app.get("/wishlist")
async def get_wishlist_api(user=Depends(get_current_user)):
    doc = await wishlist_crud.get_wishlist(str(user["id"]))
    return doc

# ----------------- CHECKOUT (DB Cart + stock decrement) -----------------
@app.post("/checkout")
async def checkout_db(user=Depends(get_current_user)):
    user_id = str(user["id"])
    cart_doc = await cart_crud.get_cart_for_user(user_id)
    items = cart_doc.get("items", {})

    if not items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    total = 0.0
    # verify stock
    for pid, qty in items.items():
        product = await products_collection.find_one({"_id": ObjectId(pid)})
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {pid} not found")
        if int(product.get("stock", 0)) < int(qty):
            raise HTTPException(status_code=400, detail=f"Not enough stock for product {product.get('name')}")
        total += float(product.get("price")) * int(qty)

    # decrement stock (best-effort; transactions recommended)
    for pid, qty in items.items():
        await products_collection.update_one(
            {"_id": ObjectId(pid), "stock": {"$gte": int(qty)}},
            {"$inc": {"stock": -int(qty)}}
        )

    # create order
    new_order = await orders.create_order(user_id=user_id, items=items, total=total)
    # clear cart
    await cart_crud.clear_cart(user_id)
    return {"message": "Order placed successfully", "order": new_order}

# ----------------- ORDERS (ADMIN) -----------------
@app.get("/orders")
async def list_all_orders(user=Depends(admin_required)):
    return await orders.get_all_orders()
