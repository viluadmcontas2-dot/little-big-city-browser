// Scale2x using the logical grid of the portrait MIDlet. Clamp at scene boundaries.
let grid = vec2f(480.0, 800.0);
let point = uv * grid;
let center = (floor(point) + vec2f(0.5)) / grid;
let dx = vec2f(1.0 / grid.x, 0.0);
let dy = vec2f(0.0, 1.0 / grid.y);
let left = textureSample(sourceTexture, sourceSampler, center - dx);
let right = textureSample(sourceTexture, sourceSampler, center + dx);
let above = textureSample(sourceTexture, sourceSampler, center - dy);
let below = textureSample(sourceTexture, sourceSampler, center + dy);
let x = select(left, right, fract(point.x) >= 0.5);
let y = select(above, below, fract(point.y) >= 0.5);
let corner = all(x == y) && any(left != right) && any(above != below);
return select(textureSample(sourceTexture, sourceSampler, uv), x, corner);
