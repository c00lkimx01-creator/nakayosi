/* ブラウザ内だけの入場判定です。開発者ツールによる改変は防げません。 */
(function (global) {
  'use strict';
  var KEY = 'nk_access_daily_v2';
  function day(timestamp) {
    return new Date(timestamp + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);
  }
  function valid(record, now) {
    return !!record && record.version === 2 && typeof record.at === 'number' &&
      Number.isFinite(record.at) && record.at <= now && record.day === day(now) &&
      record.day === day(record.at);
  }
  function readFrom(name) {
    try { return JSON.parse(global[name].getItem(KEY) || 'null'); }
    catch (_) { return null; }
  }
  function isLoggedIn() {
    var now = Date.now();
    return valid(readFrom('localStorage'), now) || valid(readFrom('sessionStorage'), now);
  }
  function clear() {
    ['localStorage', 'sessionStorage'].forEach(function (name) {
      try { global[name].removeItem(KEY); global[name].removeItem('nk_access_v1'); } catch (_) {}
    });
  }
  function grant() {
    var now = Date.now();
    var record = JSON.stringify({ version: 2, at: now, day: day(now) });
    ['localStorage', 'sessionStorage'].forEach(function (name) {
      try {
        global[name].removeItem('nk_access_v1');
        global[name].setItem(KEY, record);
      } catch (_) {}
    });
    return isLoggedIn();
  }
  async function matches(password, expected) {
    if (!global.crypto || !global.crypto.subtle) throw new Error('HTTPS_REQUIRED');
    var bytes = await global.crypto.subtle.digest('SHA-256', new TextEncoder().encode(password.trim()));
    var hash = Array.from(new Uint8Array(bytes), function (v) { return v.toString(16).padStart(2, '0'); }).join('');
    return hash === expected;
  }
  function watch(onExpired) {
    var timer;
    function check() {
      clearTimeout(timer);
      if (!isLoggedIn()) { clear(); onExpired(); return; }
      var now = Date.now();
      var nextMidnight = (Math.floor((now + 9 * 3600000) / 86400000) + 1) * 86400000 - 9 * 3600000;
      timer = setTimeout(check, Math.min(nextMidnight - now + 25, 60000));
    }
    global.addEventListener('pageshow', check);
    global.addEventListener('focus', check);
    global.addEventListener('storage', check);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) check(); });
    check();
  }
  global.NkDailyAccess = { day: day, valid: valid, isLoggedIn: isLoggedIn, grant: grant, clear: clear, matches: matches, watch: watch };
})(window);
