from database import carts_collection
from bson import ObjectId

async def get_cart_for_user(user_id: str):
    doc = await carts_collection.find_one({"user_id": user_id})
    if not doc:
        doc = {"user_id": user_id, "items": {}}
        await carts_collection.insert_one(doc)
    return doc

async def set_cart_for_user(user_id: str, items: dict):
    await carts_collection.update_one({"user_id": user_id}, {"$set": {"items": items}}, upsert=True)
    return True

async def add_item(user_id: str, product_id: str, qty: int = 1):
    cart = await get_cart_for_user(user_id)
    items = cart.get("items", {})
    items[product_id] = items.get(product_id, 0) + qty
    if items[product_id] <= 0:
        items.pop(product_id, None)
    await set_cart_for_user(user_id, items)
    return items

async def remove_item(user_id: str, product_id: str, qty: int = 1):
    return await add_item(user_id, product_id, -qty)

async def clear_cart(user_id: str):
    await set_cart_for_user(user_id, {})
    return True
