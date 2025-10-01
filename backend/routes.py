from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# INSERT CODE HERE
######################################################################

@app.route("/health", methods=["GET"])
def health_check():
    return {"status":"OK"}

@app.route("/count", methods=["GET"])
def count():
    count = db.songs.count_documents({})
    return {"count": count}, 200

@app.route("/song", methods=["GET"])
def get_songs():
    result = db.songs.find({})
    songs = json.loads(json_util.dumps(result))
    return {"songs": list(songs)}, 200

@app.route("/song/<id>", methods=["GET"])
def get_song_by_id(id):
    song = db.songs.find_one({"id": id})
    if not song:
        return {"message": f"song with id {id} not found"}, 404

    return parse_json(song), 200

@app.route("/song", methods=["POST"])
def create_song():
    """Create a new song"""
    song = request.get_json()

    if not song or "id" not in song:
        return {"message": "Invalid song data"}, 400

    # Check if a song with this id already exists
    existing = db.songs.find_one({"id": song["id"]})
    if existing:
        return {"message": f"song with id {song['id']} already present"}, 302

    # Insert into MongoDB
    db.songs.insert_one(song)

    return parse_json(song), 201

@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    """Update an existing song"""
    new_data = request.get_json()

    if not new_data:
        return {"message": "Invalid request body"}, 400

    # Check if song exists
    existing = db.songs.find_one({"id": id})
    if not existing:
        return {"message": "song not found"}, 404

    # Update the song with new data
    db.songs.update_one({"id": id}, {"$set": new_data})

    # Fetch the updated song to return
    updated_song = db.songs.find_one({"id": id})
    return parse_json(updated_song), 200

@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    """Delete a song by its id"""
    result = db.songs.delete_one({"id": id})

    if result.deleted_count == 0:
        return {"message": "song not found"}, 404

    # Success: return no content
    return "", 204

