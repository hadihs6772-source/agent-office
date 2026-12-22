{"title": "How to Free Up Storage on Mac (Step-by-Step Guide)", "seo_title": "How to Free Up Storage on Mac: 7 Easy Steps", "target_keyword": "how to free up storage on mac", "summary": "Learn how to safely clear system clutter, locate hidden large files, and free up gigabytes of disk space on your Mac using built-in macOS features.", "date": "2026-12-22", "category": "everyday software and computer tips", "description": "Learn how to free up storage on Mac using built-in macOS tools. Follow our step-by-step guide to clear system caches, find hidden files, and reclaim space.", "keywords": ["how to free up storage on mac", "mac storage space", "clear system data mac", "delete mac cache", "macos storage settings", "free up disk space mac"], "share_text": "Here is a clean, practical guide on how to free up storage on your Mac safely using built-in macOS features.", "hashtags": ["MacTips", "macOS", "TechTips", "MacStorage"]}
---
Learning how to free up storage on Mac is one of the most effective ways to keep your computer running smoothly and prevent system slowdowns. When your solid-state drive (SSD) fills up, macOS struggles to manage temporary memory and system tasks, leading to beachballs, app crashes, and update failures. Fortunately, you do not need to buy third-party cleanup software—macOS includes powerful built-in tools to help you locate wasted space, remove hidden junk, and clear out unnecessary files safely.

Follow this step-by-step guide to reclaim gigabytes of storage space on your Mac.

---

## Step 1: Check Your Mac's Current Storage Breakdown

Before deleting anything, inspect your drive to see exactly what is consuming space. macOS provides a visual breakdown of your drive usage divided into categories like Applications, Photos, Documents, macOS, and System Data.

### How to access storage settings on modern macOS (Ventura, Sonoma, Sequoia):
1. Click the **Apple menu ()** in the top-left corner of your screen.
2. Select **System Settings**.
3. Click **General** in the sidebar, then select **Storage** on the right.

### How to access storage settings on older macOS versions (Monterey or earlier):
1. Click the **Apple menu ()**.
2. Select **About This Mac**.
3. Click the **Storage** tab.

Wait a few seconds for the bar chart to calculate. Take note of which categories occupy the most gigabytes. If **System Data** or **Documents** take up a massive chunk, the steps below will target those specific areas.

---

## Step 2: Use Built-In macOS Storage Management Recommendations

Apple provides automated built-in utilities that make it easy to learn how to free up storage on Mac without manually searching through every folder. 

Under the **Storage** menu (System Settings > General > Storage), you will see a list of **Recommendations** directly below the main storage bar.

### Recommended built-in features to turn on:
* **Store in iCloud:** This feature moves rarely used files, photos, and messages to iCloud, keeping only light thumbnail previews on your local hard drive. The full files download automatically whenever you open them.
* **Optimize Storage:** Automatically removes watched movies and TV shows purchased from Apple TV. You can re-download them at any time.
* **Empty Trash Automatically:** Sets your Mac to permanently erase items that have been sitting in the Trash for more than 30 days.
* **Reduce Clutter:** Click the **"i" icon** or **Review Files** button next to this option. This opens an integrated file browser sorted into sections:
  * **Large Files:** Shows every file over a certain size across your drive.
  * **Downloads:** Displays items sitting in your Downloads folder.
  * **Unsupported Apps:** Lists older 32-bit apps that no longer run on modern macOS versions.
  * **File Browser:** Gives a detailed folder-by-folder view of space allocation.

Review each list inside **Reduce Clutter**, select the files you no longer need, and click **Delete** in the bottom corner.

---

## Step 3: Clear Out Your Downloads Folder and Large Attachments

The **Downloads** folder and email attachment caches are common places where disk space quietly disappears.

### Clean the Downloads folder
1. Open **Finder** and select **Downloads** from the sidebar.
2. Change the view to **List View** (press `Command + 2`).
3. Click the **Size** column header to sort files from largest to smallest.
4. Delete old software installers (files ending in `.dmg` or `.pkg`), large `.zip` archives, and outdated PDF documents.

### Remove heavy Messages and Mail attachments
Large video files and photo albums sent via Apple Messages or Mail remain stored on your drive locally.

* **For Messages attachments:** Open **System Settings > General > Storage**, scroll down to **Messages**, and click the **"i" icon**. Sort by size, select large media files, and click **Delete**.
* **For Mail attachments:** Open the **Mail app**, select **Mailbox** from the top menu, and choose **Erase Unneeded Attachments** if available, or clear old emails containing heavy files.

---

## Step 4: Find and Remove Hidden System Cache Files Safely

Cache files are temporary data created by apps and web browsers to speed up loading times. Over time, these files accumulate into tens of gigabytes of outdated junk.

