"""Copy each app's latest release files into this repo's releases, under names that never change.

Only the files listed in apps.json are copied. Source code is never touched.
Usage: python sync.py [--cache DIR] [app ...]     needs the GitHub CLI (gh)
In GitHub Actions, SOURCE_TOKEN reads the app repos and GH_TOKEN writes to this one.
"""
import argparse, fnmatch, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, time

OWNER = "ipsubhi-bit"
PUBLIC, PRIVATE = f"{OWNER}/downloads", f"{OWNER}/downloads-private"  # private: only reachable after approval


def gh(*args, source=False, check=True):
    env = dict(os.environ)
    if source and env.get("SOURCE_TOKEN"):
        env["GH_TOKEN"] = env["SOURCE_TOKEN"]
    r = subprocess.run(["gh", *args], env=env, capture_output=True, text=True, encoding="utf-8",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout if r.returncode == 0 else None


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sync(tag, app, cache):
    repo = f"{OWNER}/{app['repo']}"
    dest = PRIVATE if app.get("private") else PUBLIC
    src = json.loads(gh("release", "view", "-R", repo, "--json", "tagName,assets", source=True))
    title = f"{app['name']} {src['tagName'].removeprefix('v')}"
    cur = gh("release", "view", tag, "-R", dest, "--json", "name,assets", check=False)
    cur = json.loads(cur) if cur else None
    have = {a["name"]: a.get("digest") for a in cur["assets"]} if cur else {}
    wanted, kept = {}, {}
    for pattern, name in app["files"].items():
        hits = [a for a in src["assets"] if fnmatch.fnmatchcase(a["name"], pattern)]
        if not hits and name in have:  # not built for this version yet: keep the last one so its link still works
            kept[name] = {"digest": have[name]}
            continue
        if len(hits) != 1:
            raise RuntimeError(f"{pattern!r} matches {len(hits)} files in {src['tagName']}; expected 1. Nothing changed.")
        wanted[name] = hits[0]
    if not wanted:
        raise RuntimeError(f"no matching files in {src['tagName']} yet. Nothing changed.")

    todo = {n: a for n, a in wanted.items() if have.get(n) != a["digest"]}
    if cur and not todo and cur["name"] == title:
        return print(f"{tag}: up to date ({title})")

    folder = pathlib.Path(cache) / app["repo"]
    folder.mkdir(parents=True, exist_ok=True)
    stage = pathlib.Path(tempfile.mkdtemp(dir=cache))
    files = []
    for name, a in todo.items():
        gh("release", "download", src["tagName"], "-R", repo, "-p", a["name"], "-D", str(folder), "--skip-existing", source=True)
        got = folder / a["name"]
        if "sha256:" + sha256(got) != a["digest"]:
            raise RuntimeError(f"{a['name']}: checksum does not match. Nothing changed.")
        try:
            os.link(got, stage / name)
        except OSError:
            shutil.copy2(got, stage / name)
        files.append(str(stage / name))

    notes = "SHA-256 checksums\n\n" + "\n".join(f"- `{n}`: `{a['digest'].removeprefix('sha256:')}`" for n, a in (wanted | kept).items())
    # software.js looks for this wording to mark the file as older
    notes += "".join(f"\n\nNot in this version yet, older copy of `{n}` kept." for n in kept)
    if not cur:
        gh("release", "create", tag, "-R", dest, "--title", title, "--notes", notes, "--latest=false")
    for f in files:
        gh("release", "upload", tag, f, "-R", dest, "--clobber")
    gh("release", "edit", tag, "-R", dest, "--title", title, "--notes", notes)
    shutil.rmtree(stage, ignore_errors=True)
    print(f"{tag}: published {title} ({len(files)} files)", flush=True)


if __name__ == "__main__":
    if sys.stdout is None:  # pythonw, used by the Windows task: keep a log of the last run
        sys.stdout = sys.stderr = open(pathlib.Path(__file__).with_name("sync.log"), "w", encoding="utf-8")
        print(time.strftime("%Y-%m-%d %H:%M"), flush=True)
    p = argparse.ArgumentParser()
    p.add_argument("--cache")
    p.add_argument("apps", nargs="*")
    o = p.parse_args()
    apps = json.loads(pathlib.Path(__file__).with_name("apps.json").read_text("utf-8"))
    failed = False
    public_only = os.environ.get("GITHUB_ACTIONS") and not os.environ.get("SOURCE_TOKEN")
    for tag in o.apps or apps:
        if public_only and gh("api", f"repos/{OWNER}/{apps[tag]['repo']}", check=False) is None:
            print(f"::warning::{tag}: skipped, private repository and SOURCE_TOKEN is not set")
            continue
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                sync(tag, apps[tag], o.cache or tmp)
        except RuntimeError as e:
            failed = True
            print(f"{tag}: FAILED: {e}", file=sys.stderr, flush=True)
    sys.exit(failed)
