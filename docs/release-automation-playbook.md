# Cross-Platform Release Automation Playbook

**Purpose**: This document describes a tag-triggered, multi-platform release pipeline
pattern (build matrix → package → GitHub Release draft) and gives an AI coding agent
(Claude, Gemini, etc.) enough context to implement the same pattern in a *different*
repository. Paste this whole file into a conversation in the target repo and ask the
agent to follow it.

**Industry names for this pattern**: tag-triggered release pipeline / CI-CD release
automation / build matrix release. Conceptually the same thing GoReleaser does for Go,
`electron-builder` does for Electron, and Tauri's release action does for Rust — a tag
push fans out into N platform builds, each gets packaged its own way, and the outputs
land in one GitHub Release.

---

## 0. Prerequisites the agent should check first

- [ ] Repo is on GitHub (this pattern is GitHub Actions + `softprops/action-gh-release`
  specific; adapt the release-creation step if using GitLab/Bitbucket CI instead).
- [ ] The project has *some* build tool that produces a standalone artifact per OS
  (PyInstaller for Python, `electron-builder`/`tauri build` for JS/Rust desktop apps,
  `go build` for Go, a Maven/Gradle shade/jpackage step for Java, etc.). This playbook
  is packaging-agnostic — it wraps whatever build command already works locally.
- [ ] Decide which OSes to ship: Windows / macOS / Linux, or a subset.

Ask the user which of these apply before writing anything, if unclear from the repo.

---

## 1. Add a single source of truth for the version

Create one file the whole project imports/reads the version from — never hardcode the
version string in more than one place.

- Python: `<package>/version.py` with `__version__ = "1.0.0"`
- Node: `package.json`'s `"version"` field (already the convention — don't duplicate it)
- Rust: `Cargo.toml`'s `[package] version` (same — don't duplicate)
- Go: usually injected at build time via `-ldflags "-X main.version=..."`, no file needed

