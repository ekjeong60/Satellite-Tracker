import os
from datetime import timezone
from bson.codec_options import CodecOptions
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))

database = client["satellite_tracker"]

utc_options = CodecOptions(
    tz_aware=True,
    tzinfo=timezone.utc
)

satellites_collection = database.get_collection(
    "satellites_omm",
    codec_options=utc_options
)

refresh_collection = database.get_collection(
    "refresh_metadata",
    codec_options=utc_options
)
#make lookup by norad for faster retrieval
satellites_collection.create_index("norad_id", unique=True)

client.admin.command("ping")

print("Connected to MongoDB")