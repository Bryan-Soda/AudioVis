I recommend running: 'Get-CimInstance Win32_Process -Filter "name = 'Spotify.exe'" | Select-Object ProcessId, CommandLine'

Gathers PID of spotify -> use PID of spotify.exe

NOTE: The PID always changes, will fix this in another version. 