Use [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`): bump PATCH for
bug fixes, MINOR for backward-compatible features, MAJOR for breaking changes.

## 2. Add `CHANGELOG.md` in "Keep a Changelog" format

```markdown
# Changelog

All notable changes to <Project> will be documented in this file.

## [1.0.0] - YYYY-MM-DD

### Added
- ...

### Fixed
- ...

### Known Issues
- ...
```

This file is later fed verbatim as the GitHub Release body (`body_path` in the workflow),
so write it for end users, not for other developers — no commit-log style entries.

## 3. Write (or confirm) a per-platform build script

The workflow needs ONE command per OS that produces a build output directory/binary.
If the project doesn't have one yet, add a thin wrapper (e.g. `build.py`, `Makefile`
target, `npm run package`) so the workflow doesn't need OS-specific build logic inline —
keep OS branching in the *packaging* step (§5), not the build step, wherever possible.

## 4. `.github/workflows/release.yml` — the core template

```yaml
name: Release

on:
  push:
    tags:
      - "v*"
  workflow_dispatch: {}   # lets you test a build without cutting a real tag

jobs:
  build:
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: windows-latest
            asset: windows
            archive_cmd: |
              cd dist
              powershell -Command "Compress-Archive -Path <APP_DIR> -DestinationPath ../<Name>-${{ github.ref_name }}-windows.zip"
          - os: macos-latest
            asset: macos
            archive_cmd: |
              cd dist
              # NOT plain `zip` — see §6 pitfall #2
              ditto -c -k --sequesterRsrc --keepParent <Name>.app "../<Name>-${{ github.ref_name }}-macos.zip"
          - os: ubuntu-22.04   # NOT ubuntu-latest — see §6 pitfall #1
            asset: linux
            archive_cmd: |
              cd dist
              tar -czvf "../<Name>-${{ github.ref_name }}-linux.tar.gz" <APP_DIR>
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4

      # --- Toolchain setup: adapt to the project's language ---
      - uses: actions/setup-python@v5   # or setup-node@v4, actions/setup-go@v5, etc.
        if: runner.os != 'Linux'
        with:
          python-version: "3.11"

      # See §6 pitfall #1 for why Linux does its own toolchain install
      - name: Install runtime via distro package manager (Linux)
        if: runner.os == 'Linux'
        run: |
          sudo apt-get update
          sudo apt-get install -y python3 python3-pip python3-venv
          # + any native runtime libs the GUI toolkit needs, e.g. for PyQt6/Tk/GTK:
          # sudo apt-get install -y libegl1 libgl1 libxkbcommon-x11-0 ...

      - name: Install dependencies
        run: pip install -r requirements.txt   # or npm ci, cargo fetch, go mod download

      - name: Build
        run: python3 build.py   # or npm run package, cargo build --release, etc.

      - name: Package artifact
        shell: bash
        run: ${{ matrix.archive_cmd }}

      - uses: actions/upload-artifact@v4
        with:
          name: <Name>-${{ matrix.asset }}
          path: <Name>-*

  release:
    needs: build
    if: startsWith(github.ref, 'refs/tags/')   # only cut a Release on a real tag push
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@v4

      - uses: actions/download-artifact@v4
        with:
          path: artifacts
          merge-multiple: true

      - name: Create GitHub Release
        uses: softprops/action-gh-release@v2
        with:
          files: artifacts/*
          body_path: CHANGELOG.md
          draft: true   # always land as draft — a human promotes it (see §7)
```

Fill in `<Name>` (the app/binary name) and `<APP_DIR>` (the build output folder name)
for the target project.

## 5. Packaging step: keep OS branching here, not in the build step

Each OS has its own "make a distributable archive" idiom:

| OS | Tool | Why |
|---|---|---|
| Windows | `Compress-Archive` (PowerShell, built in) | No extra install needed on `windows-latest` |
| macOS | `ditto` (NOT `zip`) | See pitfall #2 below |
| Linux | `tar -czvf` | Preserves permissions/symlinks correctly; zip is fine too if the payload has no symlinks |

## 6. Known pitfalls (lessons learned — check these BEFORE debugging blind)

1. **Linux runner glibc mismatch**: `ubuntu-latest` moves forward over time (was 22.04,
   now 24.04+) and ships a newer glibc than most users' actual machines have installed.
   glibc only guarantees *forward* compatibility, so a binary built on a newer glibc
   fails on an older one with `GLIBC_x.xx not found`. **Fix**: pin the Linux matrix entry
   to an explicit older version (e.g. `ubuntu-22.04`), and install the language runtime
   via the distro's own package manager (`apt-get install python3`/`nodejs` etc.) rather
   than a tool like `actions/setup-python` that downloads a portable prebuilt runtime —
   that prebuilt runtime is often linked against a *newer* glibc than the pinned runner
   provides, silently defeating the pin.

2. **macOS: `zip` corrupts app bundles with symlinks**: `.app` bundles (and some
   frameworks embedded in Python/Node bundles) contain symlinks such as
   `Versions/Current -> 3.11`. Plain `zip` **dereferences** symlinks — it copies the
   symlink's target as a real file/directory instead of preserving the link. This
   silently corrupts the bundle; the app segfaults or fails to launch with no useful
   error. **Fix**: use `ditto -c -k --sequesterRsrc --keepParent` (Apple's own archiving
   tool) instead of `zip`/`Compress-Archive` for anything containing an `.app` bundle.
   To verify a fix worked: `find MyApp.app -type l | wc -l` before and after
   zip-then-unzip — the count must be identical.

3. **Frozen Python builds (PyInstaller etc.) can't verify TLS certs**: stdlib `urllib`/
   `ssl` on a frozen build may fail with `CERTIFICATE_VERIFY_FAILED: unable to get local
   issuer certificate`, because the bundled Python doesn't reliably inherit the OS's CA
   trust store the way `curl`/browsers do. **Fix**: explicitly build an `ssl.SSLContext`
   from `certifi.where()` and pass it to `urlopen(..., context=ctx)` (or, if using
   `requests`, it already uses `certifi` internally — just make sure `certifi` is an
   explicit dependency so PyInstaller's bundled hook picks it up). This is Python-
   specific; other languages have their own equivalent (Go statically links certs by
   default and rarely hits this; Node/Electron usually inherits the OS store fine).

4. **Unsigned/ad-hoc-signed macOS apps get quarantined and blocked by Gatekeeper**:
   downloading a `.zip`/`.app` via a browser sets `com.apple.quarantine` on the
   extracted files. If the app isn't signed with a paid Apple Developer ID certificate
   and notarized, Gatekeeper rejects it outright with "app is damaged and can't be
   opened" (not the older, bypassable "unidentified developer" dialog). There are two
   real options, no in-between:
   - **Proper fix**: enroll in the Apple Developer Program ($99/yr), get a
     "Developer ID Application" certificate, and add `codesign` + `notarytool` steps
     to the workflow before zipping. Needed for public/consumer distribution.
   - **Documented workaround** (fine for internal/beta distribution): tell downloaders
     to run `xattr -cr MyApp.app` in Terminal after unzipping, before launching.
   Decide which tier of distribution this project needs and document the choice in
   the README.

5. **Test before tagging**: `workflow_dispatch: {}` in the trigger lets you manually
   run the exact same build matrix from the Actions tab (or `gh workflow run release.yml`)
   *without* cutting a real version tag. Always do one manual dry run, download the
   artifact, and actually launch it on a real machine of that OS before pushing a tag —
   the `release` job is gated on `startsWith(github.ref, 'refs/tags/')` so a manual
   dispatch never creates a public release by accident.

## 7. The actual release flow, end to end

```bash
# 1. Bump the version file + add a new CHANGELOG.md entry, commit.
git add <version file> CHANGELOG.md
git commit -m "chore(release): bump version to X.Y.Z"
git push origin main

# 2. Tag and push — this is what triggers the real release build.
git tag vX.Y.Z
git push origin vX.Y.Z

# 3. Watch it build.
gh run list --workflow=release.yml --limit 1
gh run watch <run-id>

# 4. Confirm the draft release has all expected assets.
gh release view vX.Y.Z

# 5. Download + smoke-test each platform artifact BEFORE publishing.
gh run download <run-id> -n <Name>-macos   # etc. per platform

# 6. Only after manual verification, promote draft -> published.
gh release edit vX.Y.Z --draft=false
```

Releases are created as **drafts** on purpose (`draft: true` in the workflow) — nothing
is public until a human explicitly promotes it. This is the safety valve that makes it
fine to push tags somewhat liberally: a bad build just sits as an unpublished draft
until someone deletes it (`gh release delete vX.Y.Z --yes`).

## 8. Checklist for the agent implementing this in a new repo

- [ ] Single version source of truth exists and is read by the app, not hardcoded elsewhere
- [ ] `CHANGELOG.md` exists in Keep a Changelog format
- [ ] `.github/workflows/release.yml` exists with `workflow_dispatch` + tag-push triggers
- [ ] Linux matrix entry is pinned to a specific older Ubuntu version, not `-latest`
- [ ] macOS packaging uses `ditto`, not `zip`, if the build output is an `.app` bundle
- [ ] If frozen Python: `certifi`-backed SSL context is used for any `urllib`/`requests` calls
- [ ] README documents the code-signing status (signed+notarized vs. ad-hoc + workaround)
- [ ] `release` job is gated to tag pushes only (`if: startsWith(github.ref, 'refs/tags/')`)
- [ ] Releases default to `draft: true`
- [ ] Did one `workflow_dispatch` dry run and manually tested the artifact before the first real tag
