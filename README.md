I recommend running: `Get-CimInstance Win32_Process -Filter "name = 'Spotify.exe'" | Select-Object ProcessId, CommandLine`

Gathers PID of spotify -> use PID of spotify.exe witin main.py

NOTE: The PID always changes, will fix this in another version. 

To install dependent libraries: `pip install -r requirements.txt`