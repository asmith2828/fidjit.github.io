from dotenv import load_dotenv
import os
import base64
import requests
from requests import post, get
import json
import random
import time
import csv
import webbrowser as wb
import urllib.parse
from flask import Flask, request, redirect, session, url_for, render_template
import os
from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import FlaskSessionCacheHandler
import logging

class CacheHandler:
    def __init__(self):
        self.token_info = None  # Or load from persistent storage

    def save_token_to_cache(self, token_info):
        self.token_info = token_info
        # Save persistently if needed

    def get_cached_token(self):
        if self.token_info is None:
            return None
        
        now = int(time.time())
        if self.token_info['expires_at'] - now < 60:  # If expiring in less than 60 seconds
            # Refresh token using refresh token
            refreshed_token = sp_oauth.refresh_access_token(self.token_info['refresh_token'])
            # Add expires_at
            refreshed_token['expires_at'] = int(time.time()) + refreshed_token['expires_in']
            self.save_token_to_cache(refreshed_token)
            return refreshed_token
        
        return self.token_info

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(64)

load_dotenv()

client_id = "ce82a709030444e19bae6bbaa4ad52d0"
client_secret = "5a72a51132744a52bdc54f4869cdf6cc"
redirect_uri = "https://spotifidjit.pythonanywhere.com/callback"
old_redirect = "http://127.0.0.1:80/callback"
official_redirect = "https://fidjit.com"
scope = "playlist-read-private playlist-modify-public playlist-modify-private user-read-email user-read-private"
cache_handler = FlaskSessionCacheHandler(session)
sp_oauth = SpotifyOAuth(
    client_id=client_id, 
    client_secret=client_secret,
    redirect_uri=redirect_uri,
    scope=scope,
    cache_handler=cache_handler
    )
sp = Spotify(auth_manager=sp_oauth)

def get_token():
    auth_string = client_id + ":" + client_secret
    auth_bytes = auth_string.encode("utf-8")
    auth_base64 = str(base64.b64encode(auth_bytes), "utf-8")

    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization" : "Basic " + auth_base64,
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {"grant_type": "client_credentials"}
    result = post(url, headers=headers, data=data)
    json_result = json.loads(result.content)
    token = json_result["access_token"]
    token_info = [token, time.time() + 3585]
    with open('token.json', 'w') as f:
        json.dump(token_info, f)
    return token

def get_auth_header(token):
    return {"Authorization": "Bearer " + token}

def token_saver():
    try:
        with open('token.json', 'r') as f:
            data = json.load(f)
            if time.time() > data[1]:
                return get_token()
            else:
                return data[0]
    except FileNotFoundError:
        return get_token()
    

