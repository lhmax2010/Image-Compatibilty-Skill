# Decoder identity in the bounded handoff

The selected decoder now records DEFAULT, DISCOVERED or EXPLICIT, its checked
LLVM version and rejected-candidate counts on every selection path. Existing
explicit-tool and host-ELF checks remain. The functions summary retains this
metadata, and analysis_summary projects only the validated version, source and
allowlisted count reasons: paths, arbitrary tool text and candidate names are
not printed. The count-only kit is revision 9.

Tests: test_codegen_tool_summary.ToolSummaryTests and the four
DecoderDiscoveryTests cover the projection, default selection, script-first
fallback, missing host tools and explicit failure. The local 22-test adjacent
run passed with no errors or failures. Real-scale counts follow separately.
