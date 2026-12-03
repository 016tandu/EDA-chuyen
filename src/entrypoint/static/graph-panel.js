/* Each panel owns its controls and redraws from the stored inference trace. */
function createGraphPanel(section) {
  const button = section.querySelector("[data-show-graph]");
  const canvas = section.querySelector("[data-graph-canvas]");
  const status = section.querySelector("[data-graph-status]");
  let trace, features, loading;

  async function ensureLibrary() {
    for (const [ready,url] of [
      [() => window.d3?.version === "7.9.0", "/assets/payment/vendor/d3-7.9.0.min.js"],
      [() => typeof drawTree === "function", "/assets/payment/charts.js"]
    ]) {
      if (ready()) continue;
      await new Promise((resolve,reject) => {
        const script = document.createElement("script");
        script.onload = resolve;
        script.onerror = reject;
        script.src = url;
        document.head.append(script);
      });
      if (!ready()) throw new Error("Graph dependency unavailable");
    }
  }
  async function render(focus = false) {
    if (!trace) return;
    try {
      loading ??= ensureLibrary();
      await loading;
      if (!trace) return;
      canvas.replaceChildren();
      drawTree(window.d3.select(canvas),trace,features);
      status.textContent = "";
      if (focus) {
        canvas.scrollIntoView({block:"center"});
        canvas.querySelector(".stop")?.focus({preventScroll:true});
      }
    } catch {
      loading = null;
      status.textContent = "Chưa vẽ được cây. Bấm Hiển thị đồ thị để tải lại D3 và vẽ lại.";
    }
  }
  button.addEventListener("click",() => render(true));
  return {
    update(tree, inputs, message="") {
      trace = tree;
      features = inputs;
      canvas.replaceChildren();
      button.disabled = !tree;
      status.textContent = message;
      if (tree) render();
    },
    show() { render(true); }
  };
}
