const $ = id => document.getElementById(id);
const symbols = {add: "+", sub: "−", mul: "×", div: "÷"};
const ops = {"+": "add", "-": "sub", "*": "mul", "/": "div"};
const pretty = value => value.replace(".", ",").replace("-", "−");
const operand = /^-?\d{1,12}(?:\.\d{0,8})?$/;
const trimPoint = text => text.replace(/\.$/, "");
let input = "0", first = "", op = "", done = false, busy = false;

function render(message = "") {
  const size = input.length > 14 ? 24 : input.length > 8 ? 32 : 54;
  $("display").style.fontSize = size + "px";
  $("display").textContent = pretty(input || "0");
  if (!done) $("expression").textContent = op ? pretty(first) + " " + symbols[op] : "";
  $("notice").textContent = message;
}
function reset() {
  input = "0";
  first = op = "";
  done = false;
}

function historyRow(row) {
  const li = document.createElement("li");
  const formula = document.createElement("div");
  const meta = document.createElement("small");
  const result = document.createElement("strong");
  formula.textContent = [pretty(row.a), symbols[row.op], pretty(row.b)].join(" ");
  meta.textContent = new Date(row.created_at).toLocaleString("ru-RU") + " · " + row.pod;
  result.textContent = pretty(row.result);
  formula.append(meta);
  li.append(formula, result);
  return li;
}

async function refresh() {
  $("refresh").disabled = true;
  try {
    const response = await fetch("/api/calculations", {cache: "no-store"});
    if (!response.ok) throw new Error();
    const rows = await response.json();
    $("rows").replaceChildren(...rows.map(historyRow));
    $("empty").hidden = rows.length > 0;
    $("empty").textContent = "Здесь появятся последние 20 вычислений.";
    $("connection").textContent = "База подключена";
    $("connection").className = "online";
  } catch {
    $("connection").textContent = "История недоступна";
    $("connection").className = "";
    $("empty").textContent = "Проверьте соединение и обновите историю.";
  } finally {
    $("refresh").disabled = false;
  }
}

async function solve() {
  busy = true;
  try {
    const response = await fetch("/api/calculations", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({a: first, b: trimPoint(input), op}),
    });
    if (!response.ok) {
      if (response.status !== 422) throw new Error();
      const {detail} = await response.json();
      return render(typeof detail === "string" ? detail : "Проверьте числа.");
    }
    const row = await response.json();
    $("expression").textContent = [pretty(row.a), symbols[op], pretty(row.b), "="].join(" ");
    $("node").textContent = row.pod;
    input = row.result;
    first = op = "";
    done = true;
    render();
    await refresh();
  } catch {
    render("Не удалось получить ответ от сервера.");
  } finally {
    busy = false;
  }
}

async function press(key) {
  if (busy) return;
  if (key === "Escape") {
    reset();
  } else if (key === "=" || key === "Enter") {
    if (op && input) await solve();
    return;
  } else if (Object.hasOwn(ops, key)) {
    if (op && input) {
      await solve();
      if (!done) return;
    }
    if (input) {
      if (!operand.test(input)) return render("Результат слишком длинный для нового ввода.");
      first = trimPoint(input);
    }
    op = ops[key];
    input = "";
    done = false;
  } else if (key === "Backspace") {
    if (done) reset();
    else if (!input) { input = first; first = op = ""; }
    else { input = input.slice(0, -1); if (!input || input === "-") input = "0"; }
  } else if (key === "sign") {
    done = false;
    input = input.startsWith("-") ? input.slice(1) : "-" + (input || "0");
  } else if (/^[0-9.,]$/.test(key)) {
    if (done) reset();
    const decimal = key === "." || key === ",";
    if (decimal && input.includes(".")) return;
    const next = decimal ? (input || "0") + "." : input.replace(/^(-?)0$/, "$1") + key;
    if (!operand.test(next)) return render("До 12 цифр до запятой и до 8 после неё.");
    input = next;
  } else return;
  render();
}

document.querySelector(".keys").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (button) press(button.dataset.key ?? button.textContent);
});
document.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === "Enter" && event.target.matches("button:focus-visible, a")) return;
  if (/^[0-9.,+*/=\-]$/.test(event.key) || ["Backspace", "Enter", "Escape"].includes(event.key)) {
    event.preventDefault();
    press(event.key);
  }
});
$("refresh").addEventListener("click", refresh);
refresh();
