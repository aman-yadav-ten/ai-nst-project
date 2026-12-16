import os
from pathlib import Path
from secrets import token_hex
from uuid import uuid4

import torch
from flask import Flask, render_template, request, send_from_directory
from flask_wtf import FlaskForm
from flask_bootstrap import Bootstrap
from werkzeug.utils import secure_filename
from wtforms import FileField, SubmitField, FloatField, HiddenField
from PIL import Image
from torchvision import transforms

from utils.models import VGGEncoder, Decoder
from utils.utils import adaptive_instance_normalization


APP_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or token_hex(32)
app.config['UPLOAD_FOLDER'] = Path(os.environ.get('NST_UPLOAD_FOLDER', APP_DIR / 'static' / 'uploads')).resolve()
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg'}
Bootstrap(app)

app.config['UPLOAD_FOLDER'].mkdir(parents=True, exist_ok=True)

class UploadForm(FlaskForm):
    content = FileField('Content Image')
    style = FileField('Style Image')
    content_path = HiddenField()
    style_path = HiddenField()
    alpha = FloatField('Alpha', default=1.0)
    submit = SubmitField('Transfer Style')

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

encoder = VGGEncoder(APP_DIR / 'vgg_normalised.pth').to(device)
decoder = Decoder()
decoder_path = APP_DIR / 'experiment' / 'final_exp' / 'decoder_final.pth'
decoder.load_state_dict(torch.load(decoder_path, map_location='cpu', weights_only=True))
decoder.to(device)

encoder.eval()
decoder.eval()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def save_or_reuse_upload(upload, previous_filename):
    upload_dir = app.config['UPLOAD_FOLDER']
    if upload and upload.filename:
        if not allowed_file(upload.filename):
            return None
        extension = upload.filename.rsplit('.', 1)[1].lower()
        filename = f'{uuid4().hex}.{extension}'
        upload.save(upload_dir / filename)
        return filename

    if (previous_filename and previous_filename == secure_filename(previous_filename)
            and allowed_file(previous_filename) and (upload_dir / previous_filename).is_file()):
        return previous_filename
    return None

def style_transfer(content_image, style_image, encoder, decoder, alpha, device):
    content_transform = transforms.Compose([
        transforms.Resize(512),
        transforms.ToTensor()
    ])

    style_transform = transforms.Compose([
        transforms.Resize(512),
        transforms.ToTensor()
    ])
    content_image = content_transform(content_image).unsqueeze(0).to(device)
    style_image = style_transform(style_image).unsqueeze(0).to(device)

    with torch.no_grad():
        content_feats = encoder(content_image, is_test=True)
        style_feats = encoder(style_image, is_test=True)

        stylized_feats = adaptive_instance_normalization(content_feats, style_feats)

        stylized_feats = alpha * stylized_feats + (1 - alpha) * content_feats

        stylized_image = decoder(stylized_feats)

    return stylized_image


def save_image(image, path):
    image = image.cpu().clone()
    image = image.squeeze(0)
    image = image.clamp(0, 1)
    image = transforms.ToPILImage()(image)
    image.save(path)



@app.route('/', methods=['GET', 'POST'])
def index():
    form = UploadForm()
    result_image = None
    content_filename = None
    style_filename = None
    error = None

    if form.validate_on_submit():
        content_filename = save_or_reuse_upload(form.content.data, form.content_path.data)
        style_filename = save_or_reuse_upload(form.style.data, form.style_path.data)
        form.content_path.data = content_filename
        form.style_path.data = style_filename

        if content_filename and style_filename:
            upload_dir = app.config['UPLOAD_FOLDER']

            try:
                with Image.open(upload_dir / content_filename) as image:
                    content_image = image.convert('RGB')
                with Image.open(upload_dir / style_filename) as image:
                    style_image = image.convert('RGB')

                alpha = float(form.alpha.data)
                stylized_image = style_transfer(content_image, style_image, encoder, decoder, alpha, device)

                result_image = f'stylized_{uuid4().hex}{Path(content_filename).suffix}'
                save_image(stylized_image, upload_dir / result_image)

            except Exception:
                app.logger.exception('Style transfer failed')
                result_image = None
                error = 'Could not transfer the style. Please check your images and try again.'
        else:
            error = 'Please select a PNG or JPEG for both images.'
    elif request.method == 'POST':
        error = 'Could not submit the form. Please reload the page and try again.'

    return render_template('index.html', form=form, result_image=result_image, content_image=content_filename,
                           style_image=style_filename, error=error)


@app.route('/uploads/<filename>')
def send_image(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/examples/<path:filename>')
def send_example(filename):
    return send_from_directory(APP_DIR / 'examples', filename)


if __name__ == '__main__':
    from werkzeug.serving import run_simple
    run_simple('127.0.0.1', 5000, app)
