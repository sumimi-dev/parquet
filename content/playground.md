---
title: "Open a Parquet file in your browser"
description: "The measuring tool, as a WebAssembly module: pick a file, and see what every command says about it — the facts, the columns, the pages, what a lookup reads."
lede: "The same code that measures the files on this site, compiled to WebAssembly and running in your page. Nothing is uploaded: the file stays in your browser."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/playground/"
raw: true
---

<div class="playground">
  <p class="page-lede">
    The same code that measures the files on this site, compiled to WebAssembly and
    running in your page. **Nothing is uploaded** — the file stays in your browser.
  </p>

  <div class="pg-drop" id="pg-drop">
    <p><strong>Drop a Parquet file here</strong>, or</p>
    <p>
      <input type="file" id="pg-file" accept=".parquet">
      <button type="button" id="pg-sample">use the sample file</button>
    </p>
    <p class="pg-note" id="pg-note">loading the module…</p>
  </div>

  <div id="pg-results" hidden>
    <h2 id="pg-file-name"></h2>
    <div id="pg-commands"></div>
  </div>
</div>

<style>
.pg-drop {
  border: 2px dashed var(--border, #d5d5d5);
  border-radius: 8px;
  padding: 1.5rem;
  text-align: center;
  margin: 1.5rem 0;
}
.pg-drop.drag { border-color: #f97316; }
.pg-note { color: #666; font-size: 0.9rem; }
.pg-cmd { margin: 1.5rem 0; }
.pg-cmd h3 {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 1rem;
  margin: 0 0 0.35rem;
}
.pg-cmd pre {
  background: rgba(127, 127, 127, 0.08);
  padding: 0.75rem 1rem;
  overflow-x: auto;
  font-size: 0.85rem;
  border-radius: 6px;
}
.pg-err { color: #b45309; }
</style>

<script src="../assets/pqt-wasm.js"></script>
<script>
(function () {
  "use strict";

  // The commands, in the order they answer a question: what is this file, what
  // is in it, what does it look like inside, and what does a lookup cost.
  var COMMANDS = [
    { title: "pqt info", request: { command: "info" } },
    { title: "pqt schema", request: { command: "schema" } },
    { title: "pqt columns", request: { command: "columns" } },
    { title: "pqt page --column id", request: { command: "page", column: "id", bytes: 12 } },
    {
      title: "pqt lookup --column id --op > --value 1001000",
      request: {
        command: "lookup",
        condition: { column: "id", op: ">", value: 1001000 },
      },
    },
    { title: "pqt advise", request: { command: "advise" } },
    { title: "pqt validate", request: { command: "validate" } },
  ];

  var note = document.getElementById("pg-note");

  function say(text) {
    note.textContent = text;
  }

  function show(fileName, bytes) {
    var results = document.getElementById("pg-results");
    var commands = document.getElementById("pg-commands");
    document.getElementById("pg-file-name").textContent =
      fileName + " — " + bytes.length.toLocaleString() + " bytes";
    commands.innerHTML = "";
    results.hidden = false;

    COMMANDS.forEach(function (command) {
      var section = document.createElement("div");
      section.className = "pg-cmd";
      var heading = document.createElement("h3");
      heading.textContent = command.title;
      var block = document.createElement("pre");
      section.appendChild(heading);
      section.appendChild(block);
      commands.appendChild(section);

      var answer;
      try {
        answer = PQT.call(command.request, bytes);
      } catch (error) {
        block.innerHTML = '<span class="pg-err">' + error.message + "</span>";
        return;
      }
      if (answer && answer.error) {
        block.innerHTML = '<span class="pg-err">' + answer.error + "</span>";
        return;
      }
      block.textContent = JSON.stringify(answer, null, 2);
    });
  }

  function readFile(file) {
    file.arrayBuffer().then(function (buffer) {
      show(file.name, new Uint8Array(buffer));
    });
  }

  PQT.load("../assets/pqt.wasm")
    .then(function () {
      say("ready — drop a file, or use the sample.");
      document.getElementById("pg-sample").addEventListener("click", function () {
        fetch("../sample/events.parquet")
          .then(function (response) { return response.arrayBuffer(); })
          .then(function (buffer) {
            show("events.parquet (the sample)", new Uint8Array(buffer));
          });
      });
      document.getElementById("pg-file").addEventListener("change", function (event) {
        if (event.target.files.length) readFile(event.target.files[0]);
      });
      var drop = document.getElementById("pg-drop");
      ["dragenter", "dragover"].forEach(function (name) {
        drop.addEventListener(name, function (event) {
          event.preventDefault();
          drop.classList.add("drag");
        });
      });
      ["dragleave", "drop"].forEach(function (name) {
        drop.addEventListener(name, function (event) {
          event.preventDefault();
          drop.classList.remove("drag");
        });
      });
      drop.addEventListener("drop", function (event) {
        if (event.dataTransfer.files.length) readFile(event.dataTransfer.files[0]);
      });
    })
    .catch(function (error) {
      say("the module did not load: " + error.message);
    });
})();
</script>
