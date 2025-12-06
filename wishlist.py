# wishlist.py
from database import wishlists_collection

async def get_wishlist(user_id: str):
    doc = await wishlists_collection.find_one({"user_id": user_id})
    if not doc:
        doc = {"user_id": user_id, "items": []}
        await wishlists_collection.insert_one(doc)
    return doc

async def add_to_wishlist(user_id: str, product_id: str):
    await wishlists_collection.update_one(
        {"user_id": user_id},
        {"$addToSet": {"items": product_id}},
        upsert=True
    )
    doc = await wishlists_collection.find_one({"user_id": user_id})
    return doc.get("items", [])

async def remove_from_wishlist(user_id: str, product_id: str):
    await wishlists_collection.update_one(
        {"user_id": user_id},
        {"$pull": {"items": product_id}}
    )
    doc = await wishlists_collection.find_one({"user_id": user_id})
    return doc.get("items", [])