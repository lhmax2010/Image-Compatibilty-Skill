# SR snapshot plan

Public projection of the recorded pre-download plan. Local cache and work paths are omitted.

| Profile | Architecture | Status | Baseline bytes | Candidate bytes | Reason |
|---|---|---|---:|---:|---|
| tizen-boot-aarch64-rpi | aarch64 | PAIRED | 29927335 | 28869718 |  |
| tizen-boot-armv7l-rpi | armv7l | PAIRED | 28691136 | 28548894 |  |
| tizen-headed-aarch64 | aarch64 | NO_ARCHIVE | 655698359 | — | candidate: Profile has no archive |
| tizen-headed-armv7l | armv7l | PAIRED | 604178785 | 575507177 |  |
| tizen-headless-aarch64 | aarch64 | PAIRED | 320120103 | 309127345 |  |
| tizen-headless-armv7l | armv7l | PAIRED | 299349352 | 284923758 |  |

Paired archive bytes: 2,509,243,603. Verified cache bytes before the first batch: 0. Remaining download bytes: 2,509,243,603.
All available inventory archives, including the unpaired baseline: 3,164,941,962 bytes. Free download-volume bytes at plan time: 299,077,873,664.

HTTP-form roots were normalized to HTTPS. The journal records 37 requests: 25 metadata GET and 12 archive HEAD. There were zero archive GET requests and zero archive body bytes. All requests used verified HTTPS to the public snapshot host.

The original request-journal SHA-256 is 53c88d463afd3cb77f08feb937d674f3e410ae2d2470706a0229a34fdb3c8855. The full journal and operational plan remain local.
