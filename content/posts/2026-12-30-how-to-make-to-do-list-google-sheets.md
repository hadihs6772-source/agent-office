{"title": "How to Make a To-Do List in Google Sheets Step by Step", "seo_title": "How to Make a To Do List in Google Sheets (Step-by-Step)", "target_keyword": "how to make a to do list in google sheets", "summary": "Build a clean, reusable to-do list in Google Sheets with clickable checkboxes, priority dropdowns, and automatic strikethrough formatting.", "date": "2026-12-30", "category": "practical productivity", "description": "Learn how to make a to do list in Google Sheets with clickable checkboxes, priority dropdowns, and automatic strikethroughs in this step-by-step guide.", "keywords": ["how to make a to do list in google sheets", "google sheets to-do list", "google sheets task tracker", "conditional formatting checkboxes google sheets", "google sheets data validation dropdown"], "share_text": "A practical, step-by-step guide to building a custom to-do list in Google Sheets with checkboxes, priority dropdowns, and overdue task alerts.", "hashtags": ["GoogleSheets", "Productivity", "TaskManagement", "Spreadsheets"]}
---
Learning how to make a to-do list in Google Sheets takes only a few minutes and gives you a customizable, interactive task tracker that updates in real time across all your devices. By combining native tools like interactive checkboxes, dropdown status chips, and conditional formatting, you can build a system that strikes out finished items and warns you about overdue deadlines. 

Follow this step-by-step guide to build a clean, reliable to-do list from scratch.

---

## Setting Up Your Core Task Columns

