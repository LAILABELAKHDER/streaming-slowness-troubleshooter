from pymongo import MongoClient
import motor.motor_asyncio


uri = "mongodb://localhost:27017"


# Create a new client and connect to the server
client = motor.motor_asyncio.AsyncIOMotorClient(uri)
db = client.video_db
collection = db['video_metrics']

# Send a ping to confirm a successful connection
try:
    client.admin.command('ping')
    print("Pinged your deployment. You have successfully connected to MongoDB!")
except Exception as e:
    print(e)
