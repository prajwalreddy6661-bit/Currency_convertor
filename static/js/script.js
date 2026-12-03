const symbols = { INR: "₹", USD: "$", EUR: "€", GBP: "£" };
const form = document.querySelector("#conversion-form");
const amountInput = document.querySelector("#amount");
const fromSelect = document.querySelector("#from-currency");
const toSelect = document.querySelector("#to-currency");
const submitButton = document.querySelector("#convert-button");
const amountError = document.querySelector("#amount-error");
const historyKey = "clearrate-history-v1";
let mode = "sample";

function formatMoney(value, currency) {
  return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 2 }).format(Number(value));
}

function syncSymbols() {
  document.querySelector("#from-symbol").textContent = symbols[fromSelect.value];
  document.querySelector("#to-symbol").textContent = symbols[toSelect.value];
}

function setLoading(loading) {
  submitButton.disabled = loading;
  submitButton.classList.toggle("is-loading", loading);
  submitButton.querySelector(".button-label").textContent = loading ? "Checking rate…" : "Convert currency";
}

function showError(message) {
  amountError.textContent = message;
  amountInput.setAttribute("aria-invalid", "true");
}

function clearError() {
  amountError.textContent = "";
  amountInput.removeAttribute("aria-invalid");
}

function readHistory() {
  try { return JSON.parse(sessionStorage.getItem(historyKey) || "[]"); } catch { return []; }
}

function renderHistory() {
  const list = document.querySelector("#history-list");
  const items = readHistory();
  if (!items.length) {
    list.innerHTML = '<p class="empty-history">Your recent conversions will appear here.</p>';
    return;
  }
  list.innerHTML = items.map((item) => `<div class="history-item"><span>${item.from} ${item.amount} <i>→</i> ${item.to}</span><strong>${item.converted}</strong></div>`).join("");
}

function addHistory(result) {
  const items = [{ from: result.from, to: result.to, amount: formatMoney(result.amount, result.from), converted: formatMoney(result.converted, result.to) }, ...readHistory()].slice(0, 5);
  sessionStorage.setItem(historyKey, JSON.stringify(items));
  renderHistory();
}

async function convert(event) {
  event.preventDefault();
  clearError();
  const amount = Number(amountInput.value);
  if (!Number.isFinite(amount) || amount <= 0) {
    showError("Enter an amount greater than zero.");
    amountInput.focus();
    return;
  }
  if (fromSelect.value === toSelect.value) {
    showError("Choose two different currencies.");
    return;
  }
  setLoading(true);
  try {
    const response = await fetch("/api/convert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount: amountInput.value, from: fromSelect.value, to: toSelect.value, mode }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Conversion failed. Try again.");
    const output = formatMoney(data.converted, data.to);
    document.querySelector("#result-value").value = output;
    document.querySelector("#result-total").textContent = output;
    document.querySelector("#original-value").textContent = formatMoney(data.amount, data.from);
    document.querySelector("#exchange-rate").textContent = `1 ${data.from} = ${Number(data.rate).toLocaleString(undefined, { maximumFractionDigits: 6 })} ${data.to}`;
    document.querySelector("#rate-source").textContent = data.source;
    document.querySelector("#rate-date").textContent = data.date;
    document.querySelector("#rate-hint").textContent = mode === "sample" ? "Indicative sample rate · not a market quote" : "Reference rate · may not match transaction prices";
    addHistory(data);
  } catch (error) {
    showError(error.message);
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", convert);
fromSelect.addEventListener("change", syncSymbols);
toSelect.addEventListener("change", syncSymbols);
document.querySelector("#swap-button").addEventListener("click", () => {
  const current = fromSelect.value;
  fromSelect.value = toSelect.value;
  toSelect.value = current;
  syncSymbols();
  clearError();
});
document.querySelectorAll(".mode-button").forEach((button) => button.addEventListener("click", () => {
  mode = button.dataset.mode;
  document.querySelectorAll(".mode-button").forEach((item) => item.classList.toggle("is-active", item === button));
  document.querySelector("#mode-caption").textContent = mode === "sample" ? "Sample rates" : "Live reference rates";
  document.querySelector(".status-pip").classList.toggle("live", mode === "live");
  document.querySelector("#rate-source").textContent = mode === "sample" ? "Sample rates" : "Exchange Rates API";
  form.requestSubmit();
}));
document.querySelector("#clear-history").addEventListener("click", () => {
  sessionStorage.removeItem(historyKey);
  renderHistory();
});
renderHistory();
syncSymbols();
form.requestSubmit();
