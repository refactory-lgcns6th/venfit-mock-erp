"""Read-only checks for the team run register and frozen evidence (Python 3.9+)."""
import argparse
import csv
import hashlib
import io
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
IMPORT = "b234ca1e6f0b1989b2f9f26d5334a74b73aca9ce"
REGISTER = "state/RUN_REGISTER.tsv"
ACTIVE = {"예약", "진행", "제출", "보류"}
PROTECTED = ["baseline", "sources", "methodology", "runs", "outputs", "delegation/inbox",
             "delegation/outbox", "state/handoff_20261211"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8")


def read_tsv(content):
    return list(csv.reader(io.StringIO(content.lstrip("\ufeff")), delimiter="\t", strict=True))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local_path(value):
    parts = value.split("/")
    require(all(p not in {"", ".", ".."} and not re.search(r'[\\:\x00-\x1f]', p)
                and p.casefold() != ".git" for p in parts), f"잘못된 상대경로: {value}")
    path = ROOT.joinpath(*parts)
    require(path.resolve() == path, f"링크를 경유하는 경로: {value}")
    return path


def check_inputs(folder):
    manifests = sorted(folder.glob("inputs-*.tsv"))
    require(folder / "inputs-01.tsv" in manifests, f"초기 입력 목록 누락: {folder}")
    for number, manifest in enumerate(manifests, 1):
        require(manifest.name == f"inputs-{number:02}.tsv", f"입력 공개 순번: {manifest}")
        manifest = local_path(manifest.relative_to(ROOT).as_posix())
        rows = read_tsv(manifest.read_text(encoding="utf-8-sig"))
        require(len(rows) > 1 and rows[0] == ["relative_path", "sha256"], f"입력 목록 형식: {manifest}")
        seen = set()
        for row in rows[1:]:
            require(len(row) == 2, f"입력 열 개수: {manifest}")
            name, digest = row
            path = local_path(name)
            require(name.casefold() not in seen and path.is_file(), f"중복 또는 누락 입력: {name}")
            seen.add(name.casefold())
            require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"입력 SHA-256 불일치: {name}")


def check(base):
    initial = read_tsv(git("show", f"{IMPORT}:{REGISTER}"))
    rows = read_tsv((ROOT / REGISTER).read_text(encoding="utf-8-sig"))
    header = initial[0]
    require(rows and rows[0] == header, "실행 대장 열 또는 순서 변경")
    legacy = Counter(row[header.index("실행_ID")] for row in initial[1:])
    ids = Counter()
    output_dirs = set()
    active = set()
    imported_paths = git("ls-tree", "-rz", "--name-only", IMPORT, "--", "runs").split("\0")
    legacy_dirs = {"/".join(p.split("/")[:3]) for p in imported_paths if p.count("/") >= 3}
    legacy_folder_ids = {p.rsplit("/", 1)[1].casefold() for p in legacy_dirs}
    for line, values in enumerate(rows[1:], 2):
        require(len(values) == len(header), f"대장 {line}행 열 개수")
        row = dict(zip(header, values))
        rid = row["실행_ID"]
        ids[rid] += 1
        if rid in legacy:
            continue
        require(re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", rid), f"신규 실행 ID: {rid}")
        require(ids[rid] == 1, f"신규 실행 ID 중복: {rid}")
        require(all(v.strip() for v in values), f"대장 {line}행 빈 필드")
        output = row["출력_위치_또는_예정"]
        parts = PurePosixPath(output).parts
        require(len(parts) == 3 and parts[0] == "runs" and parts[1].casefold() != "inbox"
                and parts[2] == rid and rid.casefold() not in legacy_folder_ids, f"출력 위치 충돌 또는 형식 오류: {output}")
        folder = local_path(output)
        output_dirs.add(output)
        status = row["실행_상태"]
        require(status in ACTIVE | {"인수", "취소"}, f"협업 실행 상태: {rid} {status}")
        check_inputs(folder)
        scopes = local_path(output + "/scope.txt").read_text(encoding="utf-8-sig").splitlines()
        require(scopes and all(s.strip() == s and s for s in scopes), f"대상 키 누락: {rid}")
        if status in ACTIVE:
            for scope in scopes:
                key = (row["절차"].strip().casefold(), scope.casefold())
                require(key not in active, f"진행 범위 중복: {rid} {key}")
                active.add(key)
    require(all(ids[key] == count for key, count in legacy.items()), "기존 실행 ID 누락·중복 또는 미발번 행 수 변경")
    for folder in (ROOT / "runs").glob("*/*"):
        name = folder.relative_to(ROOT).as_posix()
        if folder.is_dir() and folder.parent.name != "inbox":
            require(name in legacy_dirs | output_dirs, f"대장에 없는 실행 폴더: {name}")
    for ref in {IMPORT, base}:
        if ref:
            changes = git("-c", "core.quotePath=false", "diff", "--name-only", "--no-renames",
                          "--diff-filter=MDT", ref, "--", *PROTECTED)
            require(not changes, f"기존 원본·실행 증거 변경 ({ref}):\n{changes}")
    print(f"협업 정형 검사 통과 · 대장 {len(rows)-1}행 · 신규 실행 {len(output_dirs)}건")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="기존 제출 파일의 변경을 확인할 기준 커밋")
    try:
        check(parser.parse_args().base)
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as error:
        sys.exit(f"협업 검사 실패: {error}")
