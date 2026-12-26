"""Exercise collaboration checks against a temporary Git repository."""
import csv
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_collaboration as checker


class CollaborationChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.register = self.root / checker.REGISTER
        self.header = checker.read_tsv((checker.ROOT / checker.REGISTER).read_text(encoding="utf-8-sig"))[0]
        self.register.parent.mkdir()
        with self.register.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, delimiter="\t").writerow(self.header)
        self.source = self.root / "baseline" / "snapshot.txt"
        self.source.parent.mkdir()
        self.source.write_bytes(b"original")
        for args in [["init", "-q"], ["add", "."], ["-c", "user.name=Fixture", "-c",
                     "user.email=test@example.invalid", "commit", "-qm", "fixture"]]:
            subprocess.run(["git", *args], cwd=self.root, check=True)
        overrides = patch.multiple(checker, ROOT=self.root, IMPORT="HEAD")
        overrides.start()
        self.addCleanup(overrides.stop)

    def reserve(self, rid):
        output = "runs/QA/" + rid
        folder = self.root / output
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "scope.txt").write_text("QTE-01\n", encoding="utf-8")
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        manifest = folder / "inputs-01.tsv"
        manifest.write_text(f"relative_path\tsha256\nbaseline/snapshot.txt\t{digest}\n", encoding="utf-8")
        row = dict.fromkeys(self.header, "대기")
        row.update(실행_ID=rid, 절차="P-08", 출력_위치_또는_예정=output, 실행_상태="예약")
        with self.register.open("a", encoding="utf-8", newline="") as stream:
            csv.writer(stream, delimiter="\t").writerow(row.values())
        return manifest

    def test_valid_reservation(self):
        self.reserve("RUN-QA-01")
        checker.check("HEAD")

    def test_duplicate_id(self):
        self.reserve("RUN-QA-01")
        self.reserve("RUN-QA-01")
        with self.assertRaisesRegex(ValueError, "중복"):
            checker.check("HEAD")

    def test_overlapping_scopes(self):
        self.reserve("RUN-QA-01")
        self.reserve("RUN-QA-02")
        with self.assertRaisesRegex(ValueError, "범위 중복"):
            checker.check("HEAD")

    def test_wrong_digest(self):
        self.reserve("RUN-QA-01")
        self.source.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            checker.check("HEAD")

    def test_escaping_path(self):
        manifest = self.reserve("RUN-QA-01")
        manifest.write_text("relative_path\tsha256\n../outside\t0\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "상대경로"):
            checker.check("HEAD")

    def test_unregistered_folder(self):
        (self.root / "runs/QA/RUN-QA-01").mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "대장에 없는"):
            checker.check("HEAD")

    def test_protected_deletion(self):
        self.source.unlink()
        with self.assertRaisesRegex(ValueError, "증거 변경"):
            checker.check("HEAD")


if __name__ == "__main__":
    unittest.main()
