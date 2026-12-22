"""AWS KMS recipient-bound envelope adapter. Only invoke open_object inside Nitro."""

from hashlib import sha256
import re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from storage import unseal


def unwrap(kms, key_arn, wrapped, document, digest):
    if (
        not document
        or not wrapped
        or not re.fullmatch("[0-9a-f]{64}", digest)
        or not key_arn.startswith("arn:aws:kms:")
    ):
        raise ValueError("missing binding")
    reply = kms.decrypt(
        KeyId=key_arn,
        CiphertextBlob=wrapped,
        EncryptionContext={"rf.manifest.v1": digest},
        Recipient={
            "KeyEncryptionAlgorithm": "RSAES_OAEP_SHA_256",
            "AttestationDocument": document,
        },
    )
    if (
        "Plaintext" in reply
        or reply.get("KeyId") != key_arn
        or not reply.get("CiphertextForRecipient")
    ):
        raise ValueError("enclave-only reply required")
    return reply["CiphertextForRecipient"]


def open_object(manifest, blob, recipient_ciphertext, private_key):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding

    if sha256(blob).hexdigest() != manifest.digest:
        raise ValueError("digest")
    dek = private_key.decrypt(
        recipient_ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None
        ),
    )
    if len(dek) != 32:
        raise ValueError("key length")
    clear = unseal(AESGCM(dek), blob, manifest.uid)
    if len(clear) < 32 or sha256(clear).hexdigest() != manifest.commitment:
        raise ValueError("commitment")
    return clear[32:]
