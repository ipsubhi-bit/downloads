# Downloads

Installers for the apps on [ipsubhi.com/software](https://ipsubhi.com/software.html). Get them there, or from [Releases](../../releases).

This repository holds installers only, not app source code.

<details><summary>For the maintainer</summary>

`sync.py` copies each app's latest release here under a fixed file name, so website links never change. Apps marked `"private": true` in `apps.json` go to the private `downloads-private` repository instead, where the website hands them out only after approval.

- By hand: `python sync.py`
- Automatically every hour for apps with a public repository. For private ones, add a repository secret named `SOURCE_TOKEN`: use a fine-grained token limited to the app repositories, with **Contents: Read-only**.
- Private apps are currently checked every hour by the Windows task "ipsubhi downloads" on the maintainer's PC, which runs `sync.py` with the app names. Its last result is in `sync.log`.
- To add an app, add it to `apps.json`.
</details>
