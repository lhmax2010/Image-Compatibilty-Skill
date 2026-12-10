FOR CODEX ONLY

R190_RC7 amendment C (2026-12-10): B4, the VDFS listing parser for the real vendor summary format. Add it to rc7 before the final G1–G5 and seal, per R190_RC7_B.md "Order today", step 3.

## Native evidence (intranet, count-only, both sides identical in shape)

The vendor listing is a 62-line volume summary, not a per-file table. Lines start with `- `, `+ `, `* `, `< ` or a backtick. The only ASCII separator is `:`. The numeric label lines are:

```
- mkfs date : 2026.10.01-04:58
- log blk size(page) : 12 (4096 byte)
- log super page size : 14 (16384 byte)
- log erase blk size : 21 (2097152 byte)
- img inode cnt : 28004
- files cnt : 16074
- folders cnt : 11921
- mount cnt : 0
- umount cnt : 0
- generation : 0
- meta total blk cnt : 20188
+ volume_begins(1) (len : 0x200) +
+ super_block(1-1) (len : 0x200) +
```

Candidate side: inode 27997, files 16067, folders 11921. In both images files + folders ≈ inode count (−9). Size totals are printed in non-numeric units and are not parsed. The extractor run printed 11760 security EPERM lines, so `files cnt` is not the count of labelled files.

## B4 requirements

1. Extend the `vdfs-info` parser in `compat/trusted_extractor.py:listing_counts`. It must accept exactly one line matching `^\s*-\s*files cnt\s*:\s*(\d+)\s*$` and exactly one matching `^\s*-\s*folders cnt\s*:\s*(\d+)\s*$`. Optionally it reads `^\s*-\s*img inode cnt\s*:\s*(\d+)\s*$`.
   - A missing line, a duplicate, or conflicting values make the listing UNKNOWN, as today.
   - Bytes are `NOT_PROVIDED`.
   - Keep the existing accepted forms.
2. **Count basis is determined, not assumed.** After extraction, compare `files cnt` with the extracted tree on these bases, in this order:
   - REGULAR_PATHS;
   - NON_DIRECTORY_PATHS (regular files, symlinks and special files);
   - NON_DIRECTORY_UNIQUE_INODES.

   The listing matches only if `files cnt` equals one basis exactly **and** `folders cnt` equals the extracted directory count, either exactly or minus 1 for the root. Record `count_basis_matched` and the folder rule used.

   No basis matching means `EXTRACTOR_LISTING_MISMATCH`, as today. Never accept on inode count alone. Never accept approximately.
3. The R16 admission is otherwise unchanged: only security EPERM / system EINVAL losses, no OTHER, cleanup VERIFIED, and listing COMPLETE plus matched.
4. **Tests.** Use a synthetic fixture in this format with fabricated values and no real names. Cover:
   - each of the three bases matching;
   - a folder-count mismatch;
   - a missing `files cnt`;
   - a duplicated `files cnt`;
   - a size-only summary staying UNKNOWN;
   - the old accepted forms still parsing.
5. The count-only kit output must add `count_basis_matched` and the folder rule to the existing listing projection. Bump the kit revision and record its SHA-256.

VDFS stays **Preview** in rc7 documentation until the intranet rerun confirms a real match. The report must not claim `/opt` support from synthetic tests.