Deleting user cache files is safe because your applications will automatically recreate fresh, small versions of any active caches they actually need.

### How to manually clear User Cache:
1. Open **Finder**.
2. In the top menu bar, click **Go**, then select **Go to Folder...** (or press `Command + Shift + G`).
3. Type or paste the following path into the search box and press **Enter**:
   `~/Library/Caches`
4. A folder containing dozens of subfolders will open. These folders represent temporary data saved by your installed applications.
5. Press `Command + A` to select the contents, or manually select subfolders belonging to apps you rarely use (or apps you have already uninstalled).
6. Drag the selected items to the **Trash**.

> **Important:** Do not delete the main `Caches` folder itself—only delete the items inside it. Avoid touching files in `/Library/Caches` (without the `~` tilde symbol), as that folder contains essential system-level files.

---

## Step 5: Uninstall Unused Applications and Leftover Application Data

Simply dragging an application from the **Applications** folder to the Trash often leaves behind heavy support files, caches, and preference files inside hidden library folders.

### Step 1: Remove the main application
1. Open **Finder** and click **Applications**.
2. Drag unused apps to the **Trash**, or right-click and select **Move to Trash**.

### Step 2: Remove leftover application data
To clear out hidden support files left behind by deleted applications:
1. Open **Finder** and press `Command + Shift + G`.
2. Navigate to each of the following paths one by one:
   * `~/Library/Application Support`
   * `~/Library/Containers`
3. Look for folders bearing the names of applications you have already deleted.
4. Move those leftover folders to the Trash.

---

## Step 6: Reduce System Data Bloat (Local Time Machine Snapshots)

If the **System Data** bar in your storage settings takes up a massive portion of your drive, **Time Machine local snapshots** are often the culprit.

When your Mac is set to back up with Time Machine but your external backup drive is disconnected, macOS saves temporary "local snapshots" onto your internal SSD. macOS is supposed to delete these automatically when space runs low, but they frequently build up and block free space.

### How to view and delete local Time Machine snapshots:
1. Open the **Terminal** app (press `Command + Space`, type `Terminal`, and press **Enter**).
2. Type the following command and press **Enter** to view your active local snapshots:
   `tmutil listlocalsnapshots /`
3. You will see a list of snapshot dates (for example, `com.apple.TimeMachine.2024-03-15-123456.local`).
4. To delete a specific snapshot, type the following command (replace `<date>` with the actual snapshot timestamp listed in your Terminal window) and press **Enter**:
   `sudo tmutil deletelocalsnapshots <date>`
5. Enter your Mac admin password when prompted (characters will not show on screen as you type) and press **Enter**.

### Restart your Mac to clear temporary system files
A simple system restart clears swap files (virtual memory used by RAM) and temporary system logs. If you haven't restarted your Mac in weeks, rebooting can instantly return several gigabytes of storage.

---

## Step 7: Empty the Trash and Set Up Automatic Maintenance

Files moved to the Trash still take up space on your hard drive until you permanently erase them.

### Empty all Trash locations:
1. Right-click (or two-finger tap) the **Trash icon** in your Dock and click **Empty Trash**.
2. Open the **Photos app**, click **Recently Deleted** in the left sidebar, and click **Delete All** in the top-right corner. Photos remain in this temporary folder for 30 days before deleting automatically.

### Enable automatic 30-day Trash cleanup:
1. Open **Finder**.
2. In the top menu, click **Finder > Settings** (or **Preferences**).
3. Click the **Advanced** tab.
4. Check the box next to **"Remove items from the Trash after 30 days."**

---

## Frequently asked questions

### What is 'System Data' on Mac and how do I reduce it?
System Data (formerly called "Other" storage) includes system logs, browser caches, application support files, disk images, plugins, local Time Machine snapshots, and virtual memory swap files. You can reduce System Data by clearing your user cache (`~/Library/Caches`), removing old Time Machine snapshots via Terminal, deleting leftover app support folders, and restarting your Mac to clear temporary swap files.

### Is it safe to delete files from the Mac Library folder?
It depends on which Library folder you are accessing. Deleting files inside your personal user Library (`~/Library/Caches` or `~/Library/Application Support` for uninstalled apps) is generally safe. However, modifying or deleting items in the root system Library (`/Library` or `/System/Library`) can break your operating system or prevent applications from launching. Always verify the contents of a folder before deleting it, or move items to the Trash temporarily rather than immediately deleting them permanently.

### How much free space should I always keep on my Mac SSD?
It is best practice to keep at least **15% to 20% of your total storage drive free** at all times. Solid-state drives require free space to handle wear leveling, execute macOS updates, and create dynamic virtual memory (swap space) when multi-tasking. If your free storage drops below 10%, you may experience system slowdowns, app freezing, and storage warning pop-ups.
