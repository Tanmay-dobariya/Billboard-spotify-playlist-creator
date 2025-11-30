from datetime import datetime
from requests import get
from bs4 import BeautifulSoup
from spotipy import SpotifyOAuth, Spotify
from dotenv import load_dotenv
from os import getenv

load_dotenv()

def get_env_or_raise(value:str) -> str:
    value = getenv(value)

    if not value:
        raise ValueError(f'Missing required Env var {value}')

    return value

BILL_BOARD_ENDPOINT = get_env_or_raise('BILL_BOARD_ENDPOINT')

SPOTIFY_CLIENT_ID = get_env_or_raise('SPOTIFY_CLIENT_ID')
SPOTIFY_CLIENT_SECRET = get_env_or_raise('SPOTIFY_CLIENT_SECRET')
SPOTIFY_REDIRECT_URI = get_env_or_raise('SPOTIFY_REDIRECT_URI')

if not all([BILL_BOARD_ENDPOINT, SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REDIRECT_URI]):
    raise ValueError('Missing one or more required env variables!')

bill_board_request = get(BILL_BOARD_ENDPOINT)

if bill_board_request.status_code == 200:
    response = bill_board_request.text

    soup = BeautifulSoup(response, "html.parser")
    list_container_element = soup.find_all(
        name="li", class_="a-chart-result-item-container"
    )

    auth = SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope="playlist-modify-private",
    )
    sp = Spotify(auth_manager=auth)
    user = sp.current_user()
    user_id = user["id"]

    today = datetime.now().date()
    playlist_name = f"{today} Billboard 100"

    existing_playlists = sp.current_user_playlists(limit=50)["items"]
    playlist_id = None

    for pl in existing_playlists:
        if pl["name"] == playlist_name:
            playlist_id = pl["id"]
            print(f"Playlist already exists → {playlist_name}")
            break

    song_names = [
        track_name.h3.get_text().strip() for track_name in list_container_element
    ]

    song_uris = []

    for song in song_names:
        query = f"track:{song} year:{datetime.now().year}"
        search_result = sp.search(q=query, limit=1)

        try:
            uri = search_result["tracks"]["items"][0]["uri"]
            song_uris.append(uri)
        except (IndexError, KeyError):
            print(f"Not found on Spotify: {song}")
            continue

    if playlist_id is None:
        playlist = sp.user_playlist_create(
            user=user_id,
            name=playlist_name,
            public=False,
            collaborative=False,
            description=f"Top 100 tracks of {datetime.now().month} {datetime.now().year}",
        )
        playlist_id = playlist["id"]
        print(f"✨ Playlist created → {playlist_name}")
    else:
        print("Adding songs to existing playlist")

    if song_uris:
        sp.playlist_add_items(playlist_id=playlist_id, items=song_uris)
        print(f"🎉 Successfully added {len(song_uris)} songs!")
    else:
        print("No songs found to add.")

else:
    bill_board_request.raise_for_status()
