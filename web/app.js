const fb = document.getElementById("fb");
const lr = document.getElementById("lr");
const fbValue = document.getElementById("fbValue");
const lrValue = document.getElementById("lrValue");
const statusEl = document.getElementById("status");
const stopBtn = document.getElementById("stop");

let inFlight = false;
let lastSend = 0;
const sendIntervalMs = 40;
const requestTimeoutMs = 2500;

function centerSliderOnRelease(slider) {
  const center = () => {
    slider.value = "0";
  };
  slider.addEventListener("touchend", center);
  slider.addEventListener("mouseup", center);
  slider.addEventListener("mouseleave", () => {
    if (document.activeElement !== slider) {
      center();
    }
  });
}

centerSliderOnRelease(fb);
centerSliderOnRelease(lr);

function updateLabels() {
  fbValue.textContent = fb.value;
  lrValue.textContent = lr.value;
}

function controlQueryUrl() {
  const q = new URLSearchParams({ fb: fb.value, lr: lr.value });
  return "/api/control?" + q.toString();
}

async function sendControl() {
  const now = Date.now();
  if (now - lastSend < sendIntervalMs) return;
  if (inFlight) return;
  lastSend = now;
  inFlight = true;

  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), requestTimeoutMs);
  try {
    const res = await fetch(controlQueryUrl(), {
      method: "GET",
      cache: "no-store",
      signal: ac.signal,
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    const to = data && data.timeoutMs != null ? data.timeoutMs : "?";
    statusEl.textContent = `Connected | timeout ${to}ms`;
  } catch (err) {
    statusEl.textContent =
      err && err.name === "AbortError" ? "Request timed out" : "Connection error";
  } finally {
    clearTimeout(t);
    inFlight = false;
  }
}

fb.addEventListener("input", () => {
  updateLabels();
  sendControl();
});
lr.addEventListener("input", () => {
  updateLabels();
  sendControl();
});

stopBtn.addEventListener("click", async () => {
  fb.value = "0";
  lr.value = "0";
  updateLabels();
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), requestTimeoutMs);
  try {
    await fetch("/api/stop", { method: "GET", cache: "no-store", signal: ac.signal });
    statusEl.textContent = "Stopped";
  } catch (err) {
    statusEl.textContent = "Stop failed";
  } finally {
    clearTimeout(t);
  }
});

setInterval(sendControl, sendIntervalMs);
updateLabels();
sendControl();
