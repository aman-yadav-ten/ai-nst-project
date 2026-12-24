import os
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from secrets import token_hex

from flask import Flask, jsonify, render_template, request, send_from_directory
from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from PIL import Image, UnidentifiedImageError
from wtforms import FloatField, SubmitField

if __package__:
    from .inference import style_transfer
else:
    from inference import style_transfer


APP_DIR = Path(__file__).resolve().parent
MAX_IMAGE_PIXELS = 24_000_000
IMAGE_FORMATS = {'PNG': 'png', 'JPEG': 'jpeg'}

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = Path(os.environ.get('NST_UPLOAD_FOLDER', APP_DIR / 'static' / 'uploads')).resolve()


class UploadForm(FlaskForm):
    content = FileField('Content Image')
    style = FileField('Style Image')
    alpha = FloatField('Alpha', default=1.0)
    submit = SubmitField('Transfer Style')


def result_response(form, result=None, error=None, status=200):
    if request.accept_mimetypes.best_match(['text/html', 'application/json']) == 'application/json':
        return jsonify(result=result, error=error), status
    return render_template('index.html', form=form, result=result, error=error), status


def read_image(upload):
    with Image.open(upload.stream, formats=list(IMAGE_FORMATS)) as image:
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ValueError('Image exceeds pixel limit')
        return image.convert('RGB'), image.format


@app.errorhandler(413)
def upload_too_large(_error):
    return result_response(UploadForm(formdata=None), error='Both images together must be under 4 MiB.', status=413)


@app.route('/', methods=['GET', 'POST'])
def index():
    form = UploadForm()
    if request.method == 'GET':
        return result_response(form)

    if not form.validate_on_submit():
        return result_response(form, error='Could not submit the form. Please reload the page and try again.', status=400)
    if not (form.content.data and form.style.data):
        return result_response(form, error='Please select a PNG or JPEG for both images.', status=400)
    if not (0 <= form.alpha.data <= 1):
        return result_response(form, error='Style strength must be between 0 and 1.', status=400)

    try:
        content_image, image_format = read_image(form.content.data)
        style_image, _ = read_image(form.style.data)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        return result_response(form, error='Use PNG or JPEG images up to 24 megapixels each.', status=400)

    try:
        stylized_image = style_transfer(content_image, style_image, form.alpha.data)
        buffer = BytesIO()
        stylized_image.save(buffer, format=image_format)
    except Exception:
        app.logger.exception('Style transfer failed')
        return result_response(form, error='Could not transfer the style. Please try again.', status=500)

    extension = IMAGE_FORMATS[image_format]
    encoded = b64encode(buffer.getvalue()).decode('ascii')
    result = {'url': f'data:image/{extension};base64,{encoded}', 'filename': f'stylized.{extension}'}
    return result_response(form, result=result)


@app.route('/uploads/<filename>')
def send_image(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/examples/<path:filename>')
def send_example(filename):
    return send_from_directory(APP_DIR / 'examples', filename)


if __name__ == '__main__':
    app.run(port=5000)
