# Independent timestamps of the freeze record

| Item | Value |
|---|---|
| File | `protocol/ties_2026-12/freeze.json` |
| Commit | `6098f437705ed6a95fcc6a80289b5b66b1cb0317` (annotated tag `ties-plan-2026-12`, tag object `6dee3b54cb93ca9c54290a84d445ba0a38619c19`) |
| SHA-256 of the file | `026f43d4f83b69512827f76bad43814098001c1221cb0b50826ae19c535d632c` |

Each authority received only this hash, in a standard RFC 3161 request that also carries a random nonce and asks for the signing certificate. The commit and the tag had been pushed before the requests were sent, and no confirmatory job had been started.

| | FreeTSA | DigiCert |
|---|---|---|
| Service | `https://freetsa.org/tsr` | `http://timestamp.digicert.com` |
| Directory | `freetsa/` | `digicert/` |
| Time stamp (UTC) | 2026-12-22 21:22:07 | 2026-12-22 21:22:08 |
| Serial number | `0x0B0E91BE` | `0x5D101EFCA4B59EF73974833C991F2071` |
| Nonce | `0xA9378455BC345893` | `0x071C71335CFE2E8C` |

`*.tsq` is the request and `*.tsr` the response with the token. The certificates are those that the authorities publish and, in `digicert/chain.crt`, those embedded in the token. They contain no keys.

To verify, from `protocol/ties_2026-12/`:

```
openssl ts -verify -data freeze.json -in timestamp/freetsa/freeze.json.tsr -CAfile timestamp/freetsa/cacert.crt -untrusted timestamp/freetsa/tsa.crt
openssl ts -verify -data freeze.json -in timestamp/digicert/freeze.json.tsr -CAfile timestamp/digicert/DigiCertTrustedRootG4.crt -untrusted timestamp/digicert/chain.crt
```

Both commands print `Verification: OK`. OpenSSL also warns that the time-stamping certificate "is not a CA cert", which is expected.
