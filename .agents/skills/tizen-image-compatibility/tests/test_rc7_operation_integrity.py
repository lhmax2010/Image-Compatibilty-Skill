"""Changed operation bytes must never pass an operation-digest check."""
import hashlib
from test_framework import Environment
from compat import device_launch
from compat.sdb_runtime import SdbRuntimeError


class OperationIntegrityTests(Environment):
    def test_percent_mutation_rejected(self):
        original=b'x="abc  def"; printf "%s" "${x%% *}"\n'
        pin=hashlib.sha256(original).hexdigest()
        with self.assertRaises(SdbRuntimeError) as error:
            device_launch.verify_operation_bytes(original.replace(b'%%',b'%'),pin)
        self.assertEqual(error.exception.code,'OPERATION_TRANSPORT_ALTERED')

    def test_quote_mutation_rejected(self):
        original=b'printf "%s" "$x"\n';pin=hashlib.sha256(original).hexdigest()
        with self.assertRaises(SdbRuntimeError) as error:
            device_launch.verify_operation_bytes(original.replace(b'"',b"'"),pin)
        self.assertEqual(error.exception.code,'OPERATION_TRANSPORT_ALTERED')

    def test_unchanged_operation_accepted(self):
        body=b'printf "%s" "${x%% *}"\n'
        self.assertIsNone(device_launch.verify_operation_bytes(body,hashlib.sha256(body).hexdigest()))
