import * as THREE from "three";
import { Capsule } from "three/addons/math/Capsule.js";
import { Octree } from "three/addons/math/Octree.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import "./style.css";

function requiredElement<T extends Element>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) throw new Error(`Missing required page element: ${selector}`);
  return element;
}

const canvas = requiredElement<HTMLCanvasElement>("#viewport");
const loadingPanel = requiredElement<HTMLElement>("#loading");
const loadStatus = requiredElement<HTMLElement>("#load-status");
const loadProgress = requiredElement<HTMLProgressElement>("#load-progress");
const welcomePanel = requiredElement<HTMLElement>("#welcome");
const errorPanel = requiredElement<HTMLElement>("#error");
const errorMessage = requiredElement<HTMLElement>("#error-message");
const hud = requiredElement<HTMLElement>("#hud");
const crosshair = requiredElement<HTMLElement>("#crosshair");
const controlInstructions = requiredElement<HTMLElement>("#control-instructions");
const enterButton = requiredElement<HTMLButtonElement>("#enter-button");
const resetButton = requiredElement<HTMLButtonElement>("#reset-button");

const scene = new THREE.Scene();
scene.background = new THREE.Color("#afc0c5");

const camera = new THREE.PerspectiveCamera(72, 1, 0.1, 240);
camera.rotation.order = "YXZ";

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

scene.add(new THREE.HemisphereLight("#e4edf0", "#71654e", 2.0));

const sun = new THREE.DirectionalLight("#fff1d2", 3.0);
sun.position.set(-35, 55, 30);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -65;
sun.shadow.camera.right = 65;
sun.shadow.camera.top = 65;
sun.shadow.camera.bottom = -65;
sun.shadow.bias = -0.00015;
scene.add(sun);

const worldOctree = new Octree();
const playerRadius = 0.32;
const standingColliderHeight = 1.0;
const crawlingColliderHeight = 0.25;
const playerCollider = new Capsule(
  new THREE.Vector3(0, 0.35, -20),
  new THREE.Vector3(0, 0.35 + standingColliderHeight, -20),
  playerRadius,
);
const stanceClearanceCollider = new Capsule(
  new THREE.Vector3(),
  new THREE.Vector3(),
  playerRadius,
);
const velocity = new THREE.Vector3();
const worldUp = new THREE.Vector3(0, 1, 0);
const forward = new THREE.Vector3();
const right = new THREE.Vector3();
const moveDirection = new THREE.Vector3();
const keys = new Set<string>();

const spawn = new THREE.Vector3(0, 0, -20);
let yaw = Math.PI;
let pitch = 0;
let onGround = false;
let isCrawling = false;
let loaded = false;
let dragLookFallback = false;
let isDragging = false;
let lastFrame = performance.now();
let lastPointerX = 0;
let lastPointerY = 0;

function resize(): void {
  const width = window.innerWidth;
  const height = window.innerHeight;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height, false);
}

function setCameraFromCollider(): void {
  camera.position.copy(playerCollider.end);
  camera.position.y += isCrawling ? 0.12 : 0.35;
  camera.rotation.set(pitch, yaw, 0, "YXZ");
  canvas.dataset.playerPosition = [
    playerCollider.end.x.toFixed(2),
    playerCollider.end.y.toFixed(2),
    playerCollider.end.z.toFixed(2),
  ].join(",");
  canvas.dataset.playerYaw = yaw.toFixed(3);
  canvas.dataset.playerStance = isCrawling ? "crawling" : "standing";
}

function resetPosition(): void {
  playerCollider.start.set(spawn.x, 0.35, spawn.z);
  playerCollider.end.set(spawn.x, 0.35 + standingColliderHeight, spawn.z);
  velocity.set(0, 0, 0);
  yaw = Math.PI;
  pitch = 0;
  onGround = true;
  isCrawling = false;
  setCameraFromCollider();
}

function showError(message: string): void {
  loadingPanel.classList.add("hidden");
  welcomePanel.classList.add("hidden");
  errorMessage.textContent = message;
  errorPanel.classList.remove("hidden");
}

async function lockPointer(): Promise<void> {
  if (!loaded) return;
  try {
    await canvas.requestPointerLock();
  } catch {
    enableDragLookFallback();
  }
}

function enableDragLookFallback(): void {
  dragLookFallback = true;
  welcomePanel.classList.add("hidden");
  hud.classList.remove("hidden");
  crosshair.classList.add("hidden");
  controlInstructions.textContent =
    "WASD move · Space jump · Shift sprint · Ctrl/C crawl · Drag to look · Esc release · R reset";
}

function onPointerLockChange(): void {
  const locked = document.pointerLockElement === canvas;
  if (locked) {
    dragLookFallback = false;
    controlInstructions.textContent =
      "WASD move · Space jump · Shift sprint · Ctrl/C crawl · Mouse look · Esc release · R reset";
  }
  welcomePanel.classList.toggle("hidden", locked || dragLookFallback);
  hud.classList.toggle("hidden", !locked && !dragLookFallback);
  crosshair.classList.toggle("hidden", !locked);
}

function onMouseMove(event: MouseEvent): void {
  if (document.pointerLockElement !== canvas && !(dragLookFallback && isDragging)) return;
  const sensitivity = 0.0022;
  const deltaX = dragLookFallback ? event.clientX - lastPointerX : event.movementX;
  const deltaY = dragLookFallback ? event.clientY - lastPointerY : event.movementY;
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  yaw -= deltaX * sensitivity;
  pitch -= deltaY * sensitivity;
  pitch = THREE.MathUtils.clamp(pitch, -Math.PI / 2 + 0.03, Math.PI / 2 - 0.03);
  camera.rotation.set(pitch, yaw, 0, "YXZ");
}

