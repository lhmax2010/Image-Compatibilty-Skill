"""Host-only scheduling and tool-admission contracts; no target execution."""
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment


class ToolSummaryTests(Environment):
    def test_count_only_summary_contains_no_tool_path_or_arbitrary_output(self):
        from compat.layer_summary import summarize
        tool=dict(status='COMPLETE',source='DISCOVERED',version='LLVM version 22.1.8',path='/private/decoder',
                  rejected_candidates_by_reason={'CODEGEN_TOOL_NOT_HOST_ELF':2,'private_name':6})
        result=summarize({'functions':{'tool':tool}})['functions']['tool']
        self.assertEqual(result,dict(status='COMPLETE',source='DISCOVERED',selected_version='22.1.8',
            rejected_candidates_by_reason={'CODEGEN_TOOL_NOT_HOST_ELF':2}))
        self.assertNotIn('/private',str(result))
