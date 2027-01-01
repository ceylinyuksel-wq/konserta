const $ = (id) => document.getElementById(id);

async function post(url, body) {
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return await response.json();
  } catch {
    return { ok: false, message: "The application is not responding. Is main.py still running?" };
  }
}

function show(element, text, isError = false) {
  element.textContent = text;
  element.hidden = !text;
  element.classList.toggle("error", isError);
}

// Disables the button and shows e.g. "Generating..." until the work is done
async function whileBusy(button, busyText, work) {
  const label = button.textContent;
  button.disabled = true;
  button.textContent = busyText;
  try { await work(); } finally {
    button.disabled = false;
    button.textContent = label;
  }
}

$("generate").addEventListener("click", () =>
  whileBusy($("generate"), "Generating...", async () => {
    show($("agent-message"), "");
    const reply = await post("/api/generate", { question: $("question").value });
    if (reply.ok) $("sql").value = reply.sql;      // only shown, not executed
    else show($("agent-message"), reply.message, true);
  }));

$("run").addEventListener("click", () =>
  whileBusy($("run"), "Running...", async () => {
    $("results").replaceChildren();
    show($("result-message"), "");
    const reply = await post("/api/run", { sql: $("sql").value });
    if (!reply.ok) return show($("result-message"), reply.message, true);
    if (!reply.rows.length) return show($("result-message"), "The query returned no rows.");
    const count = reply.truncated
      ? `First ${reply.rows.length} rows (there are more)`
      : `${reply.rows.length} row${reply.rows.length === 1 ? "" : "s"}`;
    show($("result-message"), `${count} · ${reply.elapsed_ms} ms`);
    $("results").append(buildTable(reply.columns, reply.rows));
  }));

function buildTable(columns, rows) {
  const table = document.createElement("table");
  const head = table.createTHead().insertRow();
  for (const name of columns) {
    const th = document.createElement("th");
    th.textContent = name;
    head.append(th);
  }
  const body = table.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const value of row) tr.insertCell().textContent = value ?? "NULL";
  }
  return table;
}
