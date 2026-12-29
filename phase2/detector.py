# a library to pause the script and save CPU power
import time
# a library to interact with the Operating System and file system
import os
# a library to run background system commands like GUI popups
import subprocess
# a module to get the exact time for our forensic logs
from datetime import datetime

# a list of the specific high-risk folders our EDR will protect
TARGET_DIRS = [
    # dynamically gets the Home directory of the current user so the path never breaks
    os.path.expanduser("~/Desktop/nukeMe"),
    os.path.expanduser("~/Documents/Vault"),
    os.path.expanduser("~/Downloads/Secure")
]

# a function to push native Ubuntu notifications to the screen
def trigger_ui_popup(target_file, zone):
    # sets the text that will appear in the alert
    title = "CRITICAL: Ransomware Blocked!"
    message = f"Threat Neutralized in {zone}!\nTarget Protected: {target_file}"
    # start error handling just in case the desktop environment is glitching
    try:
        # runs the notify-send tool with maximum urgency for 5 seconds
        subprocess.run(["notify-send", "-u", "critical", "-t", "5000", title, message])
    # ignores errors so a failed GUI popup doesn't crash the entire defense shield
    except Exception:
        pass

# a function to permanently record neutralized threats
def log_defense_action(target_file, zone):
    # formats the exact current time for the record
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # the exact text that will be written into the text file
    log_entry = f"[{timestamp}] THREAT NEUTRALIZED | Zone: {zone} | Target: {target_file}\n"
    
    # an absolute path to guarantee the background service always drops the file on the Desktop
    log_path = os.path.expanduser("~/Desktop/defense_log.txt")
    # opens the log file in append mode ("a") so we don't overwrite older records
    with open(log_path, "a") as log:
        log.write(log_entry)

# the main entry point where the script starts running
if __name__ == "__main__":
    print("[*] Initializing Multi-Zone Active Polling EDR...")
    
    # a loop to make sure all our bait folders actually exist before we scan them
    for directory in TARGET_DIRS:
        # safely creates the protected folders if they are missing so the script doesn't crash
        os.makedirs(directory, exist_ok=True)
        print(f"  -> Armed Zone: {directory}")

    # start error handling for safe manual shutdowns
    try:
        # starts an infinite loop to keep the shield running forever in the background
        while True:
            # a loop that goes through each of our protected folders
            for current_zone in TARGET_DIRS:
                # takes a snapshot of all the files currently sitting inside the folder
                current_files = os.listdir(current_zone)
                
                # a loop to check every single file in that snapshot
                for file in current_files:
                    
                    # the exact Indicator of Compromise (IoC) that triggers the kinetic strike
                    if file.endswith(".sss"):
                        
                        # sends a native SIGKILL command to the Linux kernel to instantly destroy the ransomware processes
                        os.system("pkill -9 -f encryptTarget")
                        os.system("pkill -9 -f main.py")
                        
                        # extracts just the folder name for a cleaner log output
                        zone_name = os.path.basename(current_zone)
                        
                        # calls our custom telemetry functions
                        trigger_ui_popup(file, zone_name)
                        log_defense_action(file, zone_name)
                        
                        # deletes the partially encrypted garbage file to clean the battlefield
                        os.remove(os.path.join(current_zone, file))
                        
                        # exits the file loop immediately to start a fresh scan since the threat is dead
                        break
                        
            # an OS yield that pauses the script for 10 milliseconds to completely prevent 100% CPU usage
            time.sleep(0.01)
            
    # safe shutdown if someone manually presses Ctrl+C in the terminal
    except KeyboardInterrupt:
        print("\n[*] Shutting down defense.")
