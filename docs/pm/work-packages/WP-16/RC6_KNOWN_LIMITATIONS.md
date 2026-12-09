# rc6 known limitation for the final user-guide update

Manifest reuse does not re-run DWARF ABI analysis; prior per-object DWARF UNKNOWN findings are not carried over; DWARF is reported as DIMENSION_NOT_EXECUTED. Fresh collection is unaffected. To be documented in the user guide for 1.9.0 final.

The 2135 omitted UNKNOWN observations are not resolved or compatible. This note is outside the frozen archive; documenting the reuse contract inside the guide is deferred to 1.9.0 final.
