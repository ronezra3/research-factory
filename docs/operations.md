# Local operator pilot

Open [the console](console.html) locally. The graph and simulated earnings describe the public Frontier 4 fixture. The review list stays in browser storage and does not change validator results. Use only public labels. Import an unsigned JSON preview from the command below for a point-in-time estimate. Browser snapshots are informational and cannot authorize transactions.

## Read-only testnet checks

```sh
python -m operations.probe
python -m operations.registration "$COLD_SS58" "$HOT_SS58" > preview.json
python -m operations.load
python -m pytest -q tests/test_operations.py
```

The preview reads finalized balances and registration price at the same height and separately asks the SDK for an unsigned fee estimate. A zero shortfall does not guarantee timely execution or cover subsequent operations. Check account registration, minimum retained balance, rate limits, changing costs and subnet availability before signing. Use test identities only. Do not put passwords or recovery words in arguments or logs.

The SDK bridge in operations.chain accepts an unlocked operator wallet. The publish helper builds a zero-burn commitment. For weights, independently replay the signed epoch with validator.epoch.replay, collect endorsements, call weight_intent and supply a trusted UID-to-hotkey mapping to broadcast. The testnet-only helper checks permit and current recipients and waits for finalization when explicitly enabled. The low-level broadcast function trusts the operator's intent. No scheduler or cross-epoch replay database is provided. Verify the finalized chain manually after ambiguous errors. No registration or write occurred in this pilot.

## Peers

Run operations.network.server(node, port).serve_forever() in each validator process with a private SQLite path, pinned miner public keys and its own Ed25519 signer. Expose only behind an authenticated HTTPS proxy with request limits and timeouts. Miners call quorum_submit with a mapping of validator URLs to pinned public keys, a threshold, an epoch, their admission key and a salted commitment digest. Receipts confirm admission only. Repeating the identical submission is idempotent. A conflicting digest fails. The pilot requires an operator-provided roster and does not prove unique ownership or perform encrypted object delivery.

A local run with six client threads and three separate loopback servers accepted 300 receipts for 100 miners in 0.692 seconds. All 100 conflicting retries failed to obtain quorum. This is a single-machine functional test with ephemeral keys, not a distributed capacity estimate.

## Confidential worker

The [KMS recipient API](https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html) is used by operations.nitro.unwrap. The producer must wrap a 32-byte data key with the configured KMS key and the rf.manifest.v1 encryption context containing the ciphertext digest. Restrict KMS policy to approved enclave measurements and deny non-attested decrypt. Generate a fresh recipient key inside the enclave and obtain a matching Nitro attestation document there. Only the protected worker should invoke open_object and hold the private key. The local tests exercise envelope checks with generated keys and a simulated KMS response. No deployed image, hardware attestation, vendor verification test or key policy audit is included.

## Checkout and accounting

Operators supply a trusted listed product, customer public key, return URL and unique request ID to operations.commerce.Stripe.checkout. Use test credentials by default. Retrieve the completed session server-side via license. The catalog checks the processor signature, price, SKU and expiration. Pass the signed grant through the existing challenge-bound broker. Persist grants securely before customer delivery. For a signed sale use the checkout session ID as the ProfitEvent order. Reconcile the independent issuer and worker signatures before any [Connect transfer](https://docs.stripe.com/api/transfers/create).

The trusted operator must verify account ownership and review each amount. The approval argument concatenates the SHA-256 hex of Python json.dumps([session,recipient]) encoded as UTF-8, amount in cents and connected account ID, separated by colons. This guards against mistakes only. It is not independent authorization. Pending payout rows block retries after crashes. Reconcile them manually with the processor. Test fixtures exercised the HTTP boundary with synthetic responses. Production requires separate permissions, chargeback handling, durable grant recovery, independent approval, provider onboarding, tax review and real sandbox tests. No external checkout or transfer was attempted.
