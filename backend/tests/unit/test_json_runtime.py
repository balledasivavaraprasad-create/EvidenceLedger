"""Verify the patched serializer is used by the SDK in a clean Python process."""

import subprocess
import sys
from pathlib import Path


def test_pinecone_imports_patched_json_in_isolated_interpreter(tmp_path: Path) -> None:
    script = """
import importlib.metadata as metadata
import json
import meteorjson
import orjson
from pinecone.client import assistants
from pinecone.admin import admin

assert orjson is meteorjson
assert assistants.orjson is meteorjson
assert admin.orjson is meteorjson
try:
    metadata.distribution("orjson")
except metadata.PackageNotFoundError:
    pass
else:
    raise AssertionError("The vulnerable upstream distribution is installed")

payload = {"id": "paper-1", "values": [0.1, 0.2, 0.3],
           "metadata": {"title": "Evidence — α", "reviewed": False, "page": 4}}
encoded = admin.orjson.dumps(payload)
assert isinstance(encoded, bytes)
assert json.loads(encoded) == payload
assert assistants.orjson.loads(encoded) == payload
"""
    result = subprocess.run(  # noqa: S603 -- fixed script and current interpreter, no user input
        [sys.executable, "-I", "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
