// Runs before the page is drawn, so that dark mode does not start with a white flash
try {
  const theme = localStorage.getItem("theme");
  if (theme) document.documentElement.dataset.theme = theme;
} catch {
  // The browser does not allow saving. The colours of the device are used
}
