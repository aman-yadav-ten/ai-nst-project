const comparison = document.getElementById('comparison');
const comparisonPosition = document.getElementById('comparisonPosition');
comparisonPosition.hidden = false;
document.getElementById('compareInstruction').hidden = false;
comparisonPosition.addEventListener('input', () => {
    comparison.style.setProperty('--split', `${comparisonPosition.value}%`);
});

const form = document.getElementById('uploadForm');
const inputs = [form.elements.content, form.elements.style];
const strength = form.elements.alpha;
const strengthValue = document.getElementById('rangeValue');
const submitButton = document.getElementById('submit');
const submitText = document.getElementById('submitText');
const uploadStatus = document.getElementById('uploadStatus');
const uploadError = document.getElementById('uploadError');
const resultImage = document.getElementById('resultImage');
const resultMessage = document.getElementById('resultMessage');
const resultPlaceholder = document.getElementById('resultPlaceholder');
const resultDownload = document.getElementById('resultDownload');
const resultSection = document.getElementById('resultSection');
const exampleError = document.getElementById('exampleError');
const demoButtons = document.querySelectorAll('.demo-button');
const maximumUploadSize = 4 * 1024 * 1024;
const sizeError = 'Both images together must be under 4 MiB.';

function showError(element, message) {
    element.textContent = message;
    element.hidden = false;
}

function showPreview(input) {
    const zone = input.closest('.drop-zone');
    const preview = zone.querySelector('.drop-preview');
    const image = preview.querySelector('img');
    const empty = zone.querySelector('[data-empty]');
    const name = document.getElementById(`${input.name}Name`);
    const file = input.files[0];

    if (image.hasAttribute('src')) URL.revokeObjectURL(image.src);
    if (file) {
        image.src = URL.createObjectURL(file);
    } else {
        image.removeAttribute('src');
    }
    name.textContent = file?.name ?? '';
    name.hidden = !file;
    preview.hidden = !file;
    empty.hidden = Boolean(file);
}

function setFile(input, file) {
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    showPreview(input);
    uploadError.hidden = true;
}

for (const input of inputs) {
    const zone = input.closest('.drop-zone');
    input.addEventListener('change', () => {
        showPreview(input);
        uploadError.hidden = true;
    });
    zone.addEventListener('dragover', event => {
        if (!event.dataTransfer.types.includes('Files')) return;
        event.preventDefault();
        zone.classList.add('is-dragging');
    });
    zone.addEventListener('dragleave', event => {
        if (!zone.contains(event.relatedTarget)) zone.classList.remove('is-dragging');
    });
    zone.addEventListener('drop', event => {
        event.preventDefault();
        zone.classList.remove('is-dragging');
        const file = event.dataTransfer.files[0];
        if (file) setFile(input, file);
    });
    showPreview(input);
}

function updateStrength() {
    strengthValue.value = `${Math.round(strength.valueAsNumber * 100)}%`;
}
strength.addEventListener('input', updateStrength);
updateStrength();

function setProcessing(processing) {
    form.setAttribute('aria-busy', String(processing));
    submitButton.disabled = processing;
    submitText.textContent = processing ? 'Transferring style…' : 'Transfer style';
    resultMessage.textContent = processing ? 'Creating your artwork…' : 'Your artwork goes here';
}

form.addEventListener('submit', async event => {
    event.preventDefault();
    uploadError.hidden = true;
    const totalBytes = inputs.reduce((total, input) => total + (input.files[0]?.size ?? 0), 0);
    if (totalBytes >= maximumUploadSize) {
        showError(uploadError, sizeError);
        return;
    }

    const payload = new FormData(form);
    setProcessing(true);
    uploadStatus.textContent = 'Transferring style.';
    try {
        const response = await fetch(form.action, {
            method: 'POST',
            headers: {Accept: 'application/json'},
            body: payload
        });
        if (response.status === 413) {
            showError(uploadError, sizeError);
            return;
        }
        const {result, error} = await response.json();
        if (!response.ok || !result) {
            showError(uploadError, error || 'Could not transfer the style. Please try again.');
            return;
        }

        resultImage.src = result.url;
        resultImage.hidden = false;
        resultPlaceholder.hidden = true;
        resultDownload.href = result.url;
        resultDownload.download = result.filename;
        resultDownload.hidden = false;
        if (window.matchMedia('(max-width: 43rem)').matches) {
            resultSection.focus({preventScroll: true});
            resultSection.scrollIntoView({block: 'nearest'});
        }
    } catch {
        showError(uploadError, 'Could not transfer the style. Please try again.');
    } finally {
        setProcessing(false);
        uploadStatus.textContent = uploadError.hidden ? 'Artwork is ready to download.' : '';
    }
});

async function loadExampleImage(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error('Could not load example image');
    return new File([await response.blob()], url.split('/').at(-1), {type: 'image/jpeg'});
}

for (const button of demoButtons) {
    button.hidden = false;
    button.addEventListener('click', async () => {
        exampleError.hidden = true;
        for (const demoButton of demoButtons) demoButton.disabled = true;
        try {
            const files = await Promise.all([loadExampleImage(button.dataset.content), loadExampleImage(button.dataset.style)]);
            inputs.forEach((input, index) => setFile(input, files[index]));
            strength.value = '0.85';
            updateStrength();
            uploadStatus.textContent = 'Example images loaded.';
            inputs[0].focus({preventScroll: true});
            document.getElementById('studio').scrollIntoView();
        } catch {
            showError(exampleError, 'Could not load this example. Please try again.');
        } finally {
            for (const demoButton of demoButtons) demoButton.disabled = false;
        }
    });
}
