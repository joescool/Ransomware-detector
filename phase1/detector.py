# a library for time functions
import time
# a library to interact with the Operating System
import os
# a library to interact with Linux kernel to see (Process IDs) and what files are open
import psutil
# a module for timestamps for the forensic log function
from datetime import datetime
# a class for watching a specific folder
from watchdog.observers import Observer
# a class for handling file events 
from watchdog.events import FileSystemEventHandler

# The Forensic Logger function
def log_defense_action(pid, name, target_file):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] THREAT NEUTRALIZED | Process: {name} (PID: {pid}) | Target: {target_file}\n"
    with open("defense_log.txt", "a") as log:
        log.write(log_entry)

# a new class that inherits all the file watching abilities from the watchdog library
class RansomwareDetector(FileSystemEventHandler):
    # the watchdog library runs this exact function when it detects an IN_MODIFY kernel event
    def on_modified(self, event):
        # a Filter that ignore .swp which are temporary harmless files and not folders (only files) 
        if not event.is_directory and not event.src_path.endswith('.swp'):
            # gives us the file name 
            target_filename = os.path.basename(event.src_path)
            
            # output that watchdog saw the file change
            print(f"\n[*] File modification detected: {target_filename}")
            print("[*] Scanning process table for attacker PID...")
            # a boolean flag to track if it caught the attacker or if they were too fast
            pid_found = False
            
            # a loop that go through every single running program in the Linux process table
            for proc in psutil.process_iter(['pid', 'name']):
                # start error handling because processes might close while we are scanning them
                try:
                    # a loop that go through all files currently held open by this specific process
                    for item in proc.open_files():
                        # Checks if our bait file is inside the process absolute path
                        if target_filename in item.path:
                            # Grabs the exact Process ID (PID) and name to target
                            pid = proc.info['pid']
                            name = proc.info['name']
                            print(f"[!] ALERT: Process '{name}' (PID: {pid}) is attacking!")
                            
                            # gives the PID to psutil to target that specific process   
                            p = psutil.Process(pid)
                            # the action Sends the SIGKILL command to terminate the ransomware/target
                            p.kill() 
                            print(f"[+] DEFENSE SUCCESS: Process {pid} terminated.")
                            
                            # a Call to our custom logging function to record the action   
                            log_defense_action(pid, name, target_filename)
                            print("[*] Action recorded in defense_log.txt")
                            # Updates the flag since it got caught 
                            pid_found = True
                            # Exits the loop immediately to save CPU power since the threat is dead
                            return 
                            
                # Ignores errors for protected system files or processes that closed during the scan
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    continue
            
            # If the scan finishes and the process already closed the file
            if not pid_found:
                print("[-] Warning: File handle closed before PID could be captured (Action too fast).")

# Environment Setup
# Gets the full absolute path from the root of the hard drive to the target folder
path = os.path.abspath("./Honeyfolder")
# Creates the watcher object that runs in the background 
observer = Observer()
# Gives the watcher our custom logic and target path and ignores sub folders (recursive=False)
observer.schedule(RansomwareDetector(), path, recursive=False)
# Turns the background watcher on
observer.start()

print(f"DEFENSE ACTIVE: Monitoring {path}...")
# Starts an infinite loop to keep the main script alive while the observer(watcher) runs in the background
try:
    while True:
        # stops for 1 second per loop so it doesn't max out the computer CPU
        time.sleep(1)
# Safe shutdown if we press Ctrl+C (Keyboard Interrupt) in the terminal
except KeyboardInterrupt:
    observer.stop()
# Merges the background thread safely so the script closes without breaking the VM (because of infinite loops) 
observer.join()
