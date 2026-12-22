"""S3-compatible ciphertext adapter. Caller supplies an authenticated boto3 client."""

import re
from contextlib import closing


class Objects:
    def __init__(self, client, bucket, limit=262144 + 60):
        self.client = client
        self.bucket = bucket
        self.limit = limit

    def key(self, uid):
        if not re.fullmatch("[a-zA-Z0-9_-]{1,128}", uid):
            raise ValueError("invalid object id")
        return {"Bucket": self.bucket, "Key": "rf/" + uid}

    def put_once(self, uid, blob):
        if not 60 <= len(blob) <= self.limit:
            raise ValueError("object size")
        self.client.put_object(**self.key(uid), Body=blob, IfNoneMatch="*")

    def __getitem__(self, uid):
        response = self.client.get_object(**self.key(uid))
        with closing(response["Body"]) as stream:
            data = stream.read(self.limit + 1)
        if len(data) > self.limit or len(data) != response["ContentLength"]:
            raise ValueError("invalid length")
        return data
