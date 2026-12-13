import { installAssemblyInteraction } from "./assembly-interaction.mjs";
import { AssemblyScene } from "./assembly-scene.mjs";
import { installFloatingPanels } from "./floating-panels.mjs";

const $ = (selector) => document.querySelector(selector);
const status = (message) => { $("#status").textContent = message; };
const button = (label, action, className = "") => {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = label;
  element.className = className;
  element.addEventListener("click", action);
  return element;
};

async function main() {
  const manifest = JSON.parse(document.querySelector("#data").textContent);
  installFloatingPanels($("#canvas-panel"), {
    persist: manifest.ui?.persistPanelState === true,
  });
  const runtime = new AssemblyScene($("#viewport"), manifest);
  await runtime.load();
  if (manifest.motionAdapterModule) {
    const module = await import("flex.mjs");
    if (typeof module.createMotionAdapter !== "function") {
      throw new Error("motion adapter must export createMotionAdapter(runtime, manifest)");
    }
    runtime.setMotionAdapter(module.createMotionAdapter(runtime, manifest));
  }
  $("#title").textContent = manifest.title || "装配预览";
  const groups = runtime.index.groups;
  const groupSelect = $("#group-filter");
  for (const group of groups.values()) {
    const option = document.createElement("option");
    option.value = group.id;
    option.textContent = group.label;
    groupSelect.append(option);
  }
  const showSearch = manifest.ui?.showSearch !== false;
  const showGroups = manifest.ui?.showGroups !== false && groups.size > 0;
  $("#search").hidden = !showSearch;
  groupSelect.hidden = !showGroups;
  $("#group-actions").hidden = !showGroups;
  $("#filters").hidden = !showSearch && !showGroups;
  $("#filters").classList.toggle("single-control", !showSearch || !showGroups);
  const stageSelect = $("#stage");
  for (const stage of runtime.index.stages.values()) {
    const option = document.createElement("option");
    option.value = stage.id;
    option.textContent = stage.label || stage.id;
    stageSelect.append(option);
  }
  if (!runtime.index.stages.size) $("#stage-controls").hidden = true;
  if (!manifest.playback) $("#play").hidden = true;
  let activeFocusIds = manifest.views?.[0]?.focusInstanceIds || null;
  let activeDirection = manifest.views?.[0]?.direction || [1, 0.75, 1];
  const focus = (ids, direction = activeDirection) => {
    activeFocusIds = ids || null;
    activeDirection = direction;
    runtime.focus(activeFocusIds, activeDirection);
  };
  runtime.onAxisView = (direction) => { activeDirection = direction; };
  for (const [label, direction] of [
    ["+X", [1, 0, 0]], ["−X", [-1, 0, 0]],
    ["+Y", [0, 1, 0]], ["−Y", [0, -1, 0]],
    ["+Z", [0, 0, 1]], ["−Z", [0, 0, -1]],
  ]) {
    $("#axis-views").append(button(label, () => {
      runtime.orientToAxis(direction);
      activeDirection = direction;
    }));
  }
  stageSelect.addEventListener("change", () => {
    runtime.setStage(stageSelect.value);
    focus(activeFocusIds, activeDirection);
  });
  $("#play").addEventListener("click", () => {
    if (runtime.playing) runtime.pause();
    else {
      runtime.setStage("base"); focus(null, [1.25,-1,1]);
      runtime.play();
    }
  });
  runtime.onPlaybackUpdate = (stageId, playing) => {
    $("#play").textContent = playing ? "暂停" : "播放";
    if (stageId) stageSelect.value = stageId;
  };

  const views = $("#views");
  for (const view of runtime.index.views.values()) {
    views.append(button(view.label || view.id,
      () => focus(view.focusInstanceIds, view.direction)));
  }
  $("#views").append(button("扣钩近看", () => {
    runtime.setStage("lock");
    focus(null, [0.36,-1,-0.44]);
    runtime.controls.target.set(44,0,12);
    runtime.camera.position.set(50,-64,3);
    runtime.controls.update();
  }));
  $("#views").append(button("底扣近看", () => {
    runtime.setStage("lock");
    focus(null, [1,-0.2,0.15]);
    runtime.controls.target.set(0,-53,-10);
    runtime.camera.position.set(72,-64,1);
    runtime.controls.update();
  }));
  $("#views").append(button("底座密封槽", () => {
    runtime.setStage("seal");
    focus(["base-part"], [0,-0.5,1]);
    runtime.camera.position.set(0,-85,-48);
    runtime.controls.update();
  }));
  if (!runtime.index.views.size) {
    views.append(button("全局", () => focus(null)));
  }
  $("#explode").addEventListener("input", (event) => {
    runtime.setExplosion(Number(event.target.value) / 100);
    $("#explode-value").textContent = `${event.target.value}%`;
  });
  $("#global-opacity").addEventListener("input", (event) => {
    runtime.setGlobalOpacity(Number(event.target.value) / 100);
    $("#global-opacity-value").textContent = `${event.target.value}%`;
  });

  const interaction = installAssemblyInteraction({ runtime, manifest, focus });
  function renderTree() { interaction.refresh(); }

  status("底座前后双扣，压盖左右双扣。向外撬开短耳解锁。底座预留密封槽，密封条需另装。");

  const stage = $("#canvas-panel");
  const resize = () => runtime.resize(stage.clientWidth, stage.clientHeight);
  new ResizeObserver(resize).observe(stage);
  resize();
  let last = performance.now();
  const tick = (now) => {
    interaction.update(now);
    runtime.tick((now - last) / 1000);
    last = now;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

main().catch((error) => {
  status(`加载失败：${error.message}`);
  console.error(error);
});
