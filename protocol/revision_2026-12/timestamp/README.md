# Independent timestamps of the freeze record

This directory implements Section 14 (iv) of `../REVISION_PROTOCOL.md` (protocol `radaccord-revision-2026-12`). As that section requires, it was committed after the tag `revision-plan-2026-12`.

## What was timestamped

| Item | Value |
|---|---|
| File | `protocol/revision_2026-12/revision_freeze.json` |
| Commit | `2c3b9ca48ea784538daf098fdac84e8095c0ac9d` (annotated tag `revision-plan-2026-12`, tag object `70cfed79ad22ce79af9b71b4ea2d769fe5f3b84c`) |
| SHA-256 of the file | `e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be` |

Each authority received only this hash, in a standard RFC 3161 request that also carries a random nonce and asks for the signing certificate. The file itself was not sent.

## Tokens

| | FreeTSA | DigiCert |
|---|---|---|
| Service | `https://freetsa.org/tsr` | `http://timestamp.digicert.com` |
| Directory | `freetsa/` | `digicert/` |
| Time stamp (genTime, UTC) | 2026-12-02 18:16:56 | 2026-12-02 18:17:30 |
| Serial number | `0x0AFB0A2D` | `0x3BB9441681514C62CF1BF04DD4FCEA75` |
| Nonce | `0x1FB588806FB5F66F` | `0xC3491805486EF729` |
| Policy OID | `1.2.3.4.1` | `2.16.840.1.114412.7.1` |
| Trust anchor | FreeTSA Root CA | DigiCert Trusted Root G4 |
| SHA-256 fingerprint of the trust anchor | `A6:37:9E:7C:EC:C0:5F:AA:3C:BF:07:60:13:D7:45:E3:27:BB:BA:A3:8C:0B:9A:F2:24:69:D4:70:1D:18:AA:BC` | `55:2F:7B:DC:F1:A7:AF:9E:6C:E6:72:01:7F:4F:12:AB:F7:72:40:C7:8E:76:1A:C2:03:D1:D9:D2:0A:C8:99:88` |

The protocol asks for one token, and the FreeTSA token is that token. The DigiCert token is a second, independent token, so the freeze time can still be checked if either authority stops operating.

The public push of Section 14 (iii) came first: the repository host records the creation of branch `revision-2026-12` at commit `2c3b9ca` at 2026-12-02 18:14:00 UTC. Under Section 13 item 6, an experiment of this protocol may be described as "publicly timestamped before execution" only if it started after both the push and the FreeTSA token.

## Files

| File | Content |
|---|---|
| `freetsa/revision_freeze.json.tsq` | RFC 3161 request (DER) |
| `freetsa/revision_freeze.json.tsr` | RFC 3161 response holding the token (DER) |
| `freetsa/cacert.crt` | FreeTSA root certificate (PEM), published by the authority as `cacert.pem` |
| `freetsa/tsa.crt` | FreeTSA time-stamping certificate (PEM), as published by the authority |
| `digicert/revision_freeze.json.tsq` | RFC 3161 request (DER) |
| `digicert/revision_freeze.json.tsr` | RFC 3161 response holding the token (DER) |
| `digicert/DigiCertTrustedRootG4.crt` | DigiCert Trusted Root G4, published by the authority in DER and converted here to PEM |
| `digicert/chain.crt` | The certificates embedded in the DigiCert token (PEM): responder, intermediate and cross-signed root |

All certificate files are PEM text with the `.crt` extension and contain no keys.

## How to verify

From `protocol/revision_2026-12/` (tested with OpenSSL 3.5):

```
openssl ts -verify -data revision_freeze.json -in timestamp/freetsa/revision_freeze.json.tsr -CAfile timestamp/freetsa/cacert.crt -untrusted timestamp/freetsa/tsa.crt
openssl ts -verify -data revision_freeze.json -in timestamp/digicert/revision_freeze.json.tsr -CAfile timestamp/digicert/DigiCertTrustedRootG4.crt -untrusted timestamp/digicert/chain.crt
```

Both commands print `Verification: OK`. OpenSSL also warns that the time-stamping certificate "is not a CA cert". This warning is expected and does not affect the result.

To check a token against its stored request, including the nonce, replace `-data revision_freeze.json` with `-queryfile timestamp/freetsa/revision_freeze.json.tsq` (or the DigiCert request). To print the time stamp and the other fields:

```
openssl ts -reply -in timestamp/freetsa/revision_freeze.json.tsr -text
```

Any change to `revision_freeze.json` makes verification fail with "message imprint mismatch".