To begin, open a fresh spreadsheet by navigating to [sheets.new](https://sheets.new) in your web browser. A great task list balances simplicity with enough detail to keep your projects organized. 

### 1. Label your header row
Click into cell **A1** and label the first row across columns A through F with the following headers:
* **A1:** Done
* **B1:** Task Description
* **C1:** Category
* **D1:** Priority
* **E1:** Due Date
* **F1:** Notes

### 2. Style and freeze the header
A frozen header row stays visible at the top of your screen as you scroll down through dozens of tasks:
1. Highlight row 1 by clicking the number **1** on the far-left margin.
2. Make the text bold (**Ctrl + B** on Windows or **Cmd + B** on Mac).
3. Choose a subtle background fill color (such as a light gray or muted blue) using the **Fill color** paint bucket icon on the toolbar.
4. Pin the row in place by clicking **View > Freeze > 1 row**.

### 3. Adjust your column widths
Double-click the divider lines between the column letters at the top of the grid to automatically fit text, or drag them manually:
* Keep column **A (Done)** narrow, just wide enough for a checkbox.
* Expand column **B (Task Description)** wide enough to read a full sentence comfortably.
* Set moderate widths for **Category**, **Priority**, and **Due Date**.

---

## Adding Interactive Checkboxes for Quick Completion

Google Sheets features built-in checkboxes that toggle between `TRUE` (when checked) and `FALSE` (when unchecked). These values make it easy to trigger automatic strike-throughs and completion counters.

### How to insert checkboxes:
1. Click and drag to select cells **A2 through A50** (or as far down as you expect your list to go).
2. Go to the top menu and select **Insert**.
3. Click **Checkbox**.

You will now see clickable boxes in column A. When clicked, you can see in the formula bar that the cell value changes from `FALSE` to `TRUE`.

---

## Creating Dropdown Menus for Task Status and Priority

Dropdown chips keep your entries consistent, preventing typos and making filtering much easier. We will create two dropdown columns: one for **Priority** and one for **Category**.

### Setting up the Priority dropdown
1. Select the range **D2:D50**.
2. Click **Data > Data validation > Add rule**.
3. In the Data validation rules sidebar on the right, ensure the **Criteria** dropdown is set to **Dropdown**.
4. Enter your priority levels into the option fields:
   * **High** (assign a soft red background color)
   * **Medium** (assign a soft yellow background color)
   * **Low** (assign a soft blue or gray background color)
5. Under **Advanced options**, select **Chip** as the display style for a modern look, or **Arrow** for a classic spreadsheet style.
6. Click **Done**.

### Setting up the Category dropdown
1. Select **C2:C50**.
2. Click **Data > Data validation > Add rule**.
3. Enter your common categories or work areas (e.g., *Work*, *Personal*, *Admin*, *Errands*).
4. Assign distinct colors to each category to make them easy to scan.
5. Click **Done**.

---

## Setting Up Conditional Formatting to Cross Off Completed Tasks

To get that satisfying feeling of crossing items off your list, you can use conditional formatting. When you tick a checkbox in column A, the corresponding row will automatically dim and display a strikethrough line.

### Step-by-step strikethrough rule:
1. Highlight the task area from cell **B2 to F50**. (Leave column A unselected so the checkbox itself remains clean).
2. Click **Format > Conditional formatting** from the top menu.
3. In the sidebar under **Apply to range**, confirm it says `B2:F50`.
4. Under **Format rules**, open the **Format cells if...** dropdown and scroll to the bottom to select **Custom formula is**.
5. In the formula box, enter:
   ```text
   =$A2=TRUE
   ```
   *(The dollar sign `$` is critical here: it locks the evaluation to Column A while applying the style across columns B through F of that row).*
6. Under **Formatting style**, click the **Strikethrough** button (**S** with a line through it).
7. Change the text color to a medium gray, and optionally change the cell fill to a very light gray or leave it transparent.
8. Click **Done**.

Now, when you check any box in column A, the entire row from column B through F will strike through immediately.

---

## Adding Due Dates and Highlighting Overdue Items

Tracking deadlines is much easier when your sheet alerts you to dates that have already passed or are approaching today.

### 1. Format the date column
First, ensure Google Sheets recognizes your dates correctly:
1. Highlight cells **E2 through E50**.
2. Click **Format > Number > Date**.

### 2. Highlight overdue tasks
You can add another conditional formatting rule to flag tasks that are past their deadline and not yet completed.

1. Highlight **E2:E50**.
2. Click **Format > Conditional formatting**.
3. Click **Add another rule**.
4. Set **Format cells if...** to **Custom formula is**.
5. Enter the following formula:
   ```text
   =AND(E2<TODAY(), A2=FALSE, ISDATE(E2))
   ```
   *Explanation:* This checks three conditions:
   * `E2<TODAY()` checks if the date is in the past.
   * `A2=FALSE` ensures the task is not already finished.
   * `ISDATE(E2)` prevents empty cells from being flagged as overdue.
6. Set the formatting style to a soft red text color or pale red background.
7. Click **Done**.

### 3. Highlight tasks due today (optional)
To see what needs your attention right now:
1. With **E2:E50** selected, click **Add another rule**.
2. Under **Format cells if...**, choose **Date is** from the preset list.
3. In the secondary dropdown, pick **today**.
4. Set the formatting style to a soft yellow or orange fill.
5. Click **Done**.

---

## Sorting and Filtering Your List to Focus on Today's Tasks

As your list grows, older items and finished tasks can clutter your view. Filters allow you to hide finished items temporarily or arrange tasks by deadline.

### Turning on filters
1. Click the top-left empty square above row 1 and to the left of column A (or press **Ctrl + A** / **Cmd + A**) to select the active sheet.
2. Click **Data > Create a filter** (or click the funnel icon on the toolbar).
3. Dark green inverted triangles will appear in each header cell.

### Common ways to filter and sort:
* **Hide completed tasks:** Click the filter icon in cell **A1 (Done)**, uncheck `TRUE`, and click **OK**. Your checked tasks will vanish from view. To view them again, recheck `TRUE`.
* **Sort by upcoming deadline:** Click the filter icon in cell **E1 (Due Date)** and select **Sort A → Z**. Your nearest due dates will move to the top.
* **Filter by priority:** Click the filter icon in cell **D1 (Priority)**, click **Clear**, and check only **High** to view critical items.

> **Tip:** If you share the spreadsheet with colleagues, use **Data > Filter views > Create new filter view**. Filter views allow you to sort and hide rows for yourself without changing what your teammates see on their screens.

---

## Tips for Keeping Your Google Sheets To-Do List Lightweight

Google Sheets is capable of complex calculations, but to-do lists work best when they stay fast, responsive, and clutter-free.

* **Trim unused rows and columns:** A default Google Sheet contains 1,000 rows and columns up to Z. If your task list only uses 6 columns and 100 rows, delete columns G through Z and rows 101 through 1000. Right-click the unused column or row headers and select **Delete**. This reduces file size and speeds up mobile loading.
* **Archive completed tasks monthly:** Avoid letting completed tasks sit in your main view for months. Create a second tab named `Archive` and cut-and-paste finished rows over once a month to keep your active list snappy.
* **Keep styling readable:** Stick to two or three accent colors. Overusing bright backgrounds can cause visual fatigue and make urgent tasks harder to spot.
* **Add a quick progress counter:** In an empty cell above your list (or in a sidebar), you can count your remaining tasks using this simple formula:
  ```text
  =COUNTIF(A2:A50, FALSE) & " tasks remaining"
  ```

---

## Frequently asked questions

### How do I make text automatically strike through when I check a box in Google Sheets?
Select the text cells you want to cross out (such as `B2:F50`), open **Format > Conditional formatting**, choose **Custom formula is**, and enter `=$A2=TRUE`. Then, select the strikethrough icon under the formatting style section and click **Done**.

### Can I use this Google Sheets to-do list on my phone?
Yes. Install the official Google Sheets app for iOS or Android. Checkboxes, dropdown menus, and conditional formatting work on mobile devices, allowing you to check off tasks and read updates on the go.

### How do I sort my to-do list by due date without messing up formatting?
Make sure you include the entire table in your sort range, or use a filter view. Highlight all task columns (A through F), open **Data > Sort range > Advanced range sorting options**, check **Data has header row**, and sort by **Due Date** from **A to Z**. Never sort only a single column, as that will detach dates from their descriptions.

### Is it better to use a template or build my own to-do list in Google Sheets?
Building your own list is generally better because pre-made templates often contain complex scripts, hidden sheets, or rigid layouts that are difficult to modify. Creating your own sheet ensures you have only the columns and rules you actually need.
