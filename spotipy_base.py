from dotenv import load_dotenv
import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")

sp = spotipy.Spotify(client_credentials_manager=SpotifyOAuth(
    client_id=client_id, client_secret=client_secret, redirect_uri= 'http://127.0.0.1:9090/' ,
    scope="user-read-currently-playing"
))

playing_track = sp.current_user_playing_track()

if playing_track is not None:
    song = playing_track['item']
    album = song['album']
    artist = album['artists'][0]
    # with open('output.txt' , 'a') as f:
    #     print(song, file=f)
    # print(song['album']['artists'][0]['name'])
    print(f"Now playing {song['name']} by {artist['name']}")
else:
    print("Music is currently not playing!")
    
        
        
    



