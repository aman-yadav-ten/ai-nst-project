# Neural Style Transfer

Upload a content image and a style image to generate a stylized result with AdaIN. The Flask app loads the model weights included in `NST_Code`.

## Run locally

Use Python 3.12 and run these commands from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python NST_Code/app.py
```

Open http://127.0.0.1:5000.

## Deploy

Configure your Python host to use Python 3.12 and install dependencies with `python -m pip install -r requirements.txt`. Set a persistent random `SECRET_KEY` in the host's environment. Set `NST_UPLOAD_FOLDER` to an absolute writable path if you use a separate volume for uploads and results.

Use the root `Procfile` or set its web command as your start command. The host supplies `PORT`.

```sh
gunicorn --chdir NST_Code --bind 0.0.0.0:$PORT --timeout 120 app:app
```
