# Film Scan Darkroom

[![tests](https://github.com/RafatH0ssain/Film-Scan-Darkroom/actions/workflows/tests.yml/badge.svg)](https://github.com/RafatH0ssain/Film-Scan-Darkroom/actions/workflows/tests.yml)

After scanning a roll with my [USB](https://github.com/RafatH0ssain/Canon-EDSDK-Film-Scanner) or
[Wi-Fi](https://github.com/RafatH0ssain/Canon-Smart-Film-Scanner) scanner, I used to crop, invert
and sharpen every frame by hand. This does it for the whole roll. It finds each frame, crops and
straightens it, inverts it, and lets me check everything in the browser before exporting.

It never changes the original scans.

![Reviewing a roll: the frame strip, a cropped and inverted frame, and its settings](RollReview.png)

## Running it

Works on macOS, Linux and Windows, with Python 3.11 to 3.14.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt -e .
.venv/bin/film-scan-darkroom
```

Then open <http://127.0.0.1:8001/>. It lists the rolls from both scanners. Exports go into a
`positives` folder in the roll, or wherever `export.folder` in `config.yaml` points.

### On Linux

Same steps. On Ubuntu, `venv` needs one package first:

```bash
sudo apt install python3-venv
```

RAW (CR3) and HEIF decoding come inside the rawpy and pillow-heif wheels, so nothing else is
needed. Open in Photos is Mac only, so that button is hidden.

I run it on a headless server. It only listens on `127.0.0.1`, so from the Mac I go through an
SSH tunnel and open <http://127.0.0.1:8001/>:

```bash
ssh -L 8001:127.0.0.1:8001 tuf
```

`--host 0.0.0.0` makes it reachable directly, over Tailscale or the LAN (the LAN also needs a
firewall rule for port 8001). It has no login and it can write to your rolls, so only do that on
a network you trust.

`python packaging/build_app.py` builds a Linux folder and zip the same way it builds the Mac app.

## Licence

MIT. Packaged builds are GPL v2 because of pillow-heif, see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
