from bson import ObjectId
from database import products_collection

async def list_products():
    products = []
    async for item in products_collection.find({}):
        item["id"] = str(item["_id"])
        del item["_id"]
        products.append(item)
    return products

async def get_product(id: str):
    try:
        obj = ObjectId(id)
    except Exception:
        return None
    item = await products_collection.find_one({"_id": obj})
    if item:
        item["id"] = str(item["_id"])
        del item["_id"]
    return item

async def list_products_filtered(category: str = None, q: str = None, limit: int = 50, skip: int = 0):
    query = {}
    if category:
        try:
            query["category"] = ObjectId(category)
        except Exception:
            # invalid category id => no results
            return []
    if q:
        query["$text"] = {"$search": q}

    cursor = products_collection.find(query).skip(skip).limit(limit)
    products = []
    async for item in cursor:
        item["id"] = str(item["_id"])
        del item["_id"]
        products.append(item)
    return products

async def update_product(id: str, data: dict):
    try:
        obj = ObjectId(id)
    except Exception:
        return None

    result = await products_collection.update_one({"_id": obj}, {"$set": data})
    if result.matched_count == 0:
        return None

    item = await products_collection.find_one({"_id": obj})
    item["id"] = str(item["_id"])
    del item["_id"]
    return item

async def delete_product(id: str):
    try:
        obj = ObjectId(id)
    except Exception:
        return False
    result = await products_collection.delete_one({"_id": obj})
    return result.deleted_count > 0

async def update_stock(product_id: str, delta: int):
    try:
        obj = ObjectId(product_id)
    except Exception:
        return None
    res = await products_collection.find_one_and_update(
        {"_id": obj},
        {"$inc": {"stock": delta}}
    )
    if res:
        res["id"] = str(res["_id"])
        del res["_id"]
    return res
