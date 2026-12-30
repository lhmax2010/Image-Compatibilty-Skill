# Embedded runtime definition observations

The additional CSV and run-summary counters preserve observed public defined C++ ABI, namespace and unwinder symbols on each side, including internal tables of static executables. Runtime SONAME identities are excluded; no package identity inference is used. Namespace hints do not prove archive linkage, and missing internal symbols cannot prove absence. Only changes in family/presence generate UNKNOWN reasons EMBEDDED_CXX_RUNTIME_CHANGED or EMBEDDED_UNWINDER_CHANGED. Existing Findings and confirmed-risk rules are untouched.

Tests: test_wp23_embedded.EmbeddedRuntimeTests (8 methods) cover generic helpers, namespace versus user signatures, non-public/undefined rows, a static executable internal table, runtime-library exclusion, unknown transitions, stripped/single-sided inputs, CSV and summary registration. Report front links both new audit CSVs. See the Skill provider identity reference for public usage and limits.
