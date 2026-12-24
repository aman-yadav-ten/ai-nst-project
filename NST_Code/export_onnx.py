"""Export the existing trained encoder and decoder for CPU web inference."""

from pathlib import Path

import torch
from torch import nn

from .utils.models import Decoder, VGGEncoder
from .utils.utils import adaptive_instance_normalization


class AdaINInference(nn.Module):
    def __init__(self, encoder, decoder):
        super().__init__()
        self.encoder = encoder
        self.decoder = decoder

    def forward(self, content, style, alpha):
        content_features = self.encoder(content, is_test=True)
        style_features = self.encoder(style, is_test=True)
        stylized_features = adaptive_instance_normalization(content_features, style_features)
        return self.decoder(alpha * stylized_features + (1 - alpha) * content_features)


def main():
    torch.set_num_threads(1)
    app_dir = Path(__file__).resolve().parent
    model_dir = app_dir / 'experiment' / 'final_exp'
    encoder = VGGEncoder(app_dir / 'vgg_normalised.pth')
    decoder = Decoder()
    decoder.load_state_dict(torch.load(model_dir / 'decoder_final.pth', map_location='cpu', weights_only=True))
    model = AdaINInference(encoder, decoder).eval()

    with torch.no_grad():
        torch.onnx.export(
            model,
            (torch.zeros(1, 3, 64, 80), torch.zeros(1, 3, 48, 72), torch.ones(())),
            model_dir / 'adain.onnx',
            input_names=['content', 'style', 'alpha'],
            output_names=['stylized'],
            dynamic_axes={
                'content': {2: 'content_height', 3: 'content_width'},
                'style': {2: 'style_height', 3: 'style_width'},
                'stylized': {2: 'output_height', 3: 'output_width'},
            },
            opset_version=17,
        )


if __name__ == '__main__':
    main()
