/**
 * Metadata Awareness Demo — training server
 *
 * PURPOSE (educational only): show employees what an ordinary web server
 * passively sees on any HTTP request — the same headers every site receives.
 * There is NO camera, microphone, or geolocation access, and nothing is
 * silently exfiltrated: the page shows the visitor exactly what was read.
 *
 * Run:  node server.js   →   http://localhost:8080
 */

'use strict';

const express = require('express');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 8080;

app.use(express.static(path.join(__dirname, 'public')));

/**
 * Pull the client IP out of the request. Behind a proxy/load balancer the
 * real client sits in X-Forwarded-For (first hop); otherwise use the socket.
 * On localhost this is typically ::1 or 127.0.0.1 — that's expected.
 */
function getClientIp(req) {
  const forwarded = req.headers['x-forwarded-for'];
  if (typeof forwarded === 'string' && forwarded.length > 0) {
    return forwarded.split(',')[0].trim();
  }
  return req.socket.remoteAddress || 'unknown';
}

/**
 * Best-effort OS + browser guess from the User-Agent string. Deliberately
 * simple: UA parsing is heuristic and easily spoofed — that's a teaching point
 * in itself, so we keep it transparent rather than pulling in a big library.
 */
function parseUserAgent(ua) {
  ua = ua || '';

  let os = 'Unknown';
  if (/Windows NT 10/.test(ua)) os = 'Windows 10/11';
  else if (/Windows NT/.test(ua)) os = 'Windows (older)';
  else if (/Mac OS X/.test(ua)) os = 'macOS';
  else if (/Android/.test(ua)) os = 'Android';
  else if (/(iPhone|iPad|iPod)/.test(ua)) os = 'iOS';
  else if (/Linux/.test(ua)) os = 'Linux';

  let browser = 'Unknown';
  if (/Edg\//.test(ua)) browser = 'Microsoft Edge';
  else if (/OPR\//.test(ua) || /Opera/.test(ua)) browser = 'Opera';
  else if (/Firefox\//.test(ua)) browser = 'Firefox';
  else if (/Chrome\//.test(ua)) browser = 'Chrome';
  else if (/Safari\//.test(ua)) browser = 'Safari';

  return { os, browser };
}

/**
 * /log-visit — returns to the CALLER the passive metadata the server just
 * observed about their own request. It logs nothing to disk and sends the
 * data back only to the same visitor, so the page can display the warning.
 */
app.get('/log-visit', (req, res) => {
  const ua = req.headers['user-agent'] || '';
  const language = req.headers['accept-language'] || 'Not provided';
  const { os, browser } = parseUserAgent(ua);
  const ip = getClientIp(req);

  // Console line for the trainer running the lab — nothing sensitive beyond
  // what the visitor is about to be shown on their own screen.
  console.log(`[training] visit observed — ip=${ip} os=${os} browser=${browser}`);

  res.json({
    ip,
    os,
    browser,
    userAgent: ua,
    language,
    note: 'This is standard metadata every web server receives on every request.',
  });
});

app.listen(PORT, () => {
  console.log(`Metadata Awareness Demo running at http://localhost:${PORT}`);
  console.log('Educational use only — passive HTTP metadata, shown transparently to the visitor.');
});
