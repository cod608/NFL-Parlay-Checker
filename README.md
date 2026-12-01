**UPDATES will follow, adding new things!!!) [I use ESPN Live Tracker for this].

**NEW UPDATE** [https://nfl-parlay-checker.onrender.com] --> Link For The Software!

🏈 NFL_PREDI — Live ESPN 2026–27 Player Prop & Matchup Simulator

NFL_PREDI is a local web application built with Python and Gradio that pulls live 2026–27 NFL data from ESPN and nflreadpy to simulate player props, alt-line milestones, and anytime touchdown probabilities using 10,000-run Monte Carlo and Poisson models.

✨ Key Features

Live ESPN 2026–27 Sync: Automatically fetches current-week schedules, boxscores, active rosters (catching mid-season trades), and league-wide injury/IR reports.

Position-Specific Simulators: Dedicated simulation tabs for QB, RB, WR, and TE props with 10,000-iteration probability distributions and visual histograms.

Alt-Line Milestone Ladders: Calculates hit probabilities and leg ratings for alternate yards, attempts, completions, carries, and receptions.

Anytime TD % Board: Ranks players across the entire week or within a specific matchup using Poisson scoring probabilities based on team TD share and opponent defense TDs allowed.

Custom Matchup Testing: Automatically locks each player to their scheduled opponent for the selected week, with an option to unlock and test hypothetical matchups or bye weeks.

🛠️ Prerequisites & Setup

1. Python Version

Recommended: Python 3.11 – 3.13 (64-bit).

(Note: If you have multiple Python versions installed, check which versions are available on your system by running py -0 in Command Prompt.)

2. Install Required Libraries

Open Command Prompt inside your NFL_PARLAY CHECKER folder and run the following command to install all required dependencies at once:

pip install gradio numpy pandas requests matplotlib nflreadpy scipy tabulate pyarrow


🚀 Running the Application

Open Command Prompt in the project directory (NFL_PARLAY CHECKER).

Start the server:

python nfl_nba_predi.py


Wait a few seconds for the terminal to print Connecting to live ESPN 2026-27 NFL API....

Microsoft Edge will automatically open the dashboard at http://127.0.0.1:7860.

Keep the black Command Prompt window open in the background while using the app. Closing it stops the local server.

📊 How to Use

Select Week & Filters (Top Bar): Choose the active NFL week, toggle whether to hide injured/IR players, or click 🔄 Sync Live ESPN Stats to pull the latest updates.

Choose a Position Tab (NFL: QB, RB, WR, TE):

Select a player from the dropdown (automatically paired with their scheduled opponent).

Check the Live ESPN Input Guide for baseline projections.

Enter your sportsbook's posted lines into the text boxes—or leave them blank to automatically test the matchup baseline.

Click Simulate Matchup to view Over/Under hit rates, milestone ladders, full-game TD outlooks, and distribution charts.

Check the 🔥 Anytime TD % Board: Filter by a specific game or view the top touchdown probabilities across the entire weekly slate.

🔧 Troubleshooting

ModuleNotFoundError: No module named '...'

This happens if Python was recently updated or switched to a fresh environment. Re-run the pip install command listed in the Setup section above.

Running with a Specific Python Version (Windows):

If a bleeding-edge Python version (such as 3.15) has compatibility issues with data packages, launch the script using a stable installed version (e.g., Python 3.12):

py -3.12 nfl_nba_predi.py


Browser Didn't Open Automatically:

Open any web browser and manually navigate to http://127.0.0.1:7860 once the terminal shows the server is running.
