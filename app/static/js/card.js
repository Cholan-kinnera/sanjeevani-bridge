// Renders the action card. All model output goes through textContent, never innerHTML.

const URGENCY = {
  critical: { icon: "⚠", text: "CRITICAL: call 112 now" },
  urgent: { icon: "!", text: "URGENT: see a doctor today" },
  routine: { icon: "i", text: "ROUTINE: book a doctor visit" },
};

const SOURCE = { text: "from your text", voice: "from voice note", photo: "from photo" };

const GROUPS = [
  ["patient", "Patient"],
  ["symptoms", "Symptoms"],
  ["conditions", "Known conditions"],
  ["medicines", "Medicines"],
  ["allergies", "Allergies"],
  ["timeline", "Timeline"],
];

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

function list(tag, items, cls) {
  return el(tag, { className: cls || "" }, ...items.map((t) => el("li", { textContent: t })));
}

function section(title, ...content) {
  return el("section", { className: "block" }, el("h3", { textContent: title }), ...content);
}

export function renderCard(card) {
  const u = URGENCY[card.urgency];
  const nodes = [
    el(
      "h2",
      { id: "result-h", className: `badge badge-${card.urgency}`, tabIndex: -1 },
      el("span", { className: "badge-icon", textContent: u.icon, ariaHidden: "true" }),
      u.text,
    ),
  ];
  if (card.call_112) {
    nodes.push(el("a", { className: "call", href: "tel:112", textContent: "Call 112 (Emergency)" }));
  }
  if (card.warnings.length) {
    nodes.push(el("div", { className: "warn", role: "note" }, ...card.warnings.map((w) => el("p", { textContent: w }))));
  }
  nodes.push(section("Do this now", list("ol", card.actions, "actions")));
  if (card.ai_actions.length) {
    nodes.push(section("More steps suggested by AI (check before acting)", list("ul", card.ai_actions)));
  }
  if (card.red_flags.length) {
    nodes.push(
      section(
        "Why this urgency",
        el(
          "ul",
          { className: "flags" },
          ...card.red_flags.map((f) =>
            el(
              "li",
              {},
              el("strong", { textContent: `${f.label} ` }),
              el("span", { className: "src", textContent: `(${SOURCE[f.source]})` }),
              el("small", { className: "cite", textContent: `Guidance: ${f.citation}` }),
            ),
          ),
        ),
      ),
    );
  }
  if (card.extraction) nodes.push(handover(card.extraction));
  nodes.push(el("p", { className: "disclaimer", textContent: card.disclaimer }));
  return nodes;
}

function handover(x) {
  const form = el("form", { className: "handover", noValidate: true });
  form.append(el("p", { className: "hint", textContent: "Untick anything that is wrong, then share with the doctor or ambulance." }));
  let n = 0;
  for (const [key, title] of GROUPS) {
    if (!x[key].length) continue;
    const fs = el("fieldset", {}, el("legend", { textContent: title }));
    for (const fact of x[key]) {
      const id = `fact-${n++}`;
      const box = el("input", { type: "checkbox", id, checked: true, value: fact.value });
      box.dataset.group = title;
      fs.append(
        el(
          "div",
          { className: "fact" },
          box,
          el("label", { htmlFor: id }, fact.value, el("span", { className: "src", textContent: ` (${SOURCE[fact.source]})` })),
        ),
      );
    }
    form.append(fs);
  }
  if (x.unknowns.length) form.append(section("Still unknown", list("ul", x.unknowns)));
  if (x.follow_up_questions.length) form.append(section("Ask next", list("ol", x.follow_up_questions)));

  const status = el("p", { className: "status", role: "status" });
  const button = el("button", { type: "submit", className: "primary", textContent: "Confirm and share handover" });
  form.append(button, status);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    status.textContent = await share(handoverText(form, x));
  });
  return section("Patient handover", form);
}

function handoverText(form, x) {
  const lines = ["PATIENT HANDOVER (confirmed by family/bystander, not a diagnosis)"];
  let group = "";
  for (const box of form.querySelectorAll("input[type=checkbox]:checked")) {
    if (box.dataset.group !== group) lines.push(`\n${(group = box.dataset.group)}:`);
    lines.push(`- ${box.value}`);
  }
  if (x.unknowns.length) lines.push("\nUnknown:", ...x.unknowns.map((u) => `- ${u}`));
  return lines.join("\n");
}

async function share(text) {
  try {
    if (navigator.share) {
      await navigator.share({ title: "Patient handover", text });
      return "Shared.";
    }
    await navigator.clipboard.writeText(text);
    return "Copied. Paste it into WhatsApp or SMS, or show this screen.";
  } catch {
    return "Could not share automatically. Show this screen to the doctor.";
  }
}
