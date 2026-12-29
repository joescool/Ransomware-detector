# WannaLaugh EDR Defense

A lightweight, Python-based ransomware detection and response tool for Ubuntu, built in two phases:

- **Phase 1 (midterm):** a honeyfolder watcher that uses kernel file events to find and kill the process tampering with bait files.
- **Phase 2:** a multi-zone, active-polling EDR that watches protected folders for a ransomware Indicator of Compromise (IoC), kills the ransomware processes, alerts the user, logs the event and starts automatically at login.

> ⚠️ **Lab use only.** This project was built and tested against live ransomware samples inside an isolated Ubuntu virtual machine. Never run the attack tests on a host machine or a networked system.

---

## Table of Contents

1. [Repository Structure](#repository-structure)
2. [Requirements](#requirements)
3. [Phase 1: Honeyfolder Detector](#phase-1-honeyfolder-detector)
4. [Phase 2: Multi-Zone Active Polling EDR](#phase-2-multi-zone-active-polling-edr)
5. [Forensic Log Format](#forensic-log-format)
6. [Known Limitations](#known-limitations)

---

## Repository Structure

```
.
├── phase1/
│   ├── generate_test.py        # Creates the Honeyfolder with 20 bait files
│   ├── detector.py             # Watchdog-based detector (event-driven)
│   └── test_command.txt        # One-line simulated attack
├── phase2/
│   ├── detector.py             # Multi-zone polling EDR
│   └── edr-defense.desktop     # GNOME autostart entry
├── FC382-Project_Report_Group-20 1.docx     # Project report
├── FC382-Project_Group-20.pptx              # Presentation
└── Screen Recording 2026-06-02 134031.mp4   # Demo recording
```

Both phases have a file called `detector.py`, so keep them in separate folders.

---

## Requirements

| Requirement | Used in | Install |
|---|---|---|
| Ubuntu (tested in a VM, GNOME desktop) | Both | — |
| Python 3 | Both | `sudo apt install python3 python3-pip` |
| `watchdog` | Phase 1 | `pip install watchdog` |
| `psutil` | Phase 1 | `pip install psutil` |
| `notify-send` (libnotify) | Phase 2 | `sudo apt install libnotify-bin` |

Phase 2 uses only the Python standard library (`os`, `time`, `subprocess`, `datetime`).

---

## Phase 1: Honeyfolder Detector

### How it works

1. `generate_test.py` creates a folder named `Honeyfolder` and fills it with 20 bait files: `sensitive_file_1.txt` to `sensitive_file_10.txt` and `sensitive_file_1.docx` to `sensitive_file_10.docx`. (The `.docx` files are plain text with a `.docx` name; they exist only as bait.)
2. `detector.py` uses the `watchdog` library to subscribe to Linux `IN_MODIFY` events on `Honeyfolder` (non-recursive).
3. When a bait file is modified (ignoring folders and `.swp` editor swap files), the detector:
   - walks the full process table with `psutil.process_iter()`,
   - checks every process's open file handles for the modified file,
   - sends **SIGKILL** to the process holding it open,
   - writes an entry to `defense_log.txt` including the attacker's PID and process name.
4. If the attacker already closed the file before the scan reached it, the detector prints a warning that the action was too fast to attribute.

### Usage

```bash
cd phase1

# 1. Create the bait folder
python3 generate_test.py

# 2. Start the detector (terminal 1)
python3 detector.py

# 3. Simulate an attack (terminal 2)
python3 -c "import time; f=open('Honeyfolder/sensitive_file_1.txt', 'w'); f.write('attack'); time.sleep(5); f.close()"
```

The test command opens a bait file, writes to it and then holds the handle open for 5 seconds, which gives the detector time to find it in the process table.

**Expected output (terminal 1):**

```
DEFENSE ACTIVE: Monitoring /path/to/Honeyfolder...

[*] File modification detected: sensitive_file_1.txt
[*] Scanning process table for attacker PID...
[!] ALERT: Process 'python3' (PID: 12345) is attacking!
[+] DEFENSE SUCCESS: Process 12345 terminated.
[*] Action recorded in defense_log.txt
```

Press `Ctrl+C` to stop the detector cleanly.

---

## Phase 2: Multi-Zone Active Polling EDR

Phase 1 relies on catching the attacker while it still has the file open. Real ransomware works quickly and closes handles fast, so Phase 2 changes strategy: instead of attributing a PID, it watches for the **artifact the ransomware leaves behind** and kills the ransomware by name.

### Protected zones

The EDR creates these folders if they don't already exist and watches them:

| Zone | Path |
|---|---|
| nukeMe | `~/Desktop/nukeMe` |
| Vault | `~/Documents/Vault` |
| Secure | `~/Downloads/Secure` |

### Detection and response loop

Every **10 ms** the EDR lists the files in each zone. If any file ends in **`.sss`** (the extension the tested ransomware gives to encrypted files), it:

1. **Kills** the ransomware processes with SIGKILL:
   ```bash
   pkill -9 -f encryptTarget
   pkill -9 -f main.py
   ```
2. **Alerts** the user with a critical desktop notification (`notify-send`, shown for 5 seconds):
   > **CRITICAL: Ransomware Blocked!**
   > Threat Neutralized in *zone*! Target Protected: *file*
3. **Logs** the event to `~/Desktop/defense_log.txt`.
4. **Deletes** the partly encrypted `.sss` file.
5. Moves on to a fresh scan.

### The heavy canary file

```bash
head -c 100M </dev/urandom > ~/Desktop/nukeMe/000_heavy_canary.txt
```

This creates a 100 MB file of random data in the `nukeMe` zone. The `000_` prefix puts it first in alphabetical order, so ransomware that works through files in order hits it first. Encrypting 100 MB takes the ransomware much longer than a small file, and the `.sss` output appears while it works. That gives the 10 ms poller a wide window to detect and kill the process before it reaches the real files.

### Running it manually

```bash
cd phase2
python3 detector.py
```

```
[*] Initializing Multi-Zone Active Polling EDR...
  -> Armed Zone: /home/test1/Desktop/nukeMe
  -> Armed Zone: /home/test1/Documents/Vault
  -> Armed Zone: /home/test1/Downloads/Secure
```

Press `Ctrl+C` to stop.

### Running it automatically at login

`edr-defense.desktop` is a GNOME autostart entry that launches the EDR in the background at every login, 5 seconds after the desktop session starts (so the notification system is ready).

```bash
# 1. Put detector.py where the autostart entry expects it
cp phase2/detector.py ~/Desktop/detector.py

# 2. Install the autostart entry
mkdir -p ~/.config/autostart
cp phase2/edr-defense.desktop ~/.config/autostart/

# 3. Log out and back in
```

The `Exec` line uses the absolute path `/home/test1/Desktop/detector.py`. If your username isn't `test1`, edit that line to match your home folder.

To check that it's running:

```bash
pgrep -af detector.py
```

To disable it, delete `~/.config/autostart/edr-defense.desktop` or set `X-GNOME-Autostart-enabled=false`.

---

## Forensic Log Format

**Phase 1** (`defense_log.txt` in the working folder):

```
[2026-12-08 11:01:42] THREAT NEUTRALIZED | Process: python3 (PID: 12345) | Target: sensitive_file_1.txt
```

**Phase 2** (`~/Desktop/defense_log.txt`):

```
[2026-12-08 11:01:42] THREAT NEUTRALIZED | Zone: nukeMe | Target: 000_heavy_canary.txt.sss
```

Both loggers append, so earlier records are kept.

---

## Known Limitations

These are worth knowing if the project is extended or used outside the lab:

- **Phase 1 race condition.** Detection depends on the attacker still holding the file open during the process-table scan. Fast attackers that open, write and close immediately are reported as "too fast" and are not stopped.
- **Phase 1 name matching.** Matching uses `target_filename in item.path`, so a different file whose path contains the same name (for example a copy elsewhere on disk) could cause the wrong process to be killed.
- **Signature-based detection (Phase 2).** Detection relies on the `.sss` extension and the process names `encryptTarget` and `main.py`, which match the specific sample tested. Ransomware with a different extension or process name won't be caught.
- **Broad kill rule.** `pkill -9 -f main.py` kills *any* process whose command line contains `main.py`, including harmless Python projects.
- **Detection happens after encryption starts.** The first `.sss` file means at least one file has already been touched. The heavy canary is there to make sure the file sacrificed is the decoy.
- **Top-level only.** Neither phase watches subfolders inside the protected zones.
- **Polling cost.** Scanning every 10 ms is light but not free; a long-running deployment may want an event-driven approach (like Phase 1's `watchdog`) combined with Phase 2's IoC logic.
- **Same-user process.** The EDR runs as the logged-in user, so it can only kill processes owned by that user and can itself be killed by the same malware.
- **Hard-coded path.** The autostart entry assumes the user is `test1`.
