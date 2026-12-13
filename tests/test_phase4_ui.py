"""실제 프런트엔드 스크립트의 모의 DOM 회귀 검사 (실제 Agent 호출 없음)."""
import pathlib
import shutil
import subprocess
import unittest


class Phase4UITests(unittest.TestCase):
    def test_frontend_state_and_error_recovery(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "프런트엔드 회귀 검사에는 Node.js 18 이상이 필요합니다.")
        script = pathlib.Path(__file__).with_name("phase4_ui.test.cjs")
        result = subprocess.run(
            [node, "--test", str(script)], capture_output=True,
            text=True, encoding="utf-8", timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
