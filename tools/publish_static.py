#!/usr/bin/env python3
"""Stage only the finished public site, and optionally fast-forward its independent branch."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as XML

import build

HOST = "https://dogcowai.com"
BRANCH = "pages-public"
ASSETS = ("analytics-choice.js", "archive.js", "favicon.svg", "read.js", "slides.js", "style.css")
FIXED = {"index.html", "404.html", "feed.xml", "sitemap.xml", "robots.txt"}
CREDENTIAL = ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
NEWS_PATH = re.compile(r"news/\d{4}-\d{2}-\d{2}/(?:[a-z0-9][a-z0-9-]*/)?index\.html\Z")


def cmd(cwd, *args, credential=False):
    opts = CREDENTIAL if credential else []
    return subprocess.check_output(["git", *opts, *args], cwd=cwd, text=True).strip()


def remote_sha(cwd, remote, ref):
    lines = cmd(cwd, "ls-remote", "--refs", remote, ref, credential=True).splitlines()
    return lines[0].split()[0] if lines else ""


def verify_continuity(previous, stage):
    old = {p.relative_to(previous).as_posix() for p in (previous / "news").rglob("index.html") if NEWS_PATH.fullmatch(p.relative_to(previous).as_posix())}
    if any(not (stage / name).is_file() for name in old):
        raise ValueError("기존 브리핑/기사 영구 주소가 공개 결과에서 빠졌습니다")
    if (previous / "feed.xml").is_file():
        def item_ids(path):
            tree = XML.parse(path)
            return {e.findtext("{*}link") or e.find("{*}link").get("href").rstrip("/").split("/")[-1]:
                    e.findtext("{*}id") for e in tree.findall("{*}entry")}
        before = item_ids(previous / "feed.xml")
        after = item_ids(stage / "feed.xml")
        if any(before[k] != after[k] for k in before.keys() & after.keys()):
            raise ValueError("기존 피드 ID가 바뀌었습니다")


def package(root, stage):
    if stage.exists():
        raise ValueError("공개 결과 경로는 새 디렉터리여야 합니다")
    root = root.resolve()
    cfg = build.load_site(root)
    if cfg["base_url"] != HOST or cfg.get("atom_id_base") != "http://dogcowai.com":
        raise ValueError("공개 주소/기존 피드 ID 설정이 맞지 않습니다")
    outputs = build.build(root, check_only=True)
    if not FIXED <= set(outputs):
        raise ValueError("홈·피드 등 필수 파일 누락")
    for name, val in outputs.items():
        pp = Path(name)
        if pp.is_absolute() or ".." in pp.parts or (name not in FIXED and not NEWS_PATH.fullmatch(name)
                                      and not re.fullmatch(r"[a-z0-9][a-z0-9-]*/index\.html", name)):
            raise ValueError("허용하지 않은 공개 파일 경로: " + name)
        persisted = root / pp
        if persisted.is_symlink() or not persisted.is_file() or persisted.read_text(encoding="utf-8") != val:
            raise ValueError("체크인된 결과와 생성 결과가 다릅니다: " + name)
    stage.mkdir()
    for name, val in outputs.items():
        p = stage / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(val, encoding="utf-8")
    (stage / "assets").mkdir()
    for name in ASSETS:
        source = root / "assets" / name
        if source.is_symlink() or not source.is_file():
            raise ValueError("허용한 공개 자료가 없습니다: " + name)
        shutil.copyfile(source, stage / "assets" / name)
    if (root / "CNAME").read_text().strip() != "dogcowai.com":
        raise ValueError("기존 도메인 유지 검사 실패")
    (stage / "CNAME").write_text("dogcowai.com\n")
    (stage / ".nojekyll").touch()
    verify_continuity(root, stage)
    return len(outputs) + len(ASSETS) + 2


def publish(root, stage, sha, work):
    remote = cmd(root, "remote", "get-url", "origin")
    ref = "refs/heads/" + BRANCH
    if cmd(root, "status", "--porcelain", "--untracked-files=no") or cmd(root, "rev-parse", "HEAD") != sha:
        raise ValueError("소스가 검증한 커밋과 일치하지 않습니다")
    if remote_sha(root, remote, "refs/heads/main") != sha:
        raise ValueError("원격 main이 달라져 배포하지 않았습니다")
    prev = remote_sha(root, remote, ref)
    tmp = work / "git"
    tmp.mkdir()
    cmd(tmp, "init", "-b", BRANCH)
    cmd(tmp, "remote", "add", "origin", remote)
    if prev:
        cmd(tmp, "fetch", "origin", ref, credential=True)
        fetched = cmd(tmp, "rev-parse", "FETCH_HEAD")
        if fetched != prev:
            raise ValueError("공개 브랜치가 달라져 배포하지 않았습니다")
        cmd(tmp, "checkout", "--detach", fetched)
        verify_continuity(tmp, stage)
        cmd(tmp, "rm", "-r", "--ignore-unmatch", ".")
    for child in stage.iterdir():
        dest = tmp / child.name
        if child.is_dir():
            shutil.copytree(child, dest, dirs_exist_ok=True)
        else:
            shutil.copyfile(child, dest)
    cmd(tmp, "add", "-A")
    if not cmd(tmp, "status", "--porcelain"):
        return prev
    git_env = ["-c", "user.name=Dogcow Economy", "-c", "user.email=272902829+yhr7282-lab@users.noreply.github.com"]
    cmd(tmp, *git_env, "commit", "-qm", "Public site: " + sha[:12])
    if remote_sha(root, remote, "refs/heads/main") != sha:
        raise ValueError("검증 이후 main이 달라져 배포하지 않았습니다")
    cmd(tmp, "push", "origin", "HEAD:" + ref, credential=True)
    published = cmd(tmp, "rev-parse", "HEAD")
    if remote_sha(root, remote, ref) != published:
        raise ValueError("공개 브랜치 커밋 확인 실패")
    return published


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--expect-sha")
    a = ap.parse_args()
    if a.publish and not re.fullmatch(r"[a-f0-9]{40}", a.expect_sha or ""):
        ap.error("--publish requires a full expected main SHA")
    try:
        with tempfile.TemporaryDirectory(prefix="dogcow-public-") as temp:
            work = Path(temp)
            stage = a.out or work / "site"
            print("검사한 공개 파일:", package(a.root, stage))
            if a.publish:
                print("공개 브랜치 커밋:", publish(a.root, stage, a.expect_sha, work))
    except (ValueError, OSError, build.BuildError, subprocess.SubprocessError) as e:
        print("공개 묶음 검사 또는 발행 실패:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
