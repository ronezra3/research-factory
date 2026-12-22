from storage.s3 import Objects
from storage import Vault
import boto3
from botocore.stub import Stubber, ANY
from botocore.exceptions import ClientError
import pytest


def test_conditional_encrypted_put():
    client = boto3.client(
        "s3",
        region_name="us-east-1",
        aws_access_key_id="fixture",
        aws_secret_access_key="fixture",
    )
    s = Stubber(client)
    args = {"Bucket": "fixtures", "Key": "rf/1", "IfNoneMatch": "*", "Body": ANY}
    s.add_response("put_object", {}, args)
    s.add_client_error(
        "put_object", "PreconditionFailed", http_status_code=412, expected_params=args
    )
    with s:
        store = Objects(client, "fixtures")
        Vault(store).put("1", b"public example")
        with pytest.raises(ClientError):
            Vault(store).put("1", b"overwrite")
        s.assert_no_pending_responses()
