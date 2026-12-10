const contentInput = document.getElementById('presentation-content');
const lineCount = document.getElementById('line-count');
const previewContent = document.getElementById('preview-content');
const previewCount = document.getElementById('preview-count');
const background = document.getElementById('background');
const textColor = document.getElementById('text-color');
const font = document.getElementById('font');
const fontSize = document.getElementById('font-size');
const opacity = document.getElementById('font-opacity');
const imageInput = document.getElementById('background-image');
let slides = [];
let activeSlide = 0;

function arrangeContent(value) {
  const sections = value.split(/\n\s*\n/).map(section => section.split(/\r?\n/).map(line => line.trim()).filter(Boolean)).filter(section => section.length);
  return sections.flatMap(section => {
    const result = [];
    for (let i = 0; i < section.length; i += 2) result.push(section.slice(i, i + 2));
    return result;
  });
}
function updateContent() {
  slides = arrangeContent(contentInput.value);
  const lines = contentInput.value.split(/\r?\n/).filter(line => line.trim()).length;
  lineCount.textContent = `${lines} ${lines === 1 ? 'line' : 'lines'} · ${slides.length} ${slides.length === 1 ? 'slide' : 'slides'}`;
  if (activeSlide >= slides.length) activeSlide = Math.max(0, slides.length - 1);
  renderSlide();
}
function renderSlide() {
  previewContent.replaceChildren();
  const currentSlide = slides[activeSlide];
  if (currentSlide) {
    currentSlide.forEach(line => { const el = document.createElement('span'); el.textContent = line; previewContent.appendChild(el); });
    previewCount.textContent = `${String(activeSlide + 1).padStart(2, '0')} / ${String(slides.length).padStart(2, '0')}`;
  } else {
    const empty = document.createElement('span');
    empty.className = 'preview-empty';
    empty.textContent = 'Your content preview will appear here';
    previewContent.appendChild(empty);
    previewCount.textContent = '00 / 00';
  }
}
function updateColors() {
  document.getElementById('background-value').textContent = background.value.toUpperCase();
  document.getElementById('text-color-value').textContent = textColor.value.toUpperCase();
  document.getElementById('preview-screen').style.backgroundColor = background.value;
  document.getElementById('preview-content').style.color = textColor.value;
}
contentInput.addEventListener('input', updateContent);
background.addEventListener('input', updateColors);
textColor.addEventListener('input', updateColors);
font.addEventListener('change', () => { document.getElementById('preview-content').style.fontFamily = `'${font.value}', sans-serif`; });
fontSize.addEventListener('input', () => { document.getElementById('font-size-value').textContent = fontSize.value; document.getElementById('preview-content').style.fontSize = `clamp(14px, ${Number(fontSize.value) / 2.2}px, 28px)`; });
opacity.addEventListener('input', () => { document.getElementById('opacity-value').textContent = `${opacity.value}%`; document.getElementById('preview-content').style.opacity = Number(opacity.value) / 100; });
imageInput.addEventListener('change', () => {
  const file = imageInput.files[0];
  document.getElementById('upload-label').textContent = file ? file.name : 'Choose an image';
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => { document.getElementById('preview-screen').style.backgroundImage = `linear-gradient(#0002,#0002),url("${reader.result}")`; };
  reader.readAsDataURL(file);
});
document.addEventListener('keydown', event => {
  if (event.target === contentInput) return;
  if (event.key === 'ArrowRight') { activeSlide = Math.min(slides.length - 1, activeSlide + 1); renderSlide(); }
  if (event.key === 'ArrowLeft') { activeSlide = Math.max(0, activeSlide - 1); renderSlide(); }
});
updateContent(); updateColors();
document.getElementById('preview-content').style.fontFamily = `'${font.value}', sans-serif`;
document.getElementById('preview-content').style.fontSize = `clamp(14px, ${Number(fontSize.value) / 2.2}px, 28px)`;
document.getElementById('preview-content').style.opacity = Number(opacity.value) / 100;
document.getElementById('font-size-value').textContent = fontSize.value;
document.getElementById('opacity-value').textContent = `${opacity.value}%`;
const existingBackgroundImage = document.getElementById('preview-screen').dataset.backgroundImage;
if (existingBackgroundImage) {
  document.getElementById('preview-screen').style.backgroundImage = `linear-gradient(#0002,#0002),url("${existingBackgroundImage}")`;
}
