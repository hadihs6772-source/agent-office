{"title": "How to Back Up Your iPhone to a Mac (Step by Step)", "seo_title": "How to Back Up iPhone to Mac: Complete Step-by-Step Guide", "target_keyword": "how to back up iphone to mac", "summary": "Learn how to create a secure, complete local backup of your iPhone on any Mac using Finder or iTunes, including encrypted backups for saved passwords and health data.", "date": "2026-12-16", "category": "everyday software and computer tips", "description": "Learn how to back up iPhone to Mac step by step using Finder or iTunes. Secure your passwords and health data locally without paying for iCloud storage.", "keywords": ["how to back up iphone to mac", "back up iphone to mac", "iphone mac backup finder", "encrypted iphone backup", "local iphone backup"], "share_text": "Here is a clear, step-by-step guide on how to back up your iPhone to a Mac using Finder or iTunes to keep a complete local copy of your data.", "hashtags": ["iPhoneBackup", "AppleTips", "MacTips", "DataBackup", "iOS"]}
---
To back up your iPhone to a Mac, connect your device to your computer with a USB cable, open Finder (or iTunes on older macOS versions), and select your device from the sidebar. Choose the option to back up all your data to the Mac, and click **Back Up Now**. This creates a complete, local copy of your device directly on your Mac's internal drive without using any iCloud storage. 

Learning how to back up iPhone to Mac gives you full ownership over your personal data, avoids monthly cloud storage fees, and provides an instant recovery point if your phone is lost, damaged, or upgraded. Here is the complete step-by-step process to create, encrypt, and manage local iPhone backups on your Mac.

---

## Requirements Before You Begin

Before starting your backup, make sure you have the proper hardware and enough free disk space.

* **A compatible cable:** Use an official Apple or MFi-certified USB-to-Lightning cable (for iPhone 14 and earlier) or a USB-C to USB-C cable (for iPhone 15 and newer). If your Mac only has USB-C ports and your cable is USB-A, you will need a reliable USB-C to USB-A adapter.
* **Adequate Mac storage:** A local backup matches the size of the data stored locally on your iPhone (excluding cloud-synced items like iCloud Photos if optimization is turned on). If your iPhone uses 60 GB of storage, make sure your Mac has at least 60 GB to 70 GB of available space.
* **Your iPhone passcode:** You must enter your device passcode to authorize the connection between the phone and the Mac.
* **macOS compatibility:** 
  * If your Mac runs **macOS Catalina (10.15) or later**, device backups are built directly into **Finder**.
  * If your Mac runs **macOS Mojave (10.14) or earlier**, you will use **iTunes**.

---

## Step 1: Connect Your iPhone and Pair It with Your Mac

1. Plug one end of the cable into your iPhone and the other end directly into an available port on your Mac. Avoid using unpowered USB hubs, as they can cause intermittent disconnections during large data transfers.
2. Unlock your iPhone screen using your passcode, Face ID, or Touch ID.
3. If an alert appears on your iPhone asking **"Trust This Computer?"**, tap **Trust**.
4. Enter your iPhone passcode when prompted. This establishes a secure pairing cryptographic key between your phone and your computer.

---

## Step 2: Locate Your iPhone in Finder (macOS Catalina and Newer)

Apple replaced iTunes with Finder-based device management starting in macOS Catalina. If your Mac is reasonably up to date, you do not need to download any extra software.

1. Click the **Finder** icon (the two-toned smiling face) in your Mac's Dock.
2. In the Finder sidebar on the left, look under the **Locations** section.
3. Click on your iPhone's name.

```
Finder Sidebar
├── Favorites
├── iCloud
└── Locations
    ├── Macintosh HD
    └── [Your Name]'s iPhone  <-- Click here
```

4. If this is the first time you have connected the iPhone to this Mac, you may see a prompt in the main Finder window asking you to trust the device. Click the blue **Trust** button.

*Tip: If your iPhone does not show up in the sidebar, open Finder, click **Finder** in the top menu bar, select **Settings** (or **Preferences**), choose the **Sidebar** tab, and ensure that **CDs, DVDs, and iOS Devices** is checked.*

---

## Alternative: Backing Up with iTunes on Older macOS Versions

If your Mac runs macOS Mojave (10.14) or an earlier version, Apple's media manager—iTunes—handles all local backups.

1. Connect your iPhone to your Mac using the USB cable.
2. Open **iTunes**.
3. Look for a small **iPhone icon** located near the top-left corner of the iTunes window, next to the media drop-down menu (Music, Movies, TV Shows).
4. Click the iPhone icon to open the **Summary** screen.
5. In the **Backups** section in the center of the window, you will find your backup options, identical to the options available in modern Finder.

---

## Why You Should Enable Encrypted Backups

When configuring your backup, you will see an option labeled **Encrypt local backup**. Leaving this option unchecked creates a basic backup, but turning it on is strongly recommended for two critical reasons:

1. **Complete Data Transfer:** An unencrypted backup skips sensitive data for security reasons. It will **not** save your saved passwords, Wi-Fi network credentials, call history, Apple Health data, or HomeKit configurations. An **encrypted backup** includes all of this data, meaning a restored phone will retain your health tracking and network logins automatically.
2. **Security:** Encrypting the backup scrambles the data on your Mac's drive. Even if someone gains physical access to your Mac's file system, they cannot read your personal iPhone data without your backup password.

