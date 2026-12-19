import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "x-research.sh"


class ResearchTests(unittest.TestCase):
    def run_cli(self, *args, **env):
        with tempfile.TemporaryDirectory() as tmp:
            curl = Path(tmp) / "curl"
            curl.write_text("""#!/bin/bash
set -eu
[[ "$1" == -q && "$2" == -fsS && "$3" == --max-time ]] || exit 2
[[ "$5" == "$EXPECTED_URL" && "$7" == "X-API-Key: $EXPECTED_KEY" ]] || exit 3
echo "$PAYLOAD"
""")
            curl.chmod(0o700)
            return subprocess.run(
                ["bash", str(SCRIPT), *args], capture_output=True, text=True,
                env={"PATH": tmp + os.pathsep + os.environ["PATH"], "HOME": tmp,
                     "TWITTERAPI_KEY": "old", **env},
            )

    def test_search_selects_new_key_and_encodes_query(self):
        result = self.run_cli("search", "a & b", BLIPBIRD_API_KEY="new", EXPECTED_KEY="new",
                              EXPECTED_URL="https://api.blipbird.com/twitter/tweet/advanced_search?query=a%20%26%20b&queryType=Latest",
                              PAYLOAD='{"tweets":[]}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Found 0", result.stdout)

    def test_legacy_trends_and_error_exit(self):
        result = self.run_cli("trends", EXPECTED_KEY="old", BLIPBIRD_API_KEY=" ",
                              EXPECTED_URL="https://api.twitterapi.io/twitter/trends?woeid=1",
                              PAYLOAD='{"status":"error","trends":[]}')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("rejected", result.stderr)

    def test_watch_reads_nested_tweets(self):
        result = self.run_cli("watch", "@demo", BLIPBIRD_API_KEY="new", EXPECTED_KEY="new",
                              EXPECTED_URL="https://api.blipbird.com/twitter/user/last_tweets?userName=demo",
                              PAYLOAD='{"data":{"tweets":[{"text":"hello"}]}}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("hello", result.stdout)
