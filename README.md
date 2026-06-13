    **Install System Dependencies**
   ```bash
   pkg install python git ffmpeg clang -y
   
   ```
   *Note: If the project requires additional libraries for image processing or encryption, run this command:*
   ```bash
   pkg install libjpeg-turbo openssl libffi -y
   
   ```
   **Repository Cloning**
   ```bash
   git clone https://github.com/elllmarley017-pixel/shiny-eureka-telebot.git](https://github.com/elllmarley017-pixel/shiny-eureka-telebot.git
   cd shiny-eureka-telebot
   
   ```
   **Python Module Installation**
   Update the package management modules (pip, wheel, setuptools) first:
   ```bash
   python -m pip install --upgrade pip wheel setuptools
   
   ```
   Install all modules listed in requirements.txt:
   ```bash
   pip install -r requirements.txt
   
   ```
   *If you encounter cache issues or compilation errors during installation, use the following alternatives:*
   ```bash
   pip install --no-cache-dir -r requirements.txt
   
   ```
### 💻 Option B: Installing on Windows
 1. **Cloning the Repository**
   Open **Command Prompt (CMD)** or **PowerShell**, then run the command:
   ```cmd
   git clone https://github.com/elllmarley017-pixel/shiny-eureka-telebot.git](https://github.com/elllmarley017-pixel/shiny-eureka-telebot.git
   cd shiny-eureka-telebot
   
   ```
 2. **Update Pip**
   ```cmd
   python -m pip install --upgrade pip
   
   ```
 3. **Python Module Installation**
   ```cmd
   pip install -r requirements.txt
   
   ```
## ⚙️ Bot Configuration
Before running the bot, you must complete the internal configuration in the main script file.
 1. **Open Main File**
   * **Termux / Linux:** Use a terminal text editor like nano:
     ```bash
     nano usbot-btn.py
     
     ```
   * **Windows:** Open the project folder via File Explorer, right-click on the usbot-btn.py file and select **Edit with Notepad** or use a text editor such as **Visual Studio Code**.
 2. **Adjust Variables**
Find the following line of code in the usbot-btn.py file:
   ```python
   BOT_TOKEN = "ISI_TOKEN_BOT"
   OWNER_ID = 123456789
   
   ```
   Replace the contents inside the quotation marks with your own valid data:
   ```python
   BOT_TOKEN = "1234567890:AAxxxxxxxxxxxxxxxxxxxxxxxxxx"
   OWNER_ID = 987654321
   
   ```
 3. **Saving Changes (Termux/Nano Only)**
* Press CTRL + X
* Press Y
* Press ENTER to confirm the file name.
## ▶️ Running the Bot
Once the configuration is saved, run the bot using the command below:
 * **Termux / Linux:**
   ```bash
   python usbot-btn.py
   
   ```
   or if your system separates python version 3 binaries:
   ```bash
   python3 usbot-btn.py
   
   ```
 * **Windows:**
   ```cmd
   python usbot-btn.py
   
   ```
If the bot is successfully activated, the terminal will display the following confirmation log:
```text
Bot Started...

```
## 🔄 Running Bots in the Background (Termux/Linux Only)
To keep the bot running even if the Termux application is closed or you exit the terminal session, use the Termux utility.
 1. **Add Tmux:**
   ```bash
   pkg install tmux -y
   
   ```
 2. **Create a New Session:**
   ```bash
   tmux new -s telebot
   
   ```
 3. **Run Bot Inside a Tmux Session:**
   ```bash
   python usbot-btn.py
   
   ```
 4. **Exit Session without Killing Bot (Detach):**
   Press the key combination: CTRL + B followed by pressing the D key.
5. **Reopening the Bot Session (Attach):**
   ```bash
   tmux attach -t telebot
   
   ```
## 🛠 Repository Update
To update the script file to the latest version from the source repository, run this command inside the project folder:
```bash
git pull origin main
pip install -r requirements.txt --upgrade

```
## ❌ Troubleshooting
| Problems / Errors | Causes | Solutions |
|---|---|---|
| ModuleNotFoundError: No module named '...' | A Python module is not fully installed. | Run the pip install module_name command according to the name of the missing module. |
| Telegram TimedOut / NetworkError | The terminal internet connection is unstable or disconnected. | Check your internet connection, then restart the bot. |
| FFmpeg Not Found / FileNotFoundError | The FFmpeg component is not installed or is not in the PATH. | **Termux:** Run pkg install ffmpeg -y
**Windows:** Download FFmpeg, extract it, and add the bin/ folder to the Environment Variables PATH. |
| Permission Denied | The Termux session does not have permission to access the device's internal media. | Run the termux-setup-storage command and then grant permission in the pop-up that appears. |
## 📂 Project File Structure
```text
shiny-eureka-telebot/
├── requirements.txt   # List of required Python modules/dependencies
├── usbot-btn.py # The main script file for the Telegram bot
└── README.md # Installation and usage guide documentation (This file)

```
## 👨‍💻 Contributor & Author
 * **Owner:** HanzTenzu!!
 * **Channel:** https://t.me/tenzuxrevols
 * **Tiktok:** https://tiktok.com/@despisexxc
 * **Repository:** elllmarley017-pixel/shiny-eureka-telebot
 * **Project:** Telegram Bot Tools
