export const ENGINE_VERSION = "0.1.0";

export function coverRect(imageWidth, imageHeight, width, height) {
  const scale = Math.max(width / imageWidth, height / imageHeight);
  return {
    x: (width - imageWidth * scale) / 2, y: (height - imageHeight * scale) / 2,
    width: imageWidth * scale, height: imageHeight * scale,
  };
}

export function drawBackdrop(canvas, image) {
  if (!canvas) return;
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, canvas.width, canvas.height);
  if (!image) return;
  const { x, y, width, height } = coverRect(
    image.naturalWidth || image.width, image.naturalHeight || image.height, canvas.width, canvas.height,
  );
  context.drawImage(image, x, y, width, height);
}

export function samplePose(scene, time, envelope = []) {
  const t = Math.max(0, time);
  const speed = scene.speed ?? 1;
  const intensity = scene.intensity ?? 1;
  const activeSpeech = t < (scene.audioDuration ?? 0);
  const energy = activeSpeech ? (envelope[Math.floor(t * 50)] ?? 0) : 0;
  const blinkPhase = t % 3.7;
  return {
    bob: Math.sin(t * 2.6 * speed) * 3 * intensity,
    angle: scene.action === "nod" ? Math.sin(t * 6 * speed) * 0.06 * intensity : 0,
    arm: scene.action === "wave" ? (-1.7 + Math.sin(t * 9 * speed) * 0.5) * intensity
      : scene.action === "point" ? -1.25 * intensity : Math.sin(t * 2) * 0.035,
    blink: blinkPhase > 3.48 && blinkPhase < 3.65,
    mouth: Math.max(0, Math.min(1, energy)),
    zoom: scene.camera === "slow_zoom_in" ? 1 + Math.min(1, t / scene.duration) * 0.06 : 1,
  };
}

export function captionAt(captions, time) {
  return (captions ?? []).find(cue => time >= cue.start && time < cue.end)?.text ?? "";
}

function rounded(ctx, x, y, width, height, radius, fill) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, width, height, radius);
  ctx.fill();
}

function drawFace(ctx, face, pose) {
  if (!face?.enabled) return;
  ctx.save();
  ctx.translate(face.x, face.y);
  ctx.fillStyle = face.color;
  for (const x of [-face.eyeGap, face.eyeGap]) {
    ctx.beginPath();
    ctx.ellipse(x, face.eyeY, face.eyeRadius, pose.blink ? 2 : face.eyeRadius * 1.2, 0, 0, Math.PI * 2);
    ctx.fill();
    if (!pose.blink) {
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(x - 4, face.eyeY - 5, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = face.color;
    }
  }
  ctx.beginPath();
  ctx.ellipse(0, face.mouthY, face.mouthWidth / 2, 2 + pose.mouth * 17, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function applyLayer(ctx, layer, byId, pose, visited = new Set()) {
  if (!layer || visited.has(layer.id)) return;
  visited.add(layer.id);
  if (layer.parent) applyLayer(ctx, byId.get(layer.parent), byId, pose, visited);
  ctx.translate(layer.x, layer.y);
  ctx.rotate(layer.rotation * Math.PI / 180 + (layer.role === "arm" ? pose.arm : 0));
  ctx.scale(layer.scale, layer.scale);
  ctx.globalAlpha *= layer.opacity;
}

function drawCharacter(ctx, scene, character, images, pose, width, height) {
  ctx.save();
  ctx.translate(scene.characterX * width, scene.characterY * height + pose.bob * width / 400);
  ctx.rotate(pose.angle);
  const scale = width / character.width * scene.characterScale * pose.zoom;
  ctx.scale(scale, scale);
  ctx.translate(-character.width / 2, -character.height / 2);
  const byId = new Map(character.layers.map(layer => [layer.id, layer]));
  for (const layer of [...character.layers].sort((a, b) => a.z - b.z)) {
    if (!layer.visible || !images[layer.assetId]) continue;
    ctx.save();
    applyLayer(ctx, layer, byId, pose);
    const img = images[layer.assetId];
    ctx.drawImage(img, -img.width * layer.pivotX, -img.height * layer.pivotY);
    ctx.restore();
  }
  drawFace(ctx, character.face, pose);
  ctx.restore();
}

function linesFor(ctx, text, width) {
  const lines = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    const candidate = line ? `${line} ${word}` : word;
    if (ctx.measureText(candidate).width > width && line) {
      lines.push(line);
      line = word;
    } else line = candidate;
  }
  if (line) lines.push(line);
  return lines;
}

export function drawFrame(canvas, scene, character, time, images = {}) {
  const ctx = canvas.getContext("2d");
  const { width: w, height: h } = canvas;
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = scene.background;
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#ffffff08";
  for (let y = 0; y < h; y += w / 12) {
    for (let x = 0; x < w; x += w / 12) {
      ctx.beginPath(); ctx.arc(x, y, w / 550, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.fillStyle = "#ffffff0b";
  ctx.beginPath(); ctx.ellipse(w * 0.5, h * 0.71, w * 0.33, h * 0.023, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#d4f3ed";
  ctx.font = `600 ${w * 0.044}px Arial, sans-serif`;
  ctx.textAlign = "center";
  const titleLines = linesFor(ctx, scene.title, w * 0.85);
  titleLines.forEach((line, i) => ctx.fillText(line, w / 2, h * 0.13 + i * w * 0.055));
  drawCharacter(ctx, scene, character, images, samplePose(scene, time, scene.envelope), w, h);
  const caption = captionAt(scene.captions, time);
  if (caption) {
    ctx.font = `500 ${w * 0.04}px Arial, sans-serif`;
    const lines = linesFor(ctx, caption, w * 0.8);
    const boxHeight = lines.length * w * 0.055 + w * 0.05;
    const y = h * 0.85 - boxHeight / 2;
    rounded(ctx, w * 0.06, y, w * 0.88, boxHeight, w * 0.02, "#06151de8");
    ctx.fillStyle = "#ffffff";
    lines.forEach((line, i) => ctx.fillText(line, w / 2, y + w * 0.056 + i * w * 0.055));
  }
  if (character.isDemo) {
    ctx.font = `${w * 0.022}px Arial, sans-serif`;
    ctx.fillStyle = "#a5c7c2";
    ctx.fillText("OFFLINE FIXTURE · NOT EAUT · NO AI GENERATION", w / 2, h * 0.965);
  }
  const fade = Math.min(scene.transition ?? 0, scene.duration / 2);
  const alpha = fade ? Math.max(0, 1 - time / fade, 1 - (scene.duration - time) / fade) : 0;
  if (alpha > 0) { ctx.fillStyle = `rgba(5,15,20,${Math.min(1, alpha)})`; ctx.fillRect(0, 0, w, h); }
}
