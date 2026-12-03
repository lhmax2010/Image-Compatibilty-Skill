# WP-10 SR image validation

The direction is baseline to candidate. Four comparisons collected fresh ELF
facts from locally retained filesystem trees. Headed ARMv7 used the verified
historical image manifests. Each of its 148 incomplete paths per side had the
same full SHA-256 as an available, freshly measured object on that side. The
replay replaced the ELF facts for those paths and retained each headed path,
its execution metadata and historical evidence. Its original collection
receipts still describe the earlier run. A fresh headed filesystem scan remains
unverified because the retained archive fragments failed the published hashes.

The two release candidates ran through the static CLI with the same per-profile
configuration. Timings use elapsed seconds and maximum resident set size from
GNU time. For headed ARMv7 they measure manifest comparison and reporting only.
The offline refresh of identical bytes is outside the timed replay. Timing is
one observation per configuration on a shared host.

The first table counts INCOMPATIBLE rows independently from findings.csv.
The second table shows failed/satisfied/unknown obligations, including
diagnostic rows grouped under another finding. The last table counts paired
modules with measured version magic and import CRCs. Mixed closure counts refer
to the observed input set.

An independent readelf hex dump of each paired module's version table and a
string dump of its module information reproduced both architectures' changed
CRC, changed module and equal-version-magic counts.

| Pair | INCOMPATIBLE with/without requirements | Export % baseline/candidate, rc4 → rc5 | Verified+incomplete baseline/candidate | Mixed C++, unwinder baseline/candidate | Wall seconds rc4/rc5 | Peak KiB rc4/rc5 |
|---|---|---|---|---|---|---|
| Headless ARMv7 | 231/231 | 92.73/92.96 → 99.67/99.68 | 2113+20/2181+20 | 0/0, 0/0 | 87.73/95.41 | 1516028/3017600 |
| Headless AArch64 | 240/240 | 92.77/93.0 → 99.72/99.73 | 2112+19/2180+19 | 0/0, 0/0 | 81.92/67.23 | 1440860/2895148 |
| Headed ARMv7 (replay) | 495/495 | 94.9/94.9 → 99.77/99.77 | 2918+121/2918+121 | 0/0, 0/0 | 64.14/82.42 | 2901888/5685940 |
| Boot ARMv7 | 0/0 | 100.0/100.0 → 100.0/100.0 | 1+24/1+24 | 0/0, 0/0 | 2.60/2.54 | 47996/54184 |
| Boot AArch64 | 0/0 | 100.0/100.0 → 100.0/100.0 | 1+24/1+24 | 0/0, 0/0 | 2.27/2.71 | 44388/49720 |

| Pair | DT_NEEDED | VERSION_NODE | VERSIONED_IMPORT | UNVERSIONED_IMPORT | COPY_RELOCATION | CONSUMER_INVENTORY |
|---|---|---|---|---|---|---|
| Headless ARMv7 | 0/12853/23 | 0/16991/0 | 0/162657/20 | 0/81301/1694 | 0/0/0 | 0/0/7 |
| Headless AArch64 | 0/11480/23 | 0/13331/0 | 0/157783/21 | 0/81310/1698 | 0/0/0 | 0/0/6 |
| Headed ARMv7 (replay) | 0/19590/35 | 0/23789/0 | 0/204652/107 | 0/136079/2932 | 0/0/0 | 0/0/7 |
| Boot ARMv7 | 0/6/125 | 0/2/147 | 0/60/1105 | 0/11/370 | 0/0/0 | 0/0/0 |
| Boot AArch64 | 0/6/108 | 0/2/98 | 0/60/968 | 0/11/370 | 0/0/0 | 0/0/0 |

| Boot pair | Compared | Magic equal | Magic changed | Changed modules | Changed CRCs | CRC gaps | Magic gaps |
|---|---|---|---|---|---|---|---|
| Boot ARMv7 | 59 | 59 | 0 | 59 | 1859 | 0 | 0 |
| Boot AArch64 | 67 | 67 | 0 | 67 | 2284 | 0 | 0 |

## rc6 revalidation

Every row and column in findings.csv matched rc5, including multiplicity, after ignoring row order. The four fresh collections used the retained prepared roots and the original per-pair configurations. RSS is GNU time maximum resident KiB. The headed row measures manifest replay only.

| Pair | rc4 RSS | rc5 RSS | rc6 RSS | vs rc4 | Seconds | Findings | Incompatible |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Boot AArch64 | 44388 | 49720 | 48576 | +9.43% | 1.11 | 461 | 0 |
| Boot ARMv7 | 47996 | 54184 | 53412 | +11.28% | 1.59 | 544 | 0 |
| Headed ARMv7 (replay) | 2901888 | 5685940 | 2903872 | +0.07% | 76.29 | 106536 | 495 |
| Headless AArch64 | 1440860 | 2895148 | 1420280 | -1.43% | 269.35 | 44876 | 240 |
| Headless ARMv7 | 1516028 | 3017600 | 1506656 | -0.62% | 83.97 | 40934 | 231 |

| Pair | Input scope | Prebuilt risk | Candidate status | Candidate satisfied/failed/unknown | Baseline complete/applicable paths, contents | Candidate complete/applicable paths, contents |
| --- | --- | --- | --- | --- | --- | --- |
| Boot AArch64 | BOOT_PACKAGE | REVIEW_REQUIRED | NOT_EXECUTED | not executed | 25/25, 25/25 | 25/25, 25/25 |
| Boot ARMv7 | BOOT_PACKAGE | REVIEW_REQUIRED | NOT_EXECUTED | not executed | 25/25, 25/25 | 25/25, 25/25 |
| Headed ARMv7 (replay) | RUNTIME_ROOTFS | RISK_OBSERVED | UNKNOWN | 379659/0/3069 | 3032/3039, 2825/2832 | 3032/3039, 2825/2832 |
| Headless AArch64 | RUNTIME_ROOTFS | RISK_OBSERVED | UNKNOWN | 268157/0/1754 | 2125/2131, 1926/1932 | 2193/2199, 1994/2000 |
| Headless ARMv7 | RUNTIME_ROOTFS | RISK_OBSERVED | UNKNOWN | 278841/0/1750 | 2126/2133, 1924/1931 | 2194/2201, 1992/1999 |

Each report includes the effective configuration digest, tool version and Git identity, timestamps, host and readelf versions. The two recorded input digests in each run were independently recomputed from the persisted fresh or reused manifests. Boot reports give separate HAL, module and other coverage and mark installed RPM inventory inapplicable.

The AArch64 headless and headed replay measurements above use the immutable rc6 distribution. The earlier source-tree runs overlapped later documentation or development commits. The packaged repeat reproduced every rc5 finding row and verified both manifest digests on each pair. The other three measurements identify the clean rc6 Git commit.