function resolveCollision(): void {
  const result = worldOctree.capsuleIntersect(playerCollider);
  onGround = false;
  canvas.dataset.lastCollision = result
    ? `${result.normal.x.toFixed(2)},${result.normal.y.toFixed(2)},${result.normal.z.toFixed(2)}`
    : "none";
  if (!result) return;

  playerCollider.translate(result.normal.multiplyScalar(result.depth + 1e-4));
  if (result.normal.y > 0.5) {
    onGround = true;
    velocity.y = Math.max(0, velocity.y);
  } else {
    const intoWall = velocity.dot(result.normal);
    if (intoWall < 0) velocity.addScaledVector(result.normal, -intoWall);
  }
}

function updateCrawlState(): void {
  const wantsCrawl =
    keys.has("ControlLeft") || keys.has("ControlRight") || keys.has("KeyC");
  if (wantsCrawl === isCrawling) return;

  if (!wantsCrawl && loaded) {
    stanceClearanceCollider.start.copy(playerCollider.end);
    stanceClearanceCollider.end.set(
      playerCollider.end.x,
      playerCollider.start.y + standingColliderHeight,
      playerCollider.end.z,
    );
    if (worldOctree.capsuleIntersect(stanceClearanceCollider)) return;
  }

  const colliderHeight = wantsCrawl ? crawlingColliderHeight : standingColliderHeight;
  playerCollider.end.y = playerCollider.start.y + colliderHeight;
  isCrawling = wantsCrawl;
}

function updatePlayer(delta: number): void {
  updateCrawlState();
  forward.set(-Math.sin(yaw), 0, -Math.cos(yaw)).normalize();
  right.crossVectors(forward, worldUp).normalize();
  moveDirection.set(0, 0, 0);

  if (keys.has("KeyW")) moveDirection.add(forward);
  if (keys.has("KeyS")) moveDirection.sub(forward);
  if (keys.has("KeyD")) moveDirection.add(right);
  if (keys.has("KeyA")) moveDirection.sub(right);
  if (moveDirection.lengthSq() > 0) moveDirection.normalize();

  const sprinting = keys.has("ShiftLeft") || keys.has("ShiftRight");
  const speed = isCrawling ? 1.2 : sprinting ? 5.0 : 3.2;
  velocity.x = moveDirection.x * speed;
  velocity.z = moveDirection.z * speed;
  velocity.y -= 24 * delta;

  playerCollider.translate(velocity.clone().multiplyScalar(delta));
  resolveCollision();
  if (onGround && velocity.y < 0) velocity.y = 0;
  setCameraFromCollider();
}

function animate(now: number): void {
  requestAnimationFrame(animate);
  const delta = Math.min((now - lastFrame) / 1000, 0.05);
  lastFrame = now;
  if (loaded && (document.pointerLockElement === canvas || dragLookFallback)) updatePlayer(delta);
  renderer.render(scene, camera);
}

window.addEventListener("resize", resize);
document.addEventListener("pointerlockchange", onPointerLockChange);
document.addEventListener("pointerlockerror", enableDragLookFallback);
document.addEventListener("mousemove", onMouseMove);
document.addEventListener("keydown", (event) => {
  if (event.code === "Space") {
    const controlsActive = document.pointerLockElement === canvas || dragLookFallback;
    if (controlsActive) event.preventDefault();
    if (!event.repeat && loaded && onGround && controlsActive) {
      velocity.y = 8;
      onGround = false;
    }
    return;
  }
  if (event.code === "KeyR") resetPosition();
  if (
    event.code.startsWith("Key") ||
    event.code.startsWith("Shift") ||
    event.code.startsWith("Control")
  ) {
    keys.add(event.code);
  }
});
document.addEventListener("keyup", (event) => keys.delete(event.code));
document.addEventListener("pointerlockchange", () => keys.clear());
canvas.addEventListener("click", lockPointer);
canvas.addEventListener("pointerdown", (event) => {
  if (!dragLookFallback) return;
  isDragging = true;
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener("pointerup", () => {
  isDragging = false;
});
enterButton.addEventListener("click", lockPointer);
resetButton.addEventListener("click", resetPosition);
window.addEventListener("blur", () => keys.clear());

resize();
resetPosition();
requestAnimationFrame(animate);

const loader = new GLTFLoader();
loader.load(
  `${import.meta.env.BASE_URL}assets/sanssouci.glb`,
  (gltf) => {
    const palace = gltf.scene;
    palace.name = "Sanssouci runtime scene";
    palace.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      object.castShadow = true;
      object.receiveShadow = true;
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      for (const material of materials) {
        if (material.name.toLowerCase().includes("glazing")) {
          material.transparent = true;
          material.opacity = 0.28;
          material.depthWrite = false;
          material.needsUpdate = true;
        }
      }
    });

    scene.add(palace);
    palace.updateMatrixWorld(true);
    worldOctree.fromGraphNode(palace);
    loaded = true;
    loadingPanel.classList.add("hidden");
    welcomePanel.classList.remove("hidden");
    resetPosition();
  },
  (event) => {
    if (event.total > 0) {
      const percent = Math.round((event.loaded / event.total) * 100);
      loadProgress.value = percent;
      loadStatus.textContent = `Loading palace model… ${percent}%`;
    } else {
      loadStatus.textContent = `Loading palace model… ${(event.loaded / 1024).toFixed(0)} KB`;
    }
  },
  (error: unknown) => {
    console.error("Failed to load Sanssouci GLB", error);
    showError(error instanceof Error ? error.message : String(error ?? "The model request failed."));
  },
);
