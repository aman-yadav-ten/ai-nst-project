# Neural Style Transfer

Upload a content image and a style image to generate a stylized result with AdaIN. The Flask app runs the exported model at `NST_Code/experiment/final_exp/adain.onnx` on the CPU.

## Run locally

Use Python 3.12 and run these commands from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python NST_Code/app.py
```

Open http://127.0.0.1:5000.

## Deploy to Vercel

Use the repository root as the Vercel Root Directory and select the Flask framework preset. Leave the Install Command, Build Command, and Output Directory at their defaults. `.python-version` selects Python 3.12 and the root `app.py` exposes the Flask application. Vercel installs the CPU inference dependencies from `requirements.txt`.

Set a persistent random `SECRET_KEY` in the Vercel environments that serve the upload form. Flask uses it to validate the form across function instances. Inference returns the result in the same request, and the browser keeps the selected images available for another transfer. Each image can be up to 24 megapixels, and the combined upload request must be under 4 MiB. The model processes images at up to 512 pixels on the longest side.

## Deploy with Gunicorn

Use Python 3.12, install `requirements.txt`, and set a persistent random `SECRET_KEY`. Start from the repository root using the `Procfile` or the command below. The host supplies `PORT`.

```sh
gunicorn --bind 0.0.0.0:$PORT --timeout 120 app:app
```

## Export the trained model

Use the training dependencies to regenerate the ONNX model after updating the checkpoints. The export reads `vgg_normalised.pth` and `decoder_final.pth` from `NST_Code` and writes the model the Flask app uses.

```sh
python -m pip install -r requirements-training.txt
python -m NST_Code.export_onnx
```
