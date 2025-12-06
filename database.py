from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = "mongodb://localhost:27017"
client = AsyncIOMotorClient(MONGO_URL)

db = client["ecommerce"]
users_collection = db["users"]
products_collection = db["products"]
orders_collection = db["orders"]
categories_collection = db["categories"]
carts_collection = db["carts"]
wishlists_collection = db["wishlists"]

async def create_indexes():
    # product text index for search
    await products_collection.create_index([("name", "text"), ("description", "text")], name="product_text_index")
    # category unique index on name
    await categories_collection.create_index("name", unique=True)
    # carts & wishlists indices
    await carts_collection.create_index("user_id")
    await wishlists_collection.create_index("user_id")