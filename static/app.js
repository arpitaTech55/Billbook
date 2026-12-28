const html = htm.bind(React.createElement), { useState, useEffect } = React;
const FIELDS = { vendor: "Vendor", gstin: "Vendor GSTIN", buyer_gstin: "Buyer GSTIN", invoice_no: "Invoice number", date: "Date",
  taxable: "Taxable value", cgst: "CGST", sgst: "SGST", igst: "IGST", total: "Total" };

async function api(path, options = {}) {
  const headers = { Authorization: "Bearer " + (sessionStorage.token || "") };
  if (typeof options.body === "string") headers["Content-Type"] = "application/json";
  const res = await fetch("/api/" + path, { ...options, headers });
  if (res.ok) return path === "export.csv" ? res.blob() : res.json();
  if (res.status === 401 && sessionStorage.token) { sessionStorage.clear(); location.reload(); }
  const detail = (await res.json().catch(() => ({}))).detail;
  throw new Error(typeof detail === "string" ? detail : "Check your input (password needs 8+ characters)");
}

function ThemeToggle() {
  const [theme, set] = useState(document.documentElement.dataset.theme || "light");
  const flip = () => { const t = theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = t; try { localStorage.theme = t; } catch (e) {} set(t); };
  return html`<button className="alt" onClick=${flip}>${theme === "dark" ? "☀️ Light" : "🌙 Dark"}</button>`;
}

function Brand({ sub }) {
  return html`<div className="brand"><span className="logo">₹</span><span>BillBook${sub && html`<small>GST invoice extractor</small>`}</span></div>`;
}

function Login({ done }) {
  const [f, set] = useState({ email: "", password: "" }), [error, setError] = useState(""), [mode, setMode] = useState("login"), [show, setShow] = useState(false), [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true); setError("");
    try {
      sessionStorage.token = (await api(mode, { method: "POST", body: JSON.stringify(f) })).token;
      sessionStorage.email = f.email; done();
    } catch (e) { setError(e.message); setBusy(false); }
  };
  const field = (k, label, type, hint) => html`<label className="field">${label}<input type=${type} placeholder=${hint} value=${f[k]}
    onChange=${e => set({ ...f, [k]: e.target.value })} onKeyDown=${e => e.key === "Enter" && !busy && go()} /></label>`;
  const tab = (m, label) => html`<button className=${mode === m ? "" : "alt"} onClick=${() => { setMode(m); setError(""); }}>${label}</button>`;
  return html`<div className="auth"><section className="hero"><${Brand} />
      <h1>Stop typing bills by hand.</h1><p>Upload a GST invoice and get checked, export-ready data.</p>
      <ul><li>Reads PDFs and photos</li><li>Checks GSTIN and tax totals</li><li>Exports to CSV</li></ul></section>
    <section className="side"><${ThemeToggle} /><div className="box">
      <div className="tabs">${tab("login", "Sign in")}${tab("register", "Create account")}</div>
      ${field("email", "Email", "email", "you@example.com")}${field("password", "Password", show ? "text" : "password", "At least 8 characters")}
      <button className="alt" onClick=${() => setShow(!show)}>${show ? "Hide" : "Show"} password</button>
      <p className="err" role="alert">${error}</p>
      <button className="wide" disabled=${busy} onClick=${go}>${busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button></div></section></div>`;
}

