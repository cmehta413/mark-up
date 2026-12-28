// Spotify library panel: setup, sign-in, and browsing liked songs and playlists.

const DASHBOARD = "https://developer.spotify.com/dashboard";
const ERROR_HASH = "#library-error=";

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.includes("-") || key === "role") node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...children);
  return node;
}

async function api(path, body) {
  let response;
  try {
    response = await fetch(path, body && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Mark Up isn't responding. Check that it is still running.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.error || `Something went wrong (${response.status}).`);
  if (!data) throw new Error("Mark Up sent an unexpected reply.");
  return data;
}

function takeHashError() {
  if (!location.hash.startsWith(ERROR_HASH)) return "";
  let message = location.hash.slice(ERROR_HASH.length);
  try {
    message = decodeURIComponent(message);
  } catch {
    // Badly encoded: show it as it is.
  }
  history.replaceState(history.state, "", location.pathname + location.search);
  return message;
}

function errorBox(message, retry) {
  const box = el("div", { className: "lib-error", role: "alert" }, el("p", { textContent: message }));
  if (retry) box.append(el("button", { type: "button", className: "lib-button", textContent: "Retry", onclick: retry }));
  return box;
}

export function initLibrary({ root, openSong }) {
  let view = 0; // Changes with every screen, so late replies to an old screen are dropped.
  let playlists = [];
  let selected = "liked";
  let filterText = "";

  function draw(...children) {
    view += 1;
    root.replaceChildren(el("div", { className: "lib-view" }, ...children.filter(Boolean)));
    return view;
  }

  async function show(message = "") {
    message = takeHashError() || message;
    const mine = draw(el("p", { className: "lib-muted", role: "status", textContent: "Loading your library…" }));
    let status;
    try {
      status = await api("/api/library/status");
    } catch (error) {
      if (mine === view) draw(errorBox(error.message, () => show(message)));
      return;
    }
    if (mine !== view) return;
    if (!status.configured) drawSetup(status, message);
    else if (!status.connected) drawConnect(status, message);
    else drawBrowser(message);
  }

  function drawSetup(status, message, back) {
    const redirect = el("input", {
      id: "lib-redirect", className: "lib-input", readOnly: true, value: status.redirect, onfocus: () => redirect.select(),
    });
    const copied = el("p", { className: "lib-muted", role: "status" });
    const copy = el("button", {
      type: "button", className: "lib-button", textContent: "Copy", "aria-label": "Copy redirect address",
      onclick: async () => {
        try {
          await navigator.clipboard.writeText(status.redirect);
          copied.textContent = "Copied.";
        } catch {
          redirect.focus();
          redirect.select();
          copied.textContent = "Couldn't copy it. The address is selected, so press Command-C.";
        }
      },
    });

    const client = el("input", {
      id: "lib-client", className: "lib-input", autocomplete: "off", spellcheck: false, required: true,
    });
    const save = el("button", { type: "submit", className: "lib-button lib-primary", textContent: "Save" });
    const problem = el("div");
    let saving = false;
    const form = el("form", {
      className: "lib-form",
      onsubmit: async (event) => {
        event.preventDefault();
        if (saving) return;
        saving = true;
        save.textContent = "Saving…";
        problem.replaceChildren();
        const mine = view;
        try {
          const saved = await api("/api/library/client", { client_id: client.value.trim() });
          playlists = [];
          selected = "liked";
          filterText = "";
          if (mine !== view) return;
          drawConnect(saved);
          root.querySelector(".lib-primary").focus();
        } catch (error) {
          if (mine !== view) return;
          problem.replaceChildren(errorBox(error.message));
          client.focus();
        } finally {
          saving = false;
          save.textContent = "Save";
        }
      },
    },
    el("label", { htmlFor: "lib-client", textContent: "Client ID" }),
    el("div", { className: "lib-row" }, client, save), problem);

    draw(
      message && errorBox(message),
      el("p", { textContent: "Connect Spotify to browse your liked songs and playlists here." }),
      el("p", { className: "lib-muted", textContent:
        "This is optional. Following the current song works without it. Setting it up requires Spotify Premium." }),
      el("ol", { className: "lib-steps" },
        el("li", {}, "Open the ", el("a", {
          href: DASHBOARD, target: "_blank", rel: "noopener", textContent: "Spotify developer dashboard",
        }), " and sign in."),
        el("li", {}, "Create an app and tick Web API."),
        el("li", {},
          el("label", { htmlFor: "lib-redirect", textContent: "Add this exact redirect address to the app:" }),
          el("div", { className: "lib-row" }, redirect, copy), copied),
        el("li", {}, "Copy the app's Client ID and paste it below. The Client Secret isn't needed.", form)),
      back && el("button", { type: "button", className: "act lib-link", textContent: "Keep the current Client ID", onclick: back }),
    );
    if (back) client.focus();
  }

  function drawConnect(status, message) {
    draw(
      message && errorBox(message),
      el("p", { textContent: "Your Client ID is saved. Sign in to Spotify to see your liked songs and playlists." }),
      el("a", { href: "/api/library/login", className: "lib-button lib-primary", textContent: "Connect Spotify" }),
      el("button", {
        type: "button", className: "act lib-link", textContent: "Use a different Client ID",
        onclick: () => drawSetup(status, "", () => {
          drawConnect(status);
          root.querySelector(".lib-link").focus();
        }),
      }),
    );
  }

  function drawBrowser(message) {
    let songs = [];
    let next = null;
    let run = 0; // Changes with every playlist switch, so late replies for another playlist are dropped.
    let loadingMore = false;

    const select = el("select", {
      id: "lib-playlist", className: "lib-input",
      onchange: () => {
        selected = select.value;
        loadTracks();
      },
    });
    const filter = el("input", {
      id: "lib-filter", type: "search", className: "lib-input", value: filterText, autocomplete: "off",
      oninput: () => {
        filterText = filter.value;
        drawTracks();
      },
    });
    const playlistProblem = el("div");
    const summary = el("p", { className: "lib-muted", role: "status" });
    const list = el("ul", { className: "lib-tracks" });
    const problem = el("div");
    const more = el("button", {
      type: "button", className: "lib-button", textContent: "Load more", hidden: true, onclick: () => loadMore(),
    });

    const mine = draw(
      message && errorBox(message),
      el("div", { className: "lib-field" }, el("label", { htmlFor: "lib-playlist", textContent: "Playlist" }), select),
      playlistProblem,
      el("div", { className: "lib-field" }, el("label", { htmlFor: "lib-filter", textContent: "Filter loaded songs" }), filter),
      summary, list, problem, more,
    );

    function drawPlaylists(items) {
      select.replaceChildren(el("option", { value: "liked", textContent: "Liked songs" }),
        ...items.map((p) => el("option", { value: p.id, textContent: p.name || "Untitled playlist" })));
      select.value = selected;
    }

    function trackRow(song) {
      const art = song.artwork
        ? el("img", { className: "lib-art", alt: "", loading: "lazy", referrerPolicy: "no-referrer", src: song.artwork })
        : el("span", { className: "lib-art" });
      const button = el("button", { type: "button", className: "lib-track", title: [song.name, song.artist].filter(Boolean).join(" – "), onclick: () => openSong(song) }, art,
        el("span", { className: "lib-words" },
          el("span", { className: "lib-name", textContent: song.name }),
          el("span", { className: "lib-artist", textContent: song.artist })));
      if (song.note_count > 0) {
        button.append(el("span", {
          className: "lib-count", textContent: song.note_count === 1 ? "1 note" : `${song.note_count} notes`,
        }));
      }
      return el("li", {}, button);
    }

    function drawTracks() {
      if (loadingFirst) return;
      const words = filterText.trim().toLowerCase();
      const shown = words
        ? songs.filter((s) => [s.name, s.artist, s.album].some((t) => (t || "").toLowerCase().includes(words)))
        : songs;
      list.replaceChildren(...shown.map(trackRow));
      const hasMore = next !== null;
      if (!songs.length) summary.textContent = hasMore ? "No songs in this part of the list." : "There are no songs here yet.";
      else if (!shown.length) summary.textContent = `No matches in the ${songs.length} loaded.`;
      else if (words) summary.textContent = `${shown.length} of ${songs.length} loaded`;
      else summary.textContent = `${songs.length} ${songs.length === 1 ? "song" : "songs"}${hasMore ? " loaded" : ""}`;
      more.hidden = !hasMore;
    }

    // After a failure, find out whether Spotify needs connecting again. True means the screen has moved on.
    async function movedOn(error, current) {
      const status = await api("/api/library/status").catch(() => null);
      if (!current()) return true;
      if (!status || (status.configured && status.connected)) return false;
      if (status.configured) drawConnect(status, error.message);
      else drawSetup(status, error.message);
      return true;
    }

    const tracksUrl = (offset) => "/api/library/tracks?" + new URLSearchParams({ playlist: selected, offset });

    let loadingFirst = false;
    async function loadTracks() {
      const thisRun = ++run;
      const current = () => mine === view && thisRun === run;
      loadingFirst = true;
      loadingMore = false;
      songs = [];
      next = null;
      list.replaceChildren();
      problem.replaceChildren();
      more.hidden = true;
      more.textContent = "Load more";
      summary.textContent = "Loading songs…";
      try {
        const page = await api(tracksUrl(0));
        if (!current()) return;
        songs = page.items;
        next = page.next;
        loadingFirst = false;
        drawTracks();
      } catch (error) {
        if (!current() || await movedOn(error, current)) return;
        summary.textContent = "";
        problem.replaceChildren(errorBox(error.message, () => {
          select.focus();
          loadTracks();
        }));
      }
    }

    async function loadMore() {
      if (loadingMore || next === null) return;
      const thisRun = run;
      const current = () => mine === view && thisRun === run;
      loadingMore = true;
      more.textContent = "Loading…";
      problem.replaceChildren();
      try {
        const page = await api(tracksUrl(next));
        if (!current()) return;
        const had = list.children.length;
        const focused = document.activeElement === more;
        songs = songs.concat(page.items);
        next = page.next;
        drawTracks();
        if (focused && more.hidden) (list.children[had]?.firstChild || filter).focus();
      } catch (error) {
        if (!current() || await movedOn(error, current)) return;
        problem.replaceChildren(errorBox(error.message, () => {
          more.focus();
          loadMore();
        }));
      }
      loadingMore = false;
      more.textContent = "Load more";
    }

    async function loadPlaylists() {
      const current = () => mine === view;
      const found = [];
      playlistProblem.replaceChildren();
      try {
        for (let offset = 0; offset !== null;) {
          const page = await api(`/api/library/playlists?offset=${offset}`);
          if (!current()) return;
          found.push(...page.items);
          offset = page.next;
          if (found.length > playlists.length) drawPlaylists(playlists = [...found]);
        }
      } catch (error) {
        if (!current() || await movedOn(error, current)) return;
        playlistProblem.replaceChildren(errorBox(`Your playlists didn't finish loading. ${error.message}`, () => {
          select.focus();
          loadPlaylists();
        }));
        return;
      }
      playlists = found;
      const gone = selected !== "liked" && !found.some((p) => p.id === selected);
      if (gone) selected = "liked";
      drawPlaylists(playlists);
      if (gone) loadTracks();
    }

    drawPlaylists(playlists);
    loadTracks();
    loadPlaylists();
  }

  return { show: () => show() };
}
