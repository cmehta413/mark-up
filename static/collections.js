// Collections panel: ordered lists that pair song moments with film scenes, for planning edits.

const LAST_USED = "markup-collection";
const NEW = "new";

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.includes("-") || key === "role") node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...children.filter(Boolean));
  return node;
}

async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(path, method === "GET" ? undefined : {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body ?? {}),
    });
  } catch {
    throw new Error("Mark Up isn't responding. Check that it is still running.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(data?.error || `Something went wrong (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (!data && (method === "GET" || method === "POST")) throw new Error("Mark Up sent an unexpected reply.");
  return data;
}

const collectionUrl = (id, rest = "") => `/api/collections/${encodeURIComponent(id)}${rest}`;
const pairingUrl = (id) => `/api/pairings/${encodeURIComponent(id)}`;
const countText = (n) => (n === 1 ? "1 pairing" : `${n} pairings`);

function clock(ms) {
  const seconds = Math.floor(ms / 1000);
  const parts = [Math.floor(seconds / 60) % 60, seconds % 60];
  if (seconds >= 3600) parts.unshift(Math.floor(seconds / 3600));
  return parts.map((n, i) => (i ? String(n).padStart(2, "0") : n)).join(":");
}

function timeText({ start_ms: start, end_ms: end }) {
  if (start == null) return "";
  return end == null || end <= start ? clock(start) : `${clock(start)}–${clock(end)}`;
}

function webLink(text) {
  try {
    const url = new URL(text);
    return ["http:", "https:"].includes(url.protocol) ? url : null;
  } catch {
    return null;
  }
}

function lastUsed(id) {
  try {
    if (id === undefined) return localStorage.getItem(LAST_USED);
    localStorage.setItem(LAST_USED, id);
  } catch {
    // Storage is blocked: the most recently changed collection is offered instead.
  }
  return null;
}

function button(textContent, onclick, className = "col-button") {
  return el("button", { type: "button", className, textContent, onclick });
}

function errorBox(message, retry, retryText = "Retry") {
  return el("div", { className: "col-error", role: "alert" }, el("p", { textContent: message }),
    retry && button(retryText, retry));
}

function field(id, label, input, hint) {
  input.id = id;
  input.classList.add("col-input");
  return el("div", { className: "col-field" }, el("label", { htmlFor: id, textContent: label }), input, hint);
}

// The song side of a pairing: the lyric, or the time range when there is no lyric.
function momentWords(moment) {
  const time = timeText(moment);
  const main = moment.line_text
    ? el("span", { className: "col-lyric", textContent: moment.line_text })
    : el("span", { className: "col-range", textContent: time || "Whole song" });
  const song = [moment.name, moment.artist, moment.line_text && time].filter(Boolean).join(" · ");
  return el("span", { className: "col-words" }, main, el("span", { className: "col-song", textContent: song }));
}

export function initCollections({ root, playAt }) {
  let view = 0; // Changes with every screen, so late replies to an old screen are dropped.
  let screen = null;
  let draft = null; // { dirty() } while the screen has something to type into.
  let writes = Promise.resolve(); // Changes to lists run one at a time, and loads wait for them.
  let lateError = ""; // A change that failed after its screen was left.

  const hasDraft = () => Boolean(draft?.dirty());
  const canLeave = () => !hasDraft() || confirm("Discard what you typed?");
  const focusIsFree = () => document.activeElement === document.body || root.contains(document.activeElement);

  function queue(job) {
    const result = writes.then(job);
    writes = result.catch(() => {});
    return result;
  }

  function draw(...children) {
    const takeFocus = root.contains(document.activeElement);
    view += 1;
    draft = null;
    screen = el("div", { className: "col-view", tabIndex: -1 }, ...children);
    root.replaceChildren(screen);
    root.scrollTop = 0;
    if (root.parentElement) root.parentElement.scrollTop = 0;
    if (takeFocus) screen.focus({ preventScroll: true });
    return view;
  }

  function takeLateError() {
    const message = lateError;
    lateError = "";
    return message && errorBox(message);
  }

  // Runs a form's save once at a time. The fields are locked meanwhile, so nothing typed can be missed.
  function savingForm({ className = "col-form", saveText, busyText = "Saving…", body, onsave, oncancel }) {
    const save = el("button", { type: "submit", className: "col-button col-primary", textContent: saveText });
    const problem = el("div", { className: "col-problem" });
    const buttons = el("div", { className: "col-row" }, save, oncancel && button("Cancel", oncancel));
    const fields = el("fieldset", { className: "col-fields" }, ...body, problem, buttons);
    let saving = false;
    return el("form", {
      className,
      noValidate: true,
      onsubmit: async (event) => {
        event.preventDefault();
        if (saving) return;
        saving = true;
        const mine = view;
        const focused = fields.contains(document.activeElement) ? document.activeElement : save;
        problem.replaceChildren();
        save.textContent = busyText;
        fields.disabled = true;
        try {
          await onsave(() => mine === view);
        } catch (error) {
          if (mine !== view) return;
          fields.disabled = false;
          if (error.field) error.field.closest(".col-field").after(problem);
          else buttons.before(problem);
          problem.replaceChildren(errorBox(error.message));
          if (focusIsFree()) (error.field || focused).focus();
          problem.scrollIntoView({ block: "nearest" });
        } finally {
          saving = false;
          fields.disabled = false;
          save.textContent = saveText;
        }
      },
    }, fields);
  }

  function invalid(message, input) {
    const error = new Error(message);
    error.field = input;
    return error;
  }

  // ---- List of collections ----

  function openList() {
    const name = el("input", { type: "text", autocomplete: "off", maxLength: 120 });
    const status = el("p", { className: "col-muted", role: "status" });
    const list = el("div", { className: "col-list" });
    const mine = draw(
      savingForm({
        saveText: "Create",
        busyText: "Creating…",
        body: [field("col-new-name", "New collection", name)],
        onsave: async (current) => {
          const wanted = name.value.trim();
          if (!wanted) throw invalid("Give the collection a name.", name);
          const made = await api("/api/collections", "POST", { name: wanted });
          if (current()) openCollection(made.id);
        },
      }), button("Add a shared collection", () => canLeave() && openImport(), "col-link"), status, list);
    draft = { dirty: () => name.value.trim() !== "" };

    async function load() {
      status.textContent = "Loading collections…";
      list.replaceChildren();
      try {
        await writes;
        const found = await api("/api/collections");
        if (mine !== view) return;
        status.textContent = "";
        list.replaceChildren(...[takeLateError(), found.length ? el("ul", { className: "col-names" },
          ...found.map((c) => el("li", {}, el("button", {
            type: "button", className: "col-open", onclick: () => canLeave() && openCollection(c.id),
          }, el("span", { className: "col-name", textContent: c.name }),
          el("span", { className: "col-count", textContent: countText(c.count) })))))
          : el("div", { className: "col-empty" },
            el("p", { textContent: "No collections yet." }),
            el("p", { textContent: "A collection is an ordered list of ideas for an edit. Each one pairs a moment in a song with a film scene." }),
            el("p", { textContent: "To add one, select lyrics, then choose “Pair with a scene”." }))].filter(Boolean));
      } catch (error) {
        if (mine !== view) return;
        status.textContent = "";
        list.replaceChildren(errorBox(error.message, () => {
          screen.focus({ preventScroll: true });
          load();
        }));
      }
    }
    load();
  }

  // ---- Adding a friend's collection ----

  function openImport() {
    const code = el("textarea", { rows: 5, autocomplete: "off", spellcheck: false, placeholder: "markup1.…" });
    const file = el("input", { type: "file", accept: ".txt,text/plain" });
    file.addEventListener("change", async () => {
      if (!file.files[0]) return;
      if (file.files[0].size > 900000) { code.value = ""; file.value = ""; alert("That file is too large to be a share code."); return; }
      code.value = await file.files[0].text();
    });
    draw(
      button("All collections", () => canLeave() && openList(), "col-link"),
      el("h3", { className: "col-title", textContent: "Add a shared collection" }),
      savingForm({
        saveText: "Add collection",
        busyText: "Adding…",
        body: [
          field("col-code", "Paste a friend’s share code", code, "You can paste the whole message. It is added as a new collection, and nothing you have changes."),
          field("col-file", "Or choose a file", file),
        ],
        onsave: async (current) => {
          if (!code.value.trim()) throw invalid("Paste a share code or choose a file.", code);
          const made = await api("/api/collections/import", "POST", { code: code.value });
          if (current()) openCollection(made.id);
        },
      }));
    draft = { dirty: () => code.value.trim() !== "" };
    code.focus();
  }

  // ---- One collection ----

  async function openCollection(id, showId, failure = "") {
    const back = () => button("All collections", () => canLeave() && openList(), "col-link");
    const mine = draw(back(), el("p", { className: "col-muted", role: "status", textContent: "Loading collection…" }));
    let collection;
    try {
      await writes;
      collection = await api(collectionUrl(id));
    } catch (error) {
      if (mine === view) {
        screen.replaceChildren(back(), errorBox([failure, error.message].filter(Boolean).join(" "),
          () => openCollection(id, showId, failure)));
      }
      return;
    }
    if (mine !== view) return;
    drawCollection(collection, back(), showId);
  }

  function drawCollection(collection, back, showId) {
    const { id } = collection;
    const mine = view;
    const current = () => mine === view;
    let name = collection.name;
    let items = collection.pairings.map(pairingItem);
    let saved = [...items]; // The order the server has.

    const head = el("div", { className: "col-head" });
    const shared = el("div", { className: "col-list" });
    const status = el("p", { className: "col-muted", role: "status" });
    const problem = el("div", { className: "col-problem" });
    const total = el("p", { className: "col-muted" });
    const list = el("ol", { className: "col-pairings" });
    const empty = el("div", { className: "col-empty" },
      el("p", { textContent: "Nothing in this collection yet." }),
      el("p", { textContent: "Select lyrics, then choose “Pair with a scene”." }));

    const reload = () => canLeave() && openCollection(id);

    function fail(message, retry, retryText) {
      if (current()) {
        status.textContent = "";
        problem.replaceChildren(errorBox(message, retry, retryText));
      } else lateError = message;
    }

    function drawHead(focusRename) {
      draft = null;
      const rename = button("Rename", drawRename);
      const share = button("Share", () => drawShare(share), "col-button col-primary");
      const remove = button("Delete collection", () => deleteCollection(remove), "col-button col-danger");
      head.replaceChildren(
        el("h3", { className: "col-title", textContent: name }),
        total,
        el("div", { className: "col-row" }, share, rename,
          el("a", { className: "col-button", href: collectionUrl(id, "/export"), download: "", textContent: "Export as Markdown" }),
          remove), shared);
      shared.replaceChildren();
      if (focusRename) rename.focus();
    }

    // Copies the share code, and always shows it too in case the browser refuses the clipboard.
    async function drawShare(control) {
      if (control.disabled) return;
      control.disabled = true;
      try {
        await writes;
        const { code } = await api(collectionUrl(id, "/share"));
        if (!current()) return;
        const box = el("textarea", { rows: 4, readOnly: true, value: code });
        const said = el("p", { className: "col-muted", role: "status" });
        const copy = async () => {
          try {
            await navigator.clipboard.writeText(code);
            said.textContent = "Copied. Paste it in a message to a friend.";
          } catch {
            box.focus();
            box.select();
            said.textContent = "Press Command-C to copy the code.";
          }
        };
        const save = button("Save as file", () => {
          const link = el("a", { href: URL.createObjectURL(new Blob([code], { type: "text/plain" })),
            download: (name.replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "") || "collection") + ".markup.txt" });
          link.click();
          setTimeout(() => URL.revokeObjectURL(link.href), 10000);
        });
        shared.replaceChildren(field("col-share", "Share code", box, "It includes the quoted lyrics, films and ideas in this collection, but none of your other notes."),
          said, el("div", { className: "col-row" }, button("Copy again", copy), save));
        await copy();
      } catch (error) {
        fail(error.message, () => { problem.replaceChildren(); drawShare(control); });
      } finally { control.disabled = false; }
    }

    function drawRename() {
      const input = el("input", { type: "text", autocomplete: "off", maxLength: 120, value: name });
      head.replaceChildren(savingForm({
        saveText: "Save name",
        body: [field("col-rename", "Collection name", input)],
        oncancel: () => canLeave() && drawHead(true),
        onsave: async () => {
          const wanted = input.value.trim();
          if (!wanted) throw invalid("Give the collection a name.", input);
          const renamed = await api(collectionUrl(id), "PUT", { name: wanted });
          if (!current()) return;
          name = renamed?.name || wanted;
          drawHead(focusIsFree());
        },
      }));
      draft = { dirty: () => input.value.trim() !== name };
      input.focus();
      input.select();
    }

    async function deleteCollection(control) {
      if (control.disabled) return;
      const what = items.length ? `This also deletes its ${countText(items.length)}. ` : "It has no pairings. ";
      if (!confirm(`Delete “${name}”? ${what}Your song notes aren't affected. This can't be undone.`)) return;
      control.disabled = true;
      control.textContent = "Deleting…";
      problem.replaceChildren();
      try {
        await queue(() => api(collectionUrl(id), "DELETE"));
      } catch (error) {
        if (error.status !== 404) {
          control.disabled = false;
          control.textContent = "Delete collection";
          fail(error.message);
          if (current() && focusIsFree()) control.focus();
          return;
        }
      }
      if (current()) {
        screen.focus({ preventScroll: true });
        openList();
      }
    }

    function arrange() {
      const focused = document.activeElement;
      list.append(...items.map((item) => item.node));
      if (list.contains(focused)) focused.focus({ preventScroll: true });
      items.forEach((item, i) => {
        item.up.hidden = item.down.hidden = items.length < 2;
        // Not "disabled": that would drop keyboard focus when an item reaches either end.
        item.up.setAttribute("aria-disabled", i === 0);
        item.down.setAttribute("aria-disabled", i === items.length - 1);
      });
      total.textContent = countText(items.length);
      list.hidden = !items.length;
      empty.hidden = items.length > 0;
    }

    function move(item, step, control) {
      const from = items.indexOf(item);
      const to = from + step;
      if (to < 0 || to >= items.length) return;
      items.splice(from, 1);
      items.splice(to, 0, item);
      problem.replaceChildren();
      arrange();
      control.focus({ preventScroll: true });
      item.node.scrollIntoView({ block: "nearest" });
      status.textContent = `Moved to ${to + 1} of ${items.length}.`;
      queue(async () => {
        if (items.every((other, i) => other === saved[i])) return;
        const sent = [...items];
        await api(collectionUrl(id, "/order"), "PUT", { ids: sent.map((other) => other.pairing.id) });
        saved = sent;
      }).catch((error) => {
        items = [...saved];
        arrange();
        fail(`The new order wasn't saved. ${error.message}`, reload, "Reload collection");
        if (current() && item.node.contains(document.activeElement)) item.node.scrollIntoView({ block: "nearest" });
      });
    }

    async function deletePairing(item, control) {
      if (control.disabled) return;
      if (!confirm("Delete this pairing? This can't be undone.")) return;
      control.disabled = true;
      control.textContent = "Deleting…";
      problem.replaceChildren();
      try {
        await queue(async () => {
          await api(pairingUrl(item.pairing.id), "DELETE").catch((error) => {
            if (error.status !== 404) throw error;
          });
          saved = saved.filter((other) => other !== item);
          const at = items.indexOf(item);
          items = items.filter((other) => other !== item);
          const takeFocus = current() && (document.activeElement === document.body || item.node.contains(document.activeElement));
          item.node.remove();
          arrange();
          status.textContent = "Pairing deleted.";
          if (takeFocus) (items[Math.min(at, items.length - 1)]?.node || screen).focus();
        });
      } catch (error) {
        control.disabled = false;
        control.textContent = "Delete";
        fail(`The pairing wasn't deleted. ${error.message}`);
        if (current() && focusIsFree()) control.focus();
      }
    }

    function pairingItem(pairing) {
      const { film, scene, film_time: filmTime, idea } = pairing;
      const link = webLink(pairing.link);
      const item = { pairing };
      const about = pairing.line_text || film || scene || idea || pairing.name;
      const act = (text, run, className) => {
        const control = button(text, () => run(control), className);
        control.setAttribute("aria-label", `${text}: ${about}`);
        return control;
      };
      item.up = act("Move up", (control) => move(item, -1, control));
      item.down = act("Move down", (control) => move(item, 1, control));
      const art = webLink(pairing.artwork);
      item.node = el("li", { className: "col-pairing", tabIndex: -1 },
        el("button", { type: "button", className: "col-moment", title: "Play this moment", onclick: () => playAt(pairing) },
          art?.protocol === "https:" && el("img", { className: "col-art", alt: "", loading: "lazy", referrerPolicy: "no-referrer", src: art.href }),
          momentWords(pairing)),
        (film || filmTime) && el("p", { className: "col-film" },
          film && el("span", { className: "col-film-name", textContent: film }),
          filmTime && el("span", { className: "col-film-time", textContent: film ? ` at ${filmTime}` : `At ${filmTime}` })),
        scene && el("p", { className: "col-text", textContent: scene }),
        idea && el("p", { className: "col-text" }, el("span", { className: "col-label", textContent: "Idea: " }), idea),
        link && el("p", {}, el("a", {
          href: link.href, target: "_blank", rel: "noopener noreferrer", textContent: `Open link (${link.hostname})`,
        })),
        el("div", { className: "col-row" }, item.up, item.down,
          act("Edit", () => canLeave() && openEdit(pairing, id)),
          act("Delete", (control) => deletePairing(item, control), "col-button col-danger")));
      return item;
    }

    drawHead();
    arrange();
    screen.replaceChildren(...[back, takeLateError(), head, status, problem, list, empty].filter(Boolean));
    const shown = items.find((item) => item.pairing.id === showId);
    if (shown) {
      if (focusIsFree()) shown.node.focus({ preventScroll: true });
      shown.node.scrollIntoView({ block: "center" });
    }
  }

  // ---- Pairing forms ----

  function sceneFields(start = {}) {
    const inputs = {
      film: el("input", { type: "text", autocomplete: "off" }),
      scene: el("textarea", { rows: 3 }),
      film_time: el("input", { type: "text", autocomplete: "off" }),
      link: el("input", { type: "url", autocomplete: "off", spellcheck: false }),
      idea: el("textarea", { rows: 3 }),
    };
    const entries = Object.entries(inputs);
    for (const [key, input] of entries) input.value = start[key] || "";
    const original = Object.fromEntries(entries.map(([key, input]) => [key, input.value.trim()]));
    return {
      film: inputs.film,
      nodes: [
        el("p", { className: "col-muted", textContent: "Fill in at least one of film, scene or idea." }),
        field("col-film", "Film", inputs.film),
        field("col-scene", "Scene", inputs.scene),
        field("col-film-time", "Film time, such as 1:02:15", inputs.film_time),
        field("col-link", "Link", inputs.link),
        field("col-idea", "Idea", inputs.idea),
      ],
      dirty: () => entries.some(([key, input]) => input.value.trim() !== original[key]),
      read() {
        const values = Object.fromEntries(entries.map(([key, input]) => [key, input.value.trim()]));
        if (!values.film && !values.scene && !values.idea) throw invalid("Add a film, a scene or an idea.", inputs.film);
        if (values.link && !webLink(values.link)) {
          throw invalid("The link needs to start with http:// or https://.", inputs.link);
        }
        return values;
      },
    };
  }

  const momentBox = (moment) => el("div", { className: "col-chosen" }, momentWords(moment));

  function openEdit(pairing, collectionId) {
    const fields = sceneFields(pairing);
    draw(el("h3", { className: "col-title", textContent: "Edit pairing" }), momentBox(pairing), savingForm({
      saveText: "Save",
      body: fields.nodes,
      oncancel: () => canLeave() && openCollection(collectionId, pairing.id),
      onsave: async (current) => {
        await api(pairingUrl(pairing.id), "PUT", fields.read());
        if (current()) openCollection(collectionId, pairing.id, "Your changes were saved, but the collection didn't load.");
      },
    }));
    draft = { dirty: fields.dirty };
    fields.film.focus({ preventScroll: true });
  }

  function add(moment) {
    if (hasDraft() && !confirm("You have unsaved text in Collections. Discard it and start a new pairing?")) {
      attach();
      return false;
    }
    const fields = sceneFields();
    const select = el("select", { onchange: () => showNewName(true) });
    const newName = el("input", { type: "text", autocomplete: "off", maxLength: 120 });
    const newField = field("col-choice-name", "New collection name", newName);
    const choiceProblem = el("div", { className: "col-problem" });
    let choices = [];
    let madeHere = [];

    function showNewName(focus) {
      newField.hidden = select.value !== NEW;
      if (focus && !newField.hidden) newName.focus();
    }

    function fillChoices(placeholder, value) {
      select.replaceChildren(
        ...(placeholder ? [el("option", { value: "", textContent: placeholder })] : []),
        ...choices.map((c) => el("option", { value: String(c.id), textContent: c.name })),
        el("option", { value: NEW, textContent: "New collection…" }));
      select.value = value;
      showNewName();
    }

    const mine = draw(el("h3", { className: "col-title", textContent: "New pairing" }), momentBox(moment), savingForm({
      saveText: "Save pairing",
      body: [field("col-choice", "Collection", select), choiceProblem, newField, ...fields.nodes],
      oncancel: () => canLeave() && openList(),
      onsave: async (current) => {
        const values = fields.read();
        if (!select.value) throw invalid("Choose a collection first.", select);
        if (select.value === NEW) {
          const wanted = newName.value.trim();
          if (!wanted) throw invalid("Give the new collection a name.", newName);
          const made = await api("/api/collections", "POST", { name: wanted });
          // Keep it selected, so trying again after a failure doesn't create it twice.
          madeHere.push(made);
          choices = [made, ...choices];
          newName.value = "";
          fillChoices("", String(made.id));
          if (!current()) return;
        }
        const id = select.value;
        let made;
        try {
          made = await api(collectionUrl(id, "/pairings"), "POST", {
            uri: moment.uri,
            start_ms: moment.start_ms ?? null,
            end_ms: moment.end_ms ?? null,
            line_text: moment.line_text || "",
            ...values,
          });
        } catch (error) {
          if (error.status === 404 && current()) {
            madeHere = madeHere.filter((c) => String(c.id) !== id);
            loadChoices();
          }
          throw error;
        }
        lastUsed(id);
        if (current()) openCollection(id, made.id, "Your pairing was saved, but the collection didn't load.");
      },
    }));
    draft = { dirty: () => fields.dirty() || newName.value.trim() !== "" };

    async function loadChoices() {
      const before = select.value;
      choiceProblem.replaceChildren();
      fillChoices("Loading collections…", before === NEW ? NEW : "");
      try {
        await writes;
        const found = await api("/api/collections");
        if (mine !== view) return;
        // One made here while this was loading may be missing from the reply.
        choices = [...madeHere.filter((c) => !found.some((other) => other.id === c.id)), ...found];
        const has = (id) => choices.some((c) => String(c.id) === id);
        const picked = select.value || before;
        if (picked === NEW || has(picked)) fillChoices("", picked);
        else if (picked) fillChoices("Choose a collection", ""); // It was deleted: never swap in another unasked.
        else fillChoices("", has(lastUsed()) ? lastUsed() : String(choices[0]?.id ?? NEW));
      } catch (error) {
        if (mine !== view) return;
        fillChoices("Choose a collection", select.value);
        choiceProblem.replaceChildren(errorBox(`Your collections didn't load. ${error.message}`, () => {
          select.focus();
          loadChoices();
        }));
      }
    }
    loadChoices();
    fields.film.focus({ preventScroll: true });
    return true;
  }

  function attach() {
    if (screen.parentNode !== root) root.replaceChildren(screen);
  }

  function show() {
    if (hasDraft()) attach();
    else openList();
  }

  return { show, add, hasDraft };
}
