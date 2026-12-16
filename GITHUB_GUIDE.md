# Your first GitHub repository, step by step

By the end you will have the PyIDE project on GitHub, and GitHub will build the Linux, Windows and Mac versions for you every time you upload a change. Plan about 45 minutes the first time. Everything here is free.

## What you need

- The PyIDE project: unzip `pyide_source_and_build_guide.zip`. You get a folder called `pyide_project`.
- An email address and an internet connection.
- Git and the GitHub command-line tool (steps 1 and 3 install them).

Six words you will see:

| Word | Meaning |
| --- | --- |
| Git | A program on your computer that records versions of your files. |
| GitHub | A website that stores your Git projects and runs builds. |
| Repository (repo) | One project stored on GitHub. |
| Commit | A saved snapshot of your files, with a short note. |
| Push | Uploading your commits to GitHub. |
| Actions | GitHub's automatic builders. They read the files in `.github/workflows`. |

## Step 1: install Git and tell it your name

Install Git for your system:

| System | How |
| --- | --- |
| Linux (Ubuntu, Debian) | Open a terminal and run `sudo apt install git` |
| Windows | Download from [git-scm.com](https://git-scm.com/download/win) and accept the default choices. Use the program it adds, called Git Bash, for every command in this guide. |
| Mac | Open Terminal and run `git --version`. If Git is missing, macOS offers to install it; click Install. |

Check it worked: `git --version` prints a version number.

Then tell Git who you are. Use the same email you will use for GitHub:

```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

You do this once per computer.

## Step 2: create a GitHub account and an empty repository

1. Go to [github.com](https://github.com) and choose Sign up. Confirm your email when GitHub sends the message.
2. Click the + icon at the top right, then New repository.
3. Repository name: `pyide`.
4. Choose Private (only you and people you invite) or Public (anyone can see it). Public repositories get free automatic builds without a time limit; private ones have a monthly allowance (see the last section).
5. Leave every other box empty. Do not tick Add a README, .gitignore or license: your project already has those files, and an empty repository makes the first upload simple.
6. Click Create repository.
7. On the next page, copy the address under Quick setup. It looks like `https://github.com/YOURNAME/pyide.git`. You need it in step 4.

## Step 3: sign in to GitHub from your computer

The simplest way is GitHub's own tool, called `gh`. It signs in through your web browser, so you never type a password into the terminal.

1. Install it:

| System | Command |
| --- | --- |
| Linux (Ubuntu, Debian) | `sudo apt install gh` |
| Windows | `winget install GitHub.cli` (then close and reopen Git Bash) |
| Mac | `brew install gh`, or download from [cli.github.com](https://cli.github.com) |

2. Sign in, asking for permission to upload workflow files (the automatic builds need it):

```
gh auth login --scopes workflow
```

3. Answer the questions: GitHub.com, then HTTPS, then Yes to authenticate Git, then Login with a web browser.
4. `gh` shows an 8-character code. Press Enter, paste the code on the page that opens, and click Authorize.
5. Check it worked: `gh auth status` should say you are logged in.

## Step 4: upload the PyIDE project

Open a terminal inside the `pyide_project` folder (Linux: right-click the folder, Open in Terminal. Windows: right-click inside the folder, Git Bash Here. Mac: type `cd ` in Terminal, drag the folder onto the window, press Enter). Then run these commands one at a time, replacing the address with the one you copied in step 2:

```
git init -b main
git add .
git commit -m "First version of PyIDE"
git remote add origin https://github.com/YOURNAME/pyide.git
git push -u origin main
```

| Command | What it does |
| --- | --- |
| `git init -b main` | Turns the folder into a Git project whose main line is called main. |
| `git add .` | Selects every file for the next snapshot. The `.gitignore` file keeps build leftovers out. |
| `git commit -m "..."` | Saves the snapshot with a note. |
| `git remote add origin ...` | Tells Git where your GitHub repository is. |
| `git push -u origin main` | Uploads the snapshot. |

Refresh your repository page on GitHub. You should see the folders `pyide`, `packaging`, `tests`, `templates` and `.github`, plus README.md and BUILD.md.

From now on, each change you want on GitHub takes three commands: `git add .`, then `git commit -m "what changed"`, then `git push`.

## Step 5: watch the automatic builds

Your push starts the builds by itself.

1. On your repository page, click the Actions tab.
2. Click the newest run, named Build PyIDE.
3. You will see five jobs. A yellow circle means running, a green tick means it worked, a red cross means it failed.

| Job | What it does |
| --- | --- |
| test | Runs the automatic tests on Linux. The three builds below wait for it. |
| linux-deb | Makes the Linux `.deb` installer. |
| windows | Makes the Windows setup program, then a test installs and uninstalls it on a real Windows machine. |
| macos | Makes the Mac installer and a zipped app. |
| release | Only runs when you publish a version (step 7). |

Expect roughly 10 to 20 minutes for the first run. If you leave and come back, GitHub also emails you when a run fails.

I built and tested the Linux parts and the program recipe on Linux. I could not run GitHub's Windows and Mac machines from here, so a small fix may be needed on the first run. If a job shows a red cross, click it, open the step with the red cross, and send the last 30 lines of its text to Claude.

## Step 6: download the Windows, Mac and Linux programs

When the run shows a green tick, open it and scroll to the Artifacts box at the bottom. Click a name to download a zip file, then unzip it. GitHub keeps artifacts for 90 days.

| Artifact | Contains | How to install |
| --- | --- | --- |
| PyIDE-linux-deb | `pyide_VERSION_all.deb` | `sudo apt install ./pyide_VERSION_all.deb` |
| PyIDE-windows-installer | `PyIDE-VERSION-setup.exe` | Double-click it. If Windows SmartScreen warns you, click More info, then Run anyway. |
| PyIDE-mac | `PyIDE-VERSION.pkg` and `PyIDE-mac-app.zip` | Open the `.pkg`. If macOS says it cannot check the app, open System Settings, Privacy & Security, and click Open Anyway. |

Things to know:

- The warnings appear because the programs are not signed with a paid developer certificate. They are normal for programs you build yourself.
- The Mac build is for Apple Silicon Macs (M1 and newer), not older Intel Macs.
- On a Mac, PyIDE needs Python installed from [python.org](https://www.python.org/downloads/) to run your code. The Linux and Windows installers take care of this themselves: the Windows setup downloads Python if it is missing.

## Step 7: publish a release with one command

A release gives you one tidy download page with all three installers. GitHub makes it when you push a tag, which is a label such as `v0.2.1`.

1. Choose the new version number. Change it in two files: `pyide/__init__.py` (the line `__version__ = "0.2.1"`) and `pyproject.toml` (the line `version = "0.2.1"`).
2. Save the change, then run:

```
git add .
git commit -m "Version 0.2.1"
git push
git tag v0.2.1
git push origin v0.2.1
```

3. Open the Actions tab and wait for the green ticks, including the release job.
4. Click Releases on the right side of your repository page. The new release lists the installers for everyone who can see the repository.

The tag must be the letter `v` plus the version in `pyide/__init__.py`. If they differ, the release job stops on purpose, so a wrong label never publishes. To fix that, delete the tag with `git push origin --delete v0.2.1` and `git tag -d v0.2.1`, correct the version, and tag again.

## Using the same builds for your own programs

PyIDE's own workflow builds PyIDE. For a program you write with PyIDE, use the ready-made template `templates/build-my-program.yml`. It builds a single-file program for Linux, Windows and Mac and, on a tag, publishes a release.

1. Create a new GitHub repository for the program (step 2) and put your files in it (step 4). Include a `requirements.txt` that lists the libraries your program imports, one per line. PyIDE's Packages window can save it for you.
2. Make a folder called `.github/workflows` in the program's folder and copy the template into it as `build.yml`.
3. Open `build.yml` and change the three lines under `env`:

| Setting | Meaning |
| --- | --- |
| `ENTRY` | The file that starts your program, for example `main.py`. |
| `NAME` | The name of the finished program. |
| `WINDOWED` | `"true"` if your program opens windows (no black console behind it). Keep `"false"` for programs that print text or use `input()`. |

4. Commit and push (`git add .`, `git commit -m "Add builds"`, `git push`). Open the Actions tab. The artifacts are named `NAME-linux`, `NAME-windows` and `NAME-mac`.
5. To publish a release, push a tag: `git tag v1.0.0` then `git push origin v1.0.0`.

The Linux program is built on Ubuntu 22.04 and runs on Ubuntu 22.04 or newer. After you add the repository address once with `git remote add origin ...`, the Git tab inside PyIDE can commit and push too, using the sign-in from step 3.

## Costs, limits and troubleshooting

GitHub's pricing and free allowances change, so check [your billing page](https://github.com/settings/billing) before relying on these figures. At the time of writing, builds in public repositories are free. Private repositories on the free plan get a monthly allowance of build minutes, and Windows and Mac minutes count for more than Linux minutes. Three machines per release is a small cost either way; if you run out, builds pause until the next month.

| Problem | What to do |
| --- | --- |
| `refusing to allow an OAuth App to create or update workflow` | Your sign-in lacks the workflow permission. Run `gh auth refresh --scopes workflow`, then `git push` again. |
| `failed to push some refs` | The repository was created with a README. Run `git pull origin main --rebase`, then `git push`. |
| `Repository not found` or a login error | Check the address with `git remote -v`. Run `gh auth status` to confirm you are signed in. |
| `git: command not found` on Windows | Close the window and open Git Bash again after installing Git. |
| A job has a red cross | Open it, click the step with the cross, and copy the last 30 lines to Claude. |
| The Actions tab shows nothing | Make sure the `.github/workflows` folder was pushed. It starts with a dot, so some file managers hide it. |
| Your own program's repository is full of clutter | Add a file called `.gitignore` containing the lines `.venv/`, `build/`, `dist/` and `__pycache__/`. |

To undo a mistake before pushing, ask Claude. Do not delete the `.git` folder unless you want to lose the project's history.
