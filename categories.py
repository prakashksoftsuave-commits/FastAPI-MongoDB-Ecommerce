# categories.py
from bson import ObjectId
from database import categories_collection

async def create_category(data: dict):
    result = await categories_collection.insert_one(data)
    item = await categories_collection.find_one({"_id": result.inserted_id})
    item["id"] = str(item["_id"])
    del item["_id"]
    return item

async def list_categories():
    items = []
    async for c in categories_collection.find({}):
        c["id"] = str(c["_id"])
        del c["_id"]
        items.append(c)
    return items

async def get_category(cat_id: str):
    try:
        obj = ObjectId(cat_id)
    except Exception:
        return None

    c = await categories_collection.find_one({"_id": obj})
    if c:
        c["id"] = str(c["_id"])
        del c["_id"]
    return c
