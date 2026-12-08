import json
from pymongo import MongoClient
db=MongoClient("mongodb://127.0.0.1:27017")["studentsuni"]
data=json.load(open('/tmp/opencode/server_fees.json'))
n=skip=0
for _id,fees in data.items():
    o=db.offerings.find_one({"_id":_id},{"detail":1})
    if not o or not isinstance(o.get("detail"),dict):
        skip+=1; continue
    db.offerings.update_one({"_id":_id},{"$set":{"detail.fees":fees}})
    n+=1
print("restored",n,"skipped",skip)