function Review({ invoice, saved, close }) {
  const [d, set] = useState(invoice.data), [error, setError] = useState("");
  const bad = k => invoice.issues.some(i => i.field === k);
  const item = (n, k, v) => set({ ...d, items: d.items.map((x, i) => i === n ? { ...x, [k]: v } : x) });
  const save = async () => {
    try { saved(await api("invoices/" + invoice.id, { method: "PUT", body: JSON.stringify(d) })); }
    catch (e) { setError(e.message); }
  };
  return html`<div className="box"><h2>Review ${invoice.filename}</h2>
    ${invoice.issues.length ? html`<ul className="err">${invoice.issues.map((i, n) => html`<li key=${n}>${i.message}</li>`)}</ul>` : html`<p className="ok">All checks passed. Still compare with the original bill.</p>`}
    <div className="grid">${Object.entries(FIELDS).map(([k, label]) => html`<label key=${k} className=${bad(k) ? "bad" : ""}>${label}
      <input value=${d[k] || ""} onChange=${e => set({ ...d, [k]: e.target.value })} /></label>`)}</div>
    <table><thead><tr><th>Item</th><th>Qty</th><th>Rate</th><th>Amount</th><th></th></tr></thead><tbody>
    ${d.items.map((x, n) => html`<tr key=${n}>${["name", "qty", "rate", "amount"].map(k => html`<td key=${k}><input aria-label=${k} value=${x[k] || ""} onChange=${e => item(n, k, e.target.value)} /></td>`)}
      <td><button className="alt" onClick=${() => set({ ...d, items: d.items.filter((_, i) => i !== n) })}>Remove</button></td></tr>`)}</tbody></table>
    <p className="err">${error}</p><button className="alt" onClick=${() => set({ ...d, items: [...d.items, {}] })}>Add item</button> <button onClick=${save}>Save and check</button> <button className="alt" onClick=${close}>Close</button></div>`;
}

function App() {
  const [auth, setAuth] = useState(!!sessionStorage.token), [list, setList] = useState([]), [open, setOpen] = useState(null), [msg, setMsg] = useState("");
  const run = async fn => { try { await fn(); } catch (e) { setMsg(e.message); } };
  const load = () => run(async () => setList(await api("invoices")));
  useEffect(() => { if (auth) load(); }, [auth]);
  if (!auth) return html`<${Login} done=${() => setAuth(true)} />`;
  const upload = e => {
    const file = e.target.files[0]; if (!file) return;
    const body = new FormData(); body.append("file", file); e.target.value = "";
    setMsg("Reading " + file.name + "…");
    run(async () => { setOpen(await api("invoices", { method: "POST", body })); setMsg(""); load(); });
  };
  const download = () => run(async () => {
    const a = document.createElement("a"); a.href = URL.createObjectURL(await api("export.csv")); a.download = "invoices.csv"; a.click();
  });
  return html`<div><header><div className="bar"><${Brand} sub=${true} /><${ThemeToggle} /><button className="alt" onClick=${() => { sessionStorage.clear(); location.reload(); }} title=${sessionStorage.email}>Sign out</button></div></header><main>
    <div className="box"><h2>Add a bill</h2><label className="drop"><b>Choose an invoice to upload</b>PDF, PNG or JPG, up to 8 MB<br/><input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange=${upload} /></label><p role="status">${msg}</p></div>
    ${open && html`<${Review} key=${open.id + JSON.stringify(open.data)} invoice=${open} close=${() => setOpen(null)} saved=${v => { setOpen(v); load(); }} />`}
    <div className="grid">${[["Invoices", list.length], ["Need review", list.filter(i => i.issues.length).length],
      ["Total value (₹)", list.reduce((t, i) => t + (parseFloat(String(i.data.total).replace(/,/g, "")) || 0), 0).toLocaleString("en-IN")]].map(([label, v]) => html`<div className="box" key=${label}>${label}<h2>${v}</h2></div>`)}</div>
    <div className="box"><h2>Your invoices</h2>${list.length === 0 ? html`<p>No invoices yet. Upload your first bill above.</p>` : html`
      <table><thead><tr><th>Vendor</th><th>Number</th><th>Total</th><th>Checks</th><th></th></tr></thead><tbody>${list.map(i => html`<tr key=${i.id}>
        <td>${i.data.vendor}</td><td>${i.data.invoice_no}</td><td>${i.data.total}</td>
        <td className=${i.issues.length ? "err" : "ok"}>${i.issues.length ? i.issues.length + " to fix" : "Passed"}</td>
        <td><button onClick=${() => setOpen(i)}>Review</button> <button className="alt" onClick=${() => confirm("Delete this invoice?") && run(async () => { await api("invoices/" + i.id, { method: "DELETE" }); setOpen(null); load(); })}>Delete</button></td></tr>`)}</tbody></table>
      <p><button onClick=${download}>Export CSV</button></p>`}</div></main></div>`;
}
ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
