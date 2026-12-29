# Downloads

Installers for the apps on [ipsubhi.com/software](https://ipsubhi.com/software.html). Get them there, or from [Releases](../../releases).

This repository holds installers only, not app source code.

<details><summary>For the maintainer</summary>

`sync.py` copies each app's latest release here under a fixed file name, so website links never change.

- By hand: `python sync.py`
- Automatically every 6 hours: add a repository secret named `SOURCE_TOKEN`. Use a fine-grained token limited to the app repositories, with **Contents: Read-only**.
- To add an app, add it to `apps.json`.
</details>