### Important Password Warning

When you check **Encrypt local backup**, Finder will prompt you to create a password. 

> **Crucial:** Store this password in a secure password manager or write it down in a safe location. If you lose or forget this password, **there is no way to recover or restore that backup**. Apple support cannot reset it or bypass the encryption for you.

---

## Initiating the Backup and Verifying It Completed Successfully

Once your settings are configured, you can start the backup process.

### How to Back Up Your iPhone to a Mac Using Finder

1. In the Finder window for your iPhone, select the **General** tab at the top.
2. Under the **Backups** section, select the radio button that says:  
   **"Back up all of the data on your iPhone to this Mac."**
3. Check the box for **"Encrypt local backup"** and set a memorable password (or enter your existing backup password if you have used this feature previously).
4. Click the **Back Up Now** button on the right side.

```
+-------------------------------------------------------------+
| Backups                                                     |
|                                                             |
| ( ) Back up the most important data on your iPhone to iCloud|
| (•) Back up all of the data on your iPhone to this Mac      |
|                                                             |
| [✓] Encrypt local backup                                    |
|                                                             |
| [ Manage Backups... ]                    [ Back Up Now ]    |
+-------------------------------------------------------------+
```

5. Keep your iPhone connected. A circular progress indicator will appear next to your iPhone's name in the sidebar, and a progress bar will display at the bottom of the Finder window.

### Verifying the Backup

Initial backups can take anywhere from 10 minutes to over an hour depending on the amount of data on your phone and the speed of your connection. Once the progress bar disappears, confirm that the backup finished:

1. Look under the **General** tab in Finder.
2. Check the text beneath the backup controls: it should now say **"Last backup to this Mac: Today at [Time]"**.
3. To confirm file integrity, click the **Manage Backups...** button. A window will display a list of all existing device backups, showing the device name, date, timestamp, and a padlock icon (confirming encryption).

---

## How to View, Manage, and Delete Old Backups to Save Mac Storage

Because full phone backups consume significant hard drive space, you may periodically want to remove old backups from previous phones.

### Deleting a Backup via Finder

1. Open **Finder** and select your iPhone from the sidebar.
2. In the **General** tab, click **Manage Backups...**.
3. Highlight the backup you want to remove.
4. Click **Delete Backup** at the bottom left of the sheet, then confirm when prompted.
5. Click **OK**.

### Locating the Raw Backup Folder

If you need to archive a backup to an external hard drive, you can access the directory directly:

1. In the **Manage Backups** window, right-click (or Control-click) a specific backup.
2. Select **Show in Finder**.
3. A folder named with a long string of letters and numbers (the device's Unique Device Identifier or UDID) will appear inside the `MobileSync/Backup` directory.

*Note: Do not rename, edit, or extract individual files inside this folder directly. Altering the folder structure or file names can corrupt the entire backup database, making it impossible to restore through Finder.*

---

## Troubleshooting: What to Do If Your Mac Does Not Recognize Your iPhone

If your iPhone does not show up when plugged into your Mac, work through these standard troubleshooting steps:

* **Inspect the Cable and Port:** Switch to a different port on your Mac. If you are using a third-party cable, switch to an original Apple cable. Dirt, lint, or damaged connector pins often interrupt data transfers even if the phone shows that it is charging.
* **Restart Both Devices:** Perform a normal reboot on your Mac (Apple menu > **Restart**) and restart your iPhone. This clears stalled system processes like `usbmuxd` (the background service that manages iOS-to-Mac USB connections).
* **Reset Privacy and Location Permissions:** If the "Trust This Computer" prompt does not appear or was dismissed accidentally, open your iPhone's **Settings** app, tap **General** > **Transfer or Reset iPhone** > **Reset** > **Reset Location & Privacy**. Enter your passcode. When you reconnect the cable, the "Trust" prompt will reappear.
* **Check System Information:** Hold down the **Option** key on your Mac, click the **Apple menu** in the top-left corner, and select **System Information**. Under the **Hardware** list on the left, click **USB**. If your iPhone appears in the USB device tree, the Mac physically detects the hardware, pointing to a software or permission issue rather than a broken port.

---

## Frequently asked questions

### Does backing up an iPhone to a Mac take up iCloud storage?
No. Backing up to a Mac creates a local copy that is stored directly on your computer's internal storage drive. It does not use any of your allocated iCloud storage space and works even if you do not have an active iCloud subscription.

### Why does my Mac ask for a password to restore an encrypted backup?
When you turn on the "Encrypt local backup" setting, your Mac secures the backup files using encryption to protect passwords, health data, and sensitive settings. You must enter the specific password created when encryption was first enabled to decrypt and restore those files onto an iPhone.

### Where are iPhone backups stored locally on a Mac?
Backups are stored in your user Library directory at the following path:  
`~/Library/Application Support/MobileSync/Backup/`  
You can reach this folder by opening Finder, pressing **Command + Shift + G**, pasting the path into the search field, and pressing **Return**.

### Can I back up my iPhone to a Mac wirelessly without a cable?
Yes, but you must complete the first backup using a USB cable. Afterward, select your iPhone in Finder, scroll to the **Options** section on the General tab, and check the box labeled **"Show this iPhone when on Wi-Fi"**. As long as your Mac and iPhone are connected to the same local Wi-Fi network, your phone will appear in the Finder sidebar wirelessly for future backups.
