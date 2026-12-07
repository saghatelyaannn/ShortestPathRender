# Walking Navigation

This project calculates walking routes with the A* algorithm in `Mlib/astar.py` and serves a small website that can be opened in a browser on a Mac or iPhone.

## How it works

1. The browser page asks for a destination and, when you start navigation, asks the device for its current location.
2. The browser sends the city, destination, and current latitude/longitude to the Python server.
3. The server uses OSMnx to load the walking network and find the destination on that network.
4. The server calls the project's A* algorithm to find a route, then returns its distance, map coordinates, and turn locations.
5. The browser draws the route on an OpenStreetMap map, follows the device's GPS position, and speaks a turn instruction when the device is near that turn.

The iPhone supplies its own GPS location. The Mac runs the Python server and does not need GPS. The route is calculated once when navigation starts; this version does not recalculate if you leave the route.

## Requirements

- Python 3 and internet access on the Mac.
- `cloudflared` for an HTTPS link to use the iPhone's location in Safari.
- The iPhone and Mac should have internet access. They do not need to be on the same Wi-Fi when using the Cloudflare HTTPS link.

`requirements.txt` contains OSMnx and map-related packages. FastAPI and Uvicorn are needed by the web server too, so install those separately as shown below.

## First-time setup on Mac

Open Terminal and go to the project folder:

```bash
cd "/Users/saghatelyaannn/Desktop/Maribor/ShortestPath"
```

Create and activate a virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project and web-server packages:

```bash
python -m pip install -r requirements.txt
python -m pip install fastapi uvicorn
```

If `cloudflared` is not installed and you use Homebrew, install it with:

```bash
brew install cloudflared
```

## Run on Mac

Start the Python web server from the project folder:

```bash
source .venv/bin/activate
python -m uvicorn api:app --host 0.0.0.0 --port 8000
```

Keep this Terminal window open. On the Mac, open this address in a browser:

```text
http://127.0.0.1:8000
```

The page and route calculation can be tried there. Browser GPS access may depend on the browser's location permission. For iPhone GPS, use the HTTPS steps below.

## Run on iPhone

Leave the Python server running. Open a **second** Terminal window, go to the project, activate the same virtual environment, and start a temporary HTTPS tunnel:

```bash
cd "/Users/saghatelyaannn/Desktop/Maribor/ShortestPath"
source .venv/bin/activate
cloudflared tunnel --url http://localhost:8000
```

Cloudflared prints a temporary address ending in `trycloudflare.com`, for example:

```text
https://example-name.trycloudflare.com
```

Open the printed HTTPS address in Safari on your iPhone. Enter the destination and tap **Start navigation**. When iOS asks, allow location access. If Safari does not ask, check the iPhone's **Settings → Privacy & Security → Location Services** and Safari's website location settings.

The HTTPS tunnel must remain running, as must the Python server. The temporary URL can change when the tunnel is restarted. Do not share the URL: anyone who has it can reach this development website while the tunnel is running.

## Stop the programs

Press `Control-C` in each Terminal window to stop Uvicorn and Cloudflared.

## Run the benchmark

From the project root, with the virtual environment activated, run:

```bash
python benchmark/benchmark.py
```

The benchmark compares A* and bidirectional A* using routes in Vanadzor, Armenia. Its CSV and chart files are saved inside the `benchmark/` directory. It is configured to test 1,000 routes with 10 repetitions each, so it can take a long time and download the city's walking network.

## Notes

- iPhone Safari requires a secure HTTPS page to provide website location. Use the Cloudflare HTTPS URL on iPhone; the local `http://...` address is for Mac/local testing.
- The first route for a city can take time because OSMnx downloads the walking network. The server caches up to two city graphs while it is running.
- Map tiles and OSMnx geocoding/network data need internet access.
- This is a learning prototype. GPS accuracy, map data, and generated turn descriptions can vary. It does not currently detect leaving the route or automatically reroute.
