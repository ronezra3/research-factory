# External validation plan

## Candidate isolation boundaries

| Workload | Candidate | Required evidence |
|---|---|---|
| CPU proof worker | Nitro Enclaves with [measurement-bound KMS policy](https://docs.aws.amazon.com/enclaves/latest/user/cmd-nitro-sign-eif.html) | A reproducible worker image, signer identity and PCR allowlist. A changed image must fail to unwrap a test key. |
| Model training | Confidential VM plus [NVIDIA GPU and switch attestation](https://docs.nvidia.com/attestation/attestation-client-tools-sdk/latest/gpu_and_switch_attestation.html) | Verify guest and accelerator evidence independently. For a multi-GPU host, include the relevant interconnect evidence. Bind every verdict to the same fresh challenge, session key and policy. |

The CPU option isolates a smaller workload. The GPU option can keep training in a protected environment but adds firmware, driver, guest and interconnect dependencies. Start with public fixtures on both paths. Keep private keys and plaintext out of orchestration, CI and validator logs.

## Deployment sequence

1. Assign distinct identities for enrollment, worker, billing, release authority and reviewers. Load trust anchors from a controlled deployment configuration. Refuse development keys.
2. Verify the guest image, evidence issuer chain, expiration, nonce, session identity and approved policy before an external broker unwraps a single object key. Refuse debug mode and unapproved device combinations. Rotate and revoke with recovery tests.
3. Supply a dedicated testnet network identifier, subnet ID, registered hotkeys and an explicit transaction budget. Compare dry-run intents against live registration and weight constraints before signing. Do not use SN120 as the target.
4. Test a restricted bucket and conditional writes. Reconcile orders from a sandbox payment provider. Ensure an expired or revoked grant cannot create a new training job. Export only aggregate audit counters, including dropped submissions, verification timeouts, license denials and settlement discrepancies.
5. Rehearse release with throwaway licensed examples and independent operators. Verify a complete signed bundle from a clean client. Stop before external publication without a real cohort, expiry and threshold approvals.

No production provider or paid capacity has been provisioned.
