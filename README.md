# Film Scan Darkroom

[![tests](https://github.com/RafatH0ssain/Film-Scan-Darkroom/actions/workflows/tests.yml/badge.svg)](https://github.com/RafatH0ssain/Film-Scan-Darkroom/actions/workflows/tests.yml)

After scanning a roll with my [USB](https://github.com/RafatH0ssain/Canon-EDSDK-Film-Scanner) or
[Wi-Fi](https://github.com/RafatH0ssain/Canon-Smart-Film-Scanner) scanner, I used to crop, invert
and sharpen every frame by hand. This does it for the whole roll. It finds each frame, crops and
straightens it, inverts it, and lets me check everything in the browser before exporting.

It never changes the original scans.

![Reviewing a roll: the frame strip, a cropped and inverted frame, and its settings](RollReview.png)

## Running it

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt -e .
.venv/bin/film-scan-darkroom
```

It opens in your browser and lists the rolls from both scanners. Exports go into a `positives`
folder in the roll, or wherever `export.folder` in `config.yaml` points.

### On Linux

Same steps. On Ubuntu, `venv` needs one package first:

```bash
sudo apt install python3-venv
```

RAW and HEIF decoding come in the rawpy and pillow-heif wheels, so nothing else is needed. On a
headless server it only listens on `127.0.0.1`, so I reach it over an SSH tunnel and open
<http://127.0.0.1:8001/> on the Mac:

```bash
ssh -L 8001:127.0.0.1:8001 tuf
```

`python packaging/build_app.py` builds a Linux folder and zip the same way it builds the Mac app.

## Licence

MIT. Packaged builds are GPL v2 because of pillow-heif, see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
