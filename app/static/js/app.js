// Wires the form: samples, voice recording, submit, and result rendering.

import { renderCard } from "./card.js";
import { startRecording } from "./recorder.js";

const $ = (id) => document.getElementById(id);
const form = $("triage-form");
const text = $("text");
const status = $("form-status");
const result = $("result");
const recordBtn = $("record");
const recordStatus = $("record-status");
let voiceBlob = null;
let recording = null;

async function loadSamples() {
  const res = await fetch("/api/samples");
  if (!res.ok) return;
  for (const s of await res.json()) {
    const b = Object.assign(document.createElement("button"), { type: "button", className: "chip", textContent: s.title });
    b.addEventListener("click", () => {
      text.value = s.text;
      form.requestSubmit();
    });
    $("sample-buttons").append(b);
  }
}

async function finishRecording() {
  const current = recording;
  recording = null;
  recordBtn.setAttribute("aria-pressed", "false");
  recordBtn.textContent = "Record voice note";
  try {
    voiceBlob = await current.stop();
    recordStatus.textContent = "Voice note ready. It will be sent with your request.";
  } catch {
    voiceBlob = null;
    recordStatus.textContent = "Could not process the recording. Please type instead.";
  }
}

recordBtn.addEventListener("click", async () => {
  if (recording) return finishRecording();
  try {
    recording = await startRecording();
    recording.done.then(() => recording && finishRecording());
    voiceBlob = null;
    recordBtn.setAttribute("aria-pressed", "true");
    recordBtn.textContent = "Stop recording";
    recordStatus.textContent = "Recording… press Stop when done.";
  } catch {
    recordStatus.textContent = "Microphone not available. Please type instead.";
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (recording) await finishRecording();
  const data = new FormData();
  data.append("text", text.value);
  const photo = $("photo").files[0];
  if (photo) data.append("photo", photo);
  if (voiceBlob) data.append("voice", voiceBlob, "voice.wav");

  const submit = $("submit");
  submit.disabled = true;
  status.textContent = "Working on your action plan…";
  try {
    const res = await fetch("/api/triage", { method: "POST", body: data });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      status.textContent = typeof body.detail === "string" ? body.detail : "Something went wrong. If this is an emergency, call 112.";
      return;
    }
    status.textContent = "";
    result.replaceChildren(...renderCard(body));
    result.hidden = false;
    $("result-h").focus();
  } catch {
    status.textContent = "No connection. If this is an emergency, call 112.";
  } finally {
    submit.disabled = false;
  }
});

loadSamples();