def search_for_artist(token, artist_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"?q={artist_name}&type=artist&limit=1"

    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["artists"]["items"]
    if len(json_result) == 0:
        print("No artist with this name exists...")
        return None
    return json_result[0]

def search_for_artists_in_genre(token, genre_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"?q=genre:{genre_name}&type=artist&limit=10"
    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["artists"]["items"]
    if len(json_result) == 0:
        print("No genre with this name exists...")
        return None
    return json_result

def search_for_songs_in_genre(token, genre_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"?q=genre:{genre_name}&type=track&limit=10"
    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["tracks"]["items"]
    if len(json_result) == 0:
        print("No genre with this name exists...")
        return None
    return json_result

def get_playlists_with_artist(token, artist_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f'?q={artist_name}&type=playlist&limit=10'
    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["playlists"]["items"]
    if len(json_result) == 0:
        print("No artist with this name exists...")
        return None
    return json_result

def get_songs_by_artist(token, artist_id):
    url = f"https://api.spotify.com/v1/artists/{artist_id}/top-tracks?country=US"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["tracks"]
    return json_result

def get_albums_by_artist(token, artist_id):
    url = f"https://api.spotify.com/v1/artists/{artist_id}/albums?include_groups=album,single"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["items"]
    return json_result

def get_random_albums_by_artist(token, artist_id, num):
    albums = get_albums_by_artist(token, artist_id)
    new_list = []
    if len(albums) <= num:
        for album in albums:
            new_list.append([album["name"], album["id"]])
    else:
        for i in range(num):
            num = random.randint(0, len(albums)-1)
            new_list.append([albums[num]["name"], albums[num]["id"]])
            del albums[num]
    return new_list

def get_songs_in_album(token, album_id):
    url = f"https://api.spotify.com/v1/albums/{album_id}/tracks"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["items"]
    return json_result

def get_items_in_playlist(token, playlist_id):
    url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["items"]
    return json_result

def get_artists_of_track(token, id):
    artists = []
    url = f"https://api.spotify.com/v1/tracks/{id}"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["artists"]
    for artist in json_result:
        artists.append(artist["name"])
    return artists

def get_artist_with_name(token, artist_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"?q={artist_name}&type=artist&limit=1"
    query_url = url + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["artists"]["items"]
    if len(json_result) == 0:
        print("No artist with this name exists...")
        return None
    return json_result[0]["name"]

def get_artist_popularity(token, artist_id):
    url = f"https://api.spotify.com/v1/artists/{artist_id}"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["popularity"]
    return json_result

def get_song_popularity(token, song_id):
    url = f"https://api.spotify.com/v1/tracks/{song_id}"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["popularity"]
    return json_result

def get_current_user(token):
    url = f"https://api.spotify.com/v1/me"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["id"]
    return json_result

def create_spotify_playlist(token, name, user_id):
    playlist_data = {
    "name": name,
    "description": "Created with Aidan's Playlist Generator",
    "public": False
    }

    response = requests.post(
        f"https://api.spotify.com/v1/users/{user_id}/playlists",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json=playlist_data
    )

    if response.status_code == 201:
        playlist_id = response.json()["id"]
        return playlist_id
    else:
        print("Failed to create playlist:", response.json())

def add_tracks_to_playlist(token, playlist_id):
    playlist = session.get("playlist", [])
    track_uris = format_songs_for_playlist(playlist)
    random.shuffle(track_uris)

    print(track_uris)

    response = requests.post(
        f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json={"uris": track_uris}
    )

    if response.status_code == 201:
        print("Tracks added!")
    else:
        print("Failed to add tracks:", response.json())




def get_songs_popularity(token, song_ids):
        songs = []
        url = f"https://api.spotify.com/v1/tracks"
        headers = get_auth_header(token)
        params = {
            "ids" : ",".join(song_ids)
        }
        result = get(url, headers=headers, params=params)
        json_result = json.loads(result.content)["tracks"]
        for result in json_result:
            songs.append([result["name"], result["id"], result["popularity"]])
        return songs

def get_artists_popularity(token, artist_ids):
        artists = []
        url = f"https://api.spotify.com/v1/artists"
        headers = get_auth_header(token)
        if None in artist_ids:
            return "Error"
        params = {
            "ids" : ",".join(artist_ids)
        }
        result = get(url, headers=headers, params=params)
        json_result = json.loads(result.content)["artists"]
        for result in json_result:
            artists.append(result["popularity"])
        return artists

def get_artists_in_playlist(token, playlist_data):
    artist_names = {}
    for item in playlist_data:
        if 'track' in item and item['track'] is not None and 'artists' in item['track']:
            for artist in item['track']['artists']:
                if artist != None:
                    if artist['name'] not in artist_names:
                        artist_names[artist['name']] = [1, artist["id"]]
                    else:
                        artist_names[artist['name']][0] += 1

    return artist_names

def check_for_related_artists(token, artist_name, num):
    json_file = 'data.json'
    new_key = artist_name.lower()

    try:
        with open(json_file, 'r') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        json_data = {}

    if new_key in json_data:
        return json_data.get(new_key)
    else:
        return get_related_artists(token, artist_name, num)

def get_related_artists(token, artist_name, num):
    plists = get_playlists_with_artist(token, artist_name)
    all_playlist_data = []
    for p in plists:
        if p != None:
            all_playlist_data += (get_items_in_playlist(token, p["id"]))

    artists = get_artists_in_playlist(token, all_playlist_data)
    if None in artists:
        del artists[None]
    sorted_items = sorted(artists.items(), key=lambda item: item[1][0])
    '''
    number_one = sorted_items.pop()
    if number_one[0] != get_artist_with_name(token, artist_name):
        sorted_items.append(number_one)
    '''
    sorted_artists = sorted(sorted_items, key=lambda item: item[1][0], reverse = True)
    length = len(sorted_items)
    if length > num:
        for i in range(length - num):
            sorted_artists.pop()
    ids = []
    for artist in sorted_artists:
        ids.append(artist[1][1])
    popularities = get_artists_popularity(token, ids)
    if popularities == "Error":
        return "Error"
    for i in range(len(sorted_artists)):
        sorted_artists[i][1].append(popularities[i])

    json_file = 'data.json'
    new_key = artist_name.lower()
    new_value = sorted_artists

    try:
        with open(json_file, 'r') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        json_data = {}
    json_data[new_key] = new_value
    with open(json_file, 'w') as f:
        json.dump(json_data, f, indent=2)
    return sorted_artists

def ten_best_artists(artist_info, popularity):
    final_list = []
    acc_sorted = sorted(artist_info, key=lambda item: item[1][0])
    final_list.append(acc_sorted.pop())
    pop_sorted = sorted(acc_sorted, key=lambda item: item[1][2])
    for i in range(8):
        if popularity == 5:
            final_list.append(pop_sorted[i+len(pop_sorted)-8])
        if popularity == 4:
            final_list.append(pop_sorted[i+len(pop_sorted)-11])
        if popularity == 3:
            final_list.append(pop_sorted[i+6])
        if popularity == 2:
            final_list.append(pop_sorted[i+3])
        if popularity == 1:
            final_list.append(pop_sorted[i])
    return final_list

def format_songs_for_playlist(list):
    new_list = []
    for artist in list:
        for num in range(len(artist) - 1):
            new_list.append("spotify:track:" + artist[num][1])
    return new_list

def pick_best_songs_from_list(song_list, popularity, num_tracks):
    pop_sorted = sorted(song_list, key=lambda item: item[2], reverse = True)
    length = len(song_list)
    if length < num_tracks:
        return song_list
    if popularity == 5:
        return pop_sorted[0:num_tracks]
    if popularity == 4:
        return pop_sorted[int(length/8):int(length/8) + num_tracks]
    if popularity == 3:
        return pop_sorted[int(length/4):int(length/4) + num_tracks]
    if popularity == 2:
        return pop_sorted[int(length/2):int(length/2) + num_tracks]
    if popularity == 1:
        return pop_sorted[-num_tracks:]
    
def create_playlist(token, refined_artists, popularity):
    final_playlist = []

    for i in range(len(refined_artists)):
        five_albums = get_random_albums_by_artist(token, refined_artists[i][1][1], 5)
        track_list = []
        if popularity == 5:
            top_songs = get_songs_by_artist(token, refined_artists[i][1][1])
            for song in top_songs:
                track_list.append(song["id"])
        elif popularity == 4 and refined_artists[i][1][2] <= 85:
            top_songs = get_songs_by_artist(token, refined_artists[i][1][1])
            for song in top_songs:
                track_list.append(song["id"])
        elif popularity == 3 and refined_artists[i][1][2] <= 70:
            top_songs = get_songs_by_artist(token, refined_artists[i][1][1])
            for song in top_songs:
                track_list.append(song["id"])
        elif popularity == 2 and refined_artists[i][1][2] <= 60:
            top_songs = get_songs_by_artist(token, refined_artists[i][1][1])
            for song in top_songs:
                track_list.append(song["id"])
        elif popularity == 1 and refined_artists[i][1][2] <= 50:
            top_songs = get_songs_by_artist(token, refined_artists[i][1][1])
            for song in top_songs:
                track_list.append(song["id"])
        else:
            for album in five_albums:
                songs = get_songs_in_album(token, album[1])
                for song in songs:
                    track_list.append(song["id"])
        if len(track_list) == 0:
            continue
        artist_songs = get_songs_popularity(token, track_list)
        final = []
        if i == 0:
            final = pick_best_songs_from_list(artist_songs, popularity, 5)
        elif i > 0 and i < 5:
            final = pick_best_songs_from_list(artist_songs, random.randint(4,5), random.randint(1, 2))
        else:
            final = pick_best_songs_from_list(artist_songs, random.randint(3,5), random.randint(2, 3))
        final.append(refined_artists[i][0])
        final_playlist.append(final)
    return final_playlist

@app.route('/')
def home():
    token_info = cache_handler.get_cached_token()
    if token_info is None or not sp_oauth.validate_token(token_info):
        auth_url = sp_oauth.get_authorize_url()
        logger.warning("Token is missing or expired")
        return redirect(auth_url)
    else:
        logger.info("Token is valid: %s", token_info["access_token"])
    return redirect(url_for('artist_input'))

@app.route('/callback')
def callback():
    token_info = sp_oauth.get_access_token(request.args['code'])
    # Add expires_at based on expires_in
    token_info['expires_at'] = int(time.time()) + token_info['expires_in']
    cache_handler.save_token_to_cache(token_info)  # Save updated token_info
    return redirect(url_for('artist_input'))

@app.route('/artist_input', methods=['GET', 'POST'])
def artist_input():
    token_info = cache_handler.get_cached_token()
    if token_info is None or not sp_oauth.validate_token(token_info):
        auth_url = sp_oauth.get_authorize_url()
        logger.warning("Token is missing or expired")
        return redirect(auth_url)
    else:
        logger.info("Token is valid: %s", token_info["access_token"])

    if request.method == 'POST':
        artist = request.form.get('search_query')
        popularity = request.form.get('message')
        session["artist"] = artist

        if popularity in ["1", "2", "3", "4", "5"]:
            session["popularity"] = int(popularity)
            print(session["popularity"])

        print(f"Received artist: {artist}, popularity: {popularity}")
        return redirect(url_for('show_artist'))

    return render_template('index.html')


@app.route('/get_playlists')
def get_playlists():
    token_info = cache_handler.get_cached_token()
    if token_info is None or not sp_oauth.validate_token(token_info):
        auth_url = sp_oauth.get_authorize_url()
        logger.warning("Token is missing or expired")
        return redirect(auth_url)
    else:
        logger.info("Token is valid: %s", token_info["access_token"])
    playlists = sp.current_user_playlists()
    playlists_info = [(pl['name'], pl['external_urls']['spotify']) for pl in playlists['items']]
    playlists_html = '<br>'.join([f'{name} : {url}' for name, url in playlists_info])
    return playlists_html

@app.route('/show_artist')
def show_artist():
    token_info = cache_handler.get_cached_token()
    if token_info is None or not sp_oauth.validate_token(token_info):
        auth_url = sp_oauth.get_authorize_url()
        logger.warning("Token is missing or expired")
        return redirect(auth_url)
    else:
        logger.info("Token is valid: %s", token_info["access_token"])

    artist = session.get("artist")
    popularity = session.get("popularity", 3)

    token = token_info['access_token']
    artists = check_for_related_artists(token, artist, 21)
    if artists == "Error":
        return redirect(url_for('error'))

    refined_artists = ten_best_artists(artists, popularity)
    playlist = create_playlist(token, refined_artists, popularity)

    session["playlist"] = playlist

    playlist_readable = []
    print("Here is your: " + artist + " Playlist")
    print()
    for item in playlist:
        for i in range(len(item) - 1):
            playlist_readable.append(item[i][0] + " by " + item[len(item) - 1])
    random.shuffle(playlist_readable)

    for i, track in enumerate(playlist_readable):
        print(f"{i + 1}. {track}")

    return render_template('playlist.html', playlist_readable=playlist_readable, artist_name=artist)


@app.route('/create_playlist_on_app', methods=['POST'])
def create_playlist_on_app():
    token_info = cache_handler.get_cached_token()
    if token_info is None or not sp_oauth.validate_token(token_info):
        auth_url = sp_oauth.get_authorize_url()
        return redirect(auth_url)

    token = token_info['access_token']
    user_id = get_current_user(token)

    artist = session.get("artist", "Unknown Artist")
    title = request.form.get("playlist_title", f"Your {artist} Playlist")

    playlist_id = create_spotify_playlist(token, title, user_id)
    add_tracks_to_playlist(token, playlist_id)

    playlist_data = sp.playlist(playlist_id)
    playlist_url = playlist_data['external_urls']['spotify']

    return render_template('playlist_created.html', playlist_url=playlist_url)


@app.route('/error')
def error():
    return render_template("error.html")

@app.route('/logout')
def logout():
    session.clear()
    # Spotify logout URL with a redirect back to your app’s home
    spotify_logout_url = 'https://accounts.spotify.com/en/logout'
    return redirect(spotify_logout_url)

'''
if __name__ == '__main__':
    app.run(debug=True, host = "0.0.0.0", port = 80)
'''


'''
token = token_saver()
entry = input("Enter the name of an artist or genre: ")
popularity = int(input("How mainstream do you want your playlist to be (1-5)?: "))
artists = check_for_related_artists(token, entry, 21)
refined_artists = ten_best_artists(artists, popularity)
playlist = create_playlist(token, refined_artists, popularity)
playlist_readable = []
print("Here is your: " + entry + " Playlist")
print()
for item in playlist:
    for i in range(len(item) - 1):
        playlist_readable.append(item[i][0] + " by " + item[len(item) - 1])
random.shuffle(playlist_readable)
for i in range(len(playlist_readable)):
    print(f"{i + 1}. {playlist_readable[i]}")
'''
'''
token = get_token()
user_artist = input("Enter an artist's name: ")
result = get_playlists_with_artist(token, user_artist)
print(f"Here are some tracks by and related to {user_artist}:")
print()
for plist in result:
    if plist != None:
        songs = get_items_in_playlist(token, plist["id"])
        artists = get_artists_of_track(token, songs[0]["track"]["id"])
        artists2 = get_artists_of_track(token, songs[1]["track"]["id"])
        print(songs[0]["track"]["name"] + " by " + artists[0])
        print(songs[1]["track"]["name"] + " by " + artists2[0])


token = get_token()
user_genre = input("Enter an genre name: ")
result = search_for_artists_in_genre(token, user_genre)
print(f"Here are some {user_genre} tracks:")
print()
if result != None:
    for artist in result:
        artist_id = artist['id']
        songs = get_songs_by_artist(token, artist_id)
        print(songs[0]['name'] + " by " + artist['name'])
'''