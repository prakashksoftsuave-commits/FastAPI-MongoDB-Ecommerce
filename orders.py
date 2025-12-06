from database import orders_collection
from bson import ObjectId

async def create_order(user_id: str, items: dict, total: float):
    order_data = {"user_id": user_id, "items": items, "total_amount": total}
    result = await orders_collection.insert_one(order_data)
    new_order = await orders_collection.find_one({"_id": result.inserted_id})
    new_order["id"] = str(new_order["_id"]); del new_order["_id"]
    return new_order

async def get_all_orders():
    orders = []
    async for o in orders_collection.find({}):
        o["id"] = str(o["_id"]); del o["_id"]
        orders.append(o)
    return orders
