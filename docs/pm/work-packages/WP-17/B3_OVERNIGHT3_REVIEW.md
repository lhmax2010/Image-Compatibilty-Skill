# Paired codegen scheduling

Use the existing safe object-pair relation, including repository scope. Equal
nonempty content hashes produce SAME_CONTENT with an explicit byte-only scope;
neither side is decoded and no Runtime/function inventory is invented. Changed
pairs are ordered by finding priority and then combined size. Both members are
scheduled before the next ordinary pair. Workers still share the unchanged
1,800-second phase budget and RSS/decoder limits. Unpaired objects are explicitly
deferred; ambiguous repository pairs never prove identity.

Count pairs as same_content, compared, partial_compared, deferred and unpaired.
Both detail records are required for compared; partial comparisons remain
partial and do not count as verified contracts. Deferred pairs retain their
reason codes. Content memoization is per image and archive; reused rootfs paths
are rehashed. Export inventories and original structure fields are not mutated.
The function layer reports PARTIAL when comparisons ran but its denominator is
not fully measured, rather than hiding that work as NOT_EXECUTED.

Tests: PairedDecodingTests cover equal bytes, changed pairs, original-evidence
retention, the shared deadline, unsafe repository pairing and a partial
inventory with an actual function comparison. Full-size results are recorded
in the final local acceptance, not inferred from these host synthetic tests.
