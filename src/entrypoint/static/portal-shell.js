(() => {
  const root = document.documentElement;
  const sidebar = document.getElementById("portal-navigation");
  const toggle = document.getElementById("navigation-toggle");
  const mobile = matchMedia("(max-width: 1050px)");
  root.dataset.theme = "light";
  try { localStorage.removeItem("analytics-theme"); } catch {}
  function setNavigation(open, restoreFocus=false) {
    document.body.classList.toggle("navigation-open",open);
    sidebar.inert = !open;
    toggle.setAttribute("aria-expanded",String(open));
    toggle.textContent = open ? "Ẩn điều hướng" : "Mở điều hướng";
    if (open && mobile.matches) sidebar.querySelector("a")?.focus();
    if (restoreFocus) toggle.focus();
  }
  toggle.addEventListener("click",()=>setNavigation(toggle.getAttribute("aria-expanded")!=="true"));
  document.addEventListener("keydown",event=>{
    if (event.key==="Escape" && mobile.matches) setNavigation(false,true);
  });
  document.addEventListener("click",event=>{
    if (mobile.matches && !sidebar.contains(event.target) && !toggle.contains(event.target)) setNavigation(false);
  });
  sidebar.addEventListener("focusout",()=>{
    setTimeout(()=>{
      if (mobile.matches && !sidebar.contains(document.activeElement) && document.activeElement!==toggle) setNavigation(false);
    },0);
  });
  mobile.addEventListener("change",()=>setNavigation(!mobile.matches));
  setNavigation(!mobile.matches);
  const path = location.pathname === "/" ? "/analytics" : location.pathname;
  for (const link of sidebar.querySelectorAll("a")) {
    if (link.getAttribute("href")===path ||
        (path.startsWith("/transactions/") && link.getAttribute("href")==="/analytics/transactions")) {
      link.setAttribute("aria-current","page");
    }
  }
})();
