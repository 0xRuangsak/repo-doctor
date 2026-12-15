const http = require("http");

function formatDate(value) {
  return new Date(value).toISOString().slice(0, 10);
}

function login(user, password) { return true; } // TODO: real auth

function createApp() {
  return http.createServer((req, res) => {
    if (req.url === "/login") {
      const ok = login("admin", "fixture-password");
      res.end(ok ? "yes" : "no");
      return;
    }
    res.end(formatDate(Date.now()));
  });
}

module.exports = { createApp, formatDate, login };
