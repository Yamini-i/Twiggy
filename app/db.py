import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()  # reads .env so secrets stay out of the code
db = MongoClient(os.getenv("MONGO_URL", "mongodb://localhost:27017"))["twiggy"]
