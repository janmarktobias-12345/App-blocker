import tkinter as tk
from tkinter import messagebox, simpledialog
import os
import psutil
import time
import threading
import subprocess

# Path to hosts file (Windows)
HOSTS_PATH = r"C:\Windows\System32\drivers\etc\hosts"
REDIRECT = "127.0.0.1"

blocked_websites = []
blocked_apps = []
running = True
timer_minutes = 0


# Expand website input into possible variations
def expand_website_variants(website: str):
    website = website.strip().lower()
    website = website.replace("https://", "").replace("http://", "").replace("www.", "")

    variants = [
        f"{website}.com",
        f"www.{website}.com",
    ]

    # show https:// variants in the GUI list (but they’re not written to hosts)
    display_variants = variants + [
        f"https://{website}.com",
        f"https://www.{website}.com",
    ]

    return variants, display_variants


# Expand app input into possible variations
def expand_app_variants(app: str):
    app = app.strip()
    base = app.replace(".exe", "")
    variants = [
        f"{base}.exe",
        f"{base.capitalize()}.exe",
        f"{base.lower()}.exe",
        f"{base.title()}.exe",
        f"Google{base.capitalize()}.exe" if "chrome" in base.lower() else f"{base}.exe"
    ]
    # Remove duplicates while preserving order
    seen = set()
    final_variants = [x for x in variants if not (x in seen or seen.add(x))]
    return final_variants


# Function to block websites
def block_websites():
    while running:
        with open(HOSTS_PATH, "r+") as file:
            content = file.read()
            for website in blocked_websites:
                if website not in content:
                    file.write(f"{REDIRECT} {website}\n")
        time.sleep(5)


# Function to block applications
def block_apps():
    while running:
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] in blocked_apps:
                    proc.kill()
                    print(f"Killed {proc.info['name']}")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        time.sleep(3)


# Function to unblock websites (clean hosts file)
def unblock_websites():
    if not blocked_websites:
        return
    with open(HOSTS_PATH, "r") as file:
        lines = file.readlines()
    with open(HOSTS_PATH, "w") as file:
        for line in lines:
            if not any(website in line for website in blocked_websites):
                file.write(line)

    # Flush DNS so changes apply immediately
    subprocess.run("ipconfig /flushdns", shell=True)


# Timer function
def timer_countdown(minutes):
    global running
    seconds = minutes * 60
    while seconds > 0 and running:
        mins, secs = divmod(seconds, 60)
        timer_label.config(text=f"Time left: {mins:02d}:{secs:02d}")
        time.sleep(1)
        seconds -= 1

    # When timer expires → stop blocking & unblock
    running = False
    unblock_websites()

    # Clear lists in GUI
    blocked_websites.clear()
    blocked_apps.clear()
    update_lists()

    messagebox.showinfo("Time's Up", "Blocking stopped. Websites and apps unblocked.")
    root.quit()


# Update the GUI lists
def update_lists():
    website_listbox.delete(0, tk.END)
    app_listbox.delete(0, tk.END)
    for site in blocked_websites:
        website_listbox.insert(tk.END, site)
    for app in blocked_apps:
        app_listbox.insert(tk.END, app)


# GUI functions
def add_website():
    user_input = simpledialog.askstring("Block Website", "Enter website (example: instagram):")
    if user_input:
        variants, display_variants = expand_website_variants(user_input)
        for v in variants:
            if v not in blocked_websites:
                blocked_websites.append(v)
        for v in display_variants:
            if v not in blocked_websites:
                blocked_websites.append(v)

        update_lists()
        messagebox.showinfo("Website Blocked", f"Added variations:\n\n" + "\n".join(display_variants))


def add_app():
    user_input = simpledialog.askstring("Block Application", "Enter app name (example: chrome):")
    if user_input:
        variants = expand_app_variants(user_input)
        for v in variants:
            if v not in blocked_apps:
                blocked_apps.append(v)

        update_lists()
        messagebox.showinfo("Application Blocked", f"Added variations:\n\n" + "\n".join(variants))


def start_blocking():
    global running, timer_minutes
    running = True

    # Ask for timer
    timer_minutes = simpledialog.askinteger("Set Timer", "Enter blocking duration (minutes):", minvalue=1)
    if not timer_minutes:
        return

    # Start blocking threads
    threading.Thread(target=block_websites, daemon=True).start()
    threading.Thread(target=block_apps, daemon=True).start()
    threading.Thread(target=timer_countdown, args=(timer_minutes,), daemon=True).start()

    messagebox.showinfo("Started", f"Blocking started for {timer_minutes} minutes.")


# GUI Setup
root = tk.Tk()
root.title("Website & App Blocker")
root.geometry("400x500")

# Buttons
tk.Button(root, text="Add Website", command=add_website).pack(pady=5)
tk.Button(root, text="Add Application", command=add_app).pack(pady=5)
tk.Button(root, text="Start Blocking (with Timer)", command=start_blocking).pack(pady=10)

# Timer label
timer_label = tk.Label(root, text="Timer: Not started", font=("Arial", 12))
timer_label.pack(pady=10)

# Blocked websites list
tk.Label(root, text="Blocked Websites:").pack()
website_listbox = tk.Listbox(root, height=8, width=50)
website_listbox.pack(pady=5)

# Blocked apps list
tk.Label(root, text="Blocked Applications:").pack()
app_listbox = tk.Listbox(root, height=8, width=50)
app_listbox.pack(pady=5)

root.mainloop()